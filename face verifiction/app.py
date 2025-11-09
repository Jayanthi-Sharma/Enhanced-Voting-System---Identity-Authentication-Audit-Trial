from flask import Flask, render_template, Response
import cv2
import numpy as np
import os

app = Flask(__name__)

# ------------------------
# Step 1: Prepare LBPH recognizer
# ------------------------
recognizer = cv2.face.LBPHFaceRecognizer_create()
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

# Load registered face
registered_image = cv2.imread("img.jpg")
gray_registered = cv2.cvtColor(registered_image, cv2.COLOR_BGR2GRAY)
faces = face_cascade.detectMultiScale(gray_registered, scaleFactor=1.1, minNeighbors=4)

if len(faces) == 0:
    raise ValueError("No face detected in registered_user.jpg")

x, y, w, h = faces[0]
roi_registered = cv2.resize(gray_registered[y:y+h, x:x+w], (200, 200))
recognizer.train([roi_registered], np.array([1]))  # label=1

# ------------------------
# Step 2: Video feed generator
# ------------------------
video_capture = cv2.VideoCapture(0)

def generate_frames():
    while True:
        ret, frame = video_capture.read()
        if not ret:
            break

        gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray_frame, scaleFactor=1.1, minNeighbors=4)

        for (x, y, w, h) in faces:
            roi = cv2.resize(gray_frame[y:y+h, x:x+w], (200, 200))
            label, confidence = recognizer.predict(roi)
            match = confidence < 60  # threshold, tweak if needed

            text = "Access Granted" if match else "Access Denied"
            color = (0, 255, 0) if match else (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            cv2.putText(frame, text, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

        # Encode frame as JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

# ------------------------
# Step 3: Flask routes
# ------------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
