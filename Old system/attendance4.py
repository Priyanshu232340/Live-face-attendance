import cv2
import sqlite3
from datetime import datetime

recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read("trainer.yml")

face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

conn = sqlite3.connect("attendance.db")
c = conn.cursor()
names = dict(c.execute("SELECT id, name FROM students").fetchall())

def mark_attendance(sid):
    now = datetime.now()
    try:
        c.execute("INSERT INTO attendance (student_id, date, time) VALUES (?, ?, ?)",
                  (sid, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")))
        conn.commit()
        print("Attendance marked:", names[sid])
    except sqlite3.IntegrityError:
        pass  # aaj ki attendance pehle se lag chuki hai

camera = cv2.VideoCapture(0)

while True:
    success, frame = camera.read()
    if not success:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_detector.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100)
    )

    for (x, y, w, h) in faces:
        face = cv2.resize(gray[y:y+h, x:x+w], (200, 200))
        sid, confidence = recognizer.predict(face)

        if confidence < 70 and sid in names:
            label = f"{names[sid]} ({int(confidence)})"
            color = (0, 255, 0)
            mark_attendance(sid)
        else:
            label = "Unknown"
            color = (0, 0, 255)

        cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
        cv2.putText(frame, label, (x, y-10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    cv2.imshow("Attendance - Press Q to Quit", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
conn.close()

# same din dobara attendance nahi lagega!