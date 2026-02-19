# Student Attendance System

A web-based student attendance system that uses facial recognition technology to automatically mark attendance. Built with Python, Flask, OpenCV, and face_recognition library.

## Features

- **Face Registration**: Students can register their face once through a web interface
- **Automatic Attendance Detection**: System automatically recognizes registered faces and marks attendance
- **Unregistered Student Alert**: Clear notifications for unregistered students
- **Dashboard**: View attendance records and statistics
- **Modern UI**: Clean and intuitive web interface

## Requirements

- Python 3.7 or higher
- Webcam/camera access
- Modern web browser with camera support

## Installation

1. **Clone or download this repository**

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

   Note: If you encounter issues installing `face-recognition` on Windows, you may need to install Visual C++ Build Tools or use a pre-built wheel.

3. **Run the application**:
   ```bash
   python app.py
   ```

4. **Access the application**:
   Open your web browser and navigate to `http://localhost:5000`

## Usage

### For Students

1. **Register Your Face**:
   - Go to the "Register Face" page
   - Enter your Student ID, Name, and Email (optional)
   - Click "Start Camera" and allow camera access
   - Position your face in the frame and click "Capture Photo"
   - Click "Register Face" to complete registration

2. **Mark Attendance**:
   - Go to the "Mark Attendance" page
   - Click "Start Camera"
   - Position your face in front of the camera
   - Click "Mark Attendance"
   - The system will automatically recognize you and mark your attendance

### For Administrators

- **View Dashboard**: Access the dashboard to see:
  - Total number of registered students
  - Today's attendance records
  - All registered students list
  - Attendance statistics

## Project Structure

```
Student Attendance System/
│
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── attendance.db          # SQLite database (created automatically)
├── uploads/               # Uploaded images (created automatically)
├── face_encodings/        # Face encoding files (created automatically)
│
├── templates/             # HTML templates
│   ├── base.html         # Base template
│   ├── index.html        # Home page
│   ├── register.html     # Face registration page
│   ├── attendance.html   # Attendance marking page
│   └── dashboard.html    # Admin dashboard
│
└── static/               # Static files
    └── style.css         # CSS stylesheet
```

## Technical Details

- **Backend**: Flask (Python web framework)
- **Face Recognition**: face_recognition library (built on dlib)
- **Image Processing**: OpenCV
- **Database**: SQLite
- **Frontend**: HTML5, CSS3, JavaScript

## Important Notes

- **Privacy**: Facial data is stored locally in encoding files. Ensure compliance with privacy regulations.
- **Lighting**: For best results, ensure adequate lighting when capturing faces.
- **Camera Quality**: Higher quality cameras provide better recognition accuracy.
- **Security**: Change the `secret_key` in `app.py` before deploying to production.

## Troubleshooting

### Camera not working
- Ensure you've granted camera permissions to your browser
- Try using HTTPS (some browsers require secure context for camera access)
- Check if another application is using the camera

### Face recognition not working
- Ensure good lighting conditions
- Make sure your face is clearly visible and centered
- Try registering again with better lighting

### Installation issues
- On Windows, you may need to install Visual C++ Build Tools for face_recognition
- Try using conda or virtual environment for better dependency management

## Future Enhancements

- Email notifications for attendance
- Export attendance reports to CSV/PDF
- Multi-classroom support
- Student attendance history view
- Admin authentication
- Attendance analytics and charts

## License

This project is open source and available for educational purposes.

## Support

For issues or questions, please check the code comments or refer to the documentation of the libraries used.
