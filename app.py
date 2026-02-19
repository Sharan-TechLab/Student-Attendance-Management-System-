from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
import os
import sqlite3
import cv2
import numpy as np
import face_recognition
import pickle
from datetime import datetime
import base64
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ENCODINGS_FOLDER'] = 'face_encodings'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create necessary directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['ENCODINGS_FOLDER'], exist_ok=True)

# Database initialization
def init_db():
    conn = sqlite3.connect('attendance.db')
    c = conn.cursor()
    
    # Students table
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id TEXT UNIQUE NOT NULL,
                  name TEXT NOT NULL,
                  email TEXT,
                  encoding_file TEXT,
                  registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # Attendance table
    c.execute('''CREATE TABLE IF NOT EXISTS attendance
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id TEXT NOT NULL,
                  date DATE NOT NULL,
                  time TIME NOT NULL,
                  status TEXT DEFAULT 'Present',
                  FOREIGN KEY (student_id) REFERENCES students(student_id))''')
    
    conn.commit()
    conn.close()

init_db()

def get_db_connection():
    conn = sqlite3.connect('attendance.db')
    conn.row_factory = sqlite3.Row
    return conn

def save_face_encoding(student_id, encoding):
    """Save face encoding to file"""
    encoding_file = os.path.join(app.config['ENCODINGS_FOLDER'], f'{student_id}.pkl')
    with open(encoding_file, 'wb') as f:
        pickle.dump(encoding, f)
    return encoding_file

def load_face_encoding(student_id):
    """Load face encoding from file"""
    encoding_file = os.path.join(app.config['ENCODINGS_FOLDER'], f'{student_id}.pkl')
    if os.path.exists(encoding_file):
        with open(encoding_file, 'rb') as f:
            return pickle.load(f)
    return None

def load_all_encodings():
    """Load all face encodings from database"""
    conn = get_db_connection()
    students = conn.execute('SELECT student_id, encoding_file FROM students').fetchall()
    conn.close()
    
    encodings = {}
    for student in students:
        encoding_file = student['encoding_file']
        if encoding_file and os.path.exists(encoding_file):
            with open(encoding_file, 'rb') as f:
                encodings[student['student_id']] = pickle.load(f)
    return encodings

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            data = request.json
            student_id = data.get('student_id')
            name = data.get('name')
            email = data.get('email', '')
            image_data = data.get('image')
            
            if not student_id or not name or not image_data:
                return jsonify({'success': False, 'message': 'Missing required fields'}), 400
            
            # Decode base64 image
            image_data = image_data.split(',')[1]  # Remove data:image/jpeg;base64, prefix
            image_bytes = base64.b64decode(image_data)
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Convert BGR to RGB
            rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            # Detect face and get encoding
            face_locations = face_recognition.face_locations(rgb_img)
            
            if len(face_locations) == 0:
                return jsonify({'success': False, 'message': 'No face detected. Please ensure your face is clearly visible.'}), 400
            
            if len(face_locations) > 1:
                return jsonify({'success': False, 'message': 'Multiple faces detected. Please ensure only one face is visible.'}), 400
            
            # Get face encoding
            face_encodings = face_recognition.face_encodings(rgb_img, face_locations)
            
            if len(face_encodings) == 0:
                return jsonify({'success': False, 'message': 'Could not generate face encoding. Please try again.'}), 400
            
            encoding = face_encodings[0]
            
            # Check if student already exists
            conn = get_db_connection()
            existing = conn.execute('SELECT id FROM students WHERE student_id = ?', (student_id,)).fetchone()
            
            if existing:
                conn.close()
                return jsonify({'success': False, 'message': 'Student ID already registered'}), 400
            
            # Save encoding
            encoding_file = save_face_encoding(student_id, encoding)
            
            # Save to database
            conn.execute('INSERT INTO students (student_id, name, email, encoding_file) VALUES (?, ?, ?, ?)',
                        (student_id, name, email, encoding_file))
            conn.commit()
            conn.close()
            
            return jsonify({'success': True, 'message': 'Face registered successfully!'})
            
        except Exception as e:
            return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500
    
    return render_template('register.html')

@app.route('/attendance', methods=['GET', 'POST'])
def attendance():
    if request.method == 'POST':
        try:
            data = request.json
            image_data = data.get('image')
            
            if not image_data:
                return jsonify({'success': False, 'message': 'No image provided'}), 400
            
            # Decode base64 image
            image_data = image_data.split(',')[1]
            image_bytes = base64.b64decode(image_data)
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Convert BGR to RGB
            rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            # Detect face
            face_locations = face_recognition.face_locations(rgb_img)
            
            if len(face_locations) == 0:
                return jsonify({'success': False, 'message': 'No face detected. Please position yourself in front of the camera.'}), 400
            
            # Get face encoding
            face_encodings = face_recognition.face_encodings(rgb_img, face_locations)
            
            if len(face_encodings) == 0:
                return jsonify({'success': False, 'message': 'Could not process face. Please try again.'}), 400
            
            unknown_encoding = face_encodings[0]
            
            # Load all registered encodings
            registered_encodings = load_all_encodings()
            
            if not registered_encodings:
                return jsonify({'success': False, 'message': 'No students registered in the system.'}), 400
            
            # Compare with registered faces
            matches = []
            for student_id, encoding in registered_encodings.items():
                match = face_recognition.compare_faces([encoding], unknown_encoding, tolerance=0.6)
                if match[0]:
                    distance = face_recognition.face_distance([encoding], unknown_encoding)[0]
                    matches.append((student_id, distance))
            
            if not matches:
                return jsonify({
                    'success': False, 
                    'unregistered': True,
                    'message': 'Please register your face first to mark attendance.'
                }), 200
            
            # Get the best match
            matches.sort(key=lambda x: x[1])
            recognized_student_id = matches[0][0]
            
            # Check if already marked attendance today
            conn = get_db_connection()
            today = datetime.now().date()
            existing = conn.execute(
                'SELECT id FROM attendance WHERE student_id = ? AND date = ?',
                (recognized_student_id, today)
            ).fetchone()
            
            if existing:
                conn.close()
                student = conn.execute('SELECT name FROM students WHERE student_id = ?', (recognized_student_id,)).fetchone()
                return jsonify({
                    'success': True,
                    'already_marked': True,
                    'message': f'Attendance already marked for today.',
                    'student_name': student['name'] if student else recognized_student_id
                })
            
            # Mark attendance
            now = datetime.now()
            conn.execute(
                'INSERT INTO attendance (student_id, date, time, status) VALUES (?, ?, ?, ?)',
                (recognized_student_id, today, now.strftime('%H:%M:%S'), 'Present')
            )
            conn.commit()
            
            # Get student name
            student = conn.execute('SELECT name FROM students WHERE student_id = ?', (recognized_student_id,)).fetchone()
            conn.close()
            
            return jsonify({
                'success': True,
                'message': f'Attendance marked successfully!',
                'student_name': student['name'] if student else recognized_student_id,
                'time': now.strftime('%H:%M:%S')
            })
            
        except Exception as e:
            return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500
    
    return render_template('attendance.html')

@app.route('/dashboard')
def dashboard():
    conn = get_db_connection()
    
    # Get today's attendance
    today = datetime.now().date()
    today_attendance = conn.execute(
        '''SELECT a.*, s.name, s.email 
           FROM attendance a 
           JOIN students s ON a.student_id = s.student_id 
           WHERE a.date = ? 
           ORDER BY a.time DESC''',
        (today,)
    ).fetchall()
    
    # Get total students
    total_students = conn.execute('SELECT COUNT(*) as count FROM students').fetchone()['count']
    
    # Get present today
    present_today = len(today_attendance)
    
    # Get all students
    all_students = conn.execute('SELECT * FROM students ORDER BY registered_at DESC').fetchall()
    
    conn.close()
    
    return render_template('dashboard.html', 
                         today_attendance=today_attendance,
                         total_students=total_students,
                         present_today=present_today,
                         all_students=all_students)

@app.route('/api/attendance_history/<student_id>')
def attendance_history(student_id):
    conn = get_db_connection()
    history = conn.execute(
        '''SELECT date, time, status 
           FROM attendance 
           WHERE student_id = ? 
           ORDER BY date DESC, time DESC 
           LIMIT 30''',
        (student_id,)
    ).fetchall()
    conn.close()
    
    return jsonify([dict(row) for row in history])

@app.route('/api/delete_student/<student_id>', methods=['DELETE'])
def delete_student(student_id):
    try:
        conn = get_db_connection()
        
        # Get student details
        student = conn.execute('SELECT name, encoding_file FROM students WHERE student_id = ?', (student_id,)).fetchone()
        
        if not student:
            conn.close()
            return jsonify({'success': False, 'message': 'Student not found'}), 404
        
        # Delete face encoding file
        encoding_file = student['encoding_file']
        if encoding_file and os.path.exists(encoding_file):
            try:
                os.remove(encoding_file)
            except:
                pass  # Continue even if file deletion fails
        
        # Delete attendance records
        conn.execute('DELETE FROM attendance WHERE student_id = ?', (student_id,))
        
        # Delete student record
        conn.execute('DELETE FROM students WHERE student_id = ?', (student_id,))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'Student {student["name"]} has been removed successfully from the database.'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
