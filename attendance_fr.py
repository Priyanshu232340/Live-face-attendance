import cv2, pickle, sqlite3
import numpy as np
import face_recognition
from datetime import datetime

TOLERANCE = 0.45
MARGIN = 0.05
NEED_FRAMES = 3
REQUIRE_BLINK = True
EAR_LIMIT = 0.21
PROCESS_EVERY = 2      # har 2nd frame par recognition, baaki frames mein sirf q check

with open("encodings.pickle", "rb") as f:
    data = pickle.load(f)
known = np.array(data["encodings"])
known_ids = np.array(data["ids"])

conn = sqlite3.connect("attendance.db")
conn.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
conn.execute("""CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER,
    date TEXT, time TEXT, UNIQUE(student_id, date))""")
names = dict(conn.execute("SELECT id, name FROM students").fetchall())

def ear(eye):
    p = np.array(eye, dtype=float)
    a = np.linalg.norm(p[1] - p[5])
    b = np.linalg.norm(p[2] - p[4])
    c = np.linalg.norm(p[0] - p[3])
    return (a + b) / (2.0 * c)

def identify(enc):
    dists = face_recognition.face_distance(known, enc)
    best = {}
    for d, i in zip(dists, known_ids):
        i = int(i)
        if i not in best or d < best[i]:
            best[i] = d
    ranked = sorted(best.items(), key=lambda x: x[1])
    sid, d = ranked[0]
    if d > TOLERANCE:
        return None, d
    if len(ranked) > 1 and ranked[1][1] - d < MARGIN:
        return None, d
    return sid, d

def mark(sid):
    now = datetime.now()
    try:
        conn.execute("INSERT INTO attendance (student_id, date, time) VALUES (?,?,?)",
                     (sid, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")))
        conn.commit()
        print("Attendance marked:", names[sid])
    except sqlite3.IntegrityError:
        pass   # aaj ki attendance pehle se lagi hai

state = {}
done = set()
results = []
frame_no = 0
WIN = "Attendance - Q to Quit"
cam = cv2.VideoCapture(0)

while True:
    ok, frame = cam.read()
    if not ok:
        break
    frame_no += 1

    if frame_no % PROCESS_EVERY == 0:
        results = []
        small = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        locs = face_recognition.face_locations(rgb)
        encs = face_recognition.face_encodings(rgb, locs)
        lands = face_recognition.face_landmarks(rgb, locs)

        for loc, enc, lm in zip(locs, encs, lands):
            top, right, bottom, left = [v * 2 for v in loc]
            sid, d = identify(enc)

            if sid is None or sid not in names:
                label, color = "Unknown", (0, 0, 255)
            else:
                st = state.setdefault(sid, {"votes": 0, "closed": False, "blinked": False})
                st["votes"] += 1

                avg = (ear(lm["left_eye"]) + ear(lm["right_eye"])) / 2
                if avg < EAR_LIMIT:
                    st["closed"] = True
                elif st["closed"]:
                    st["blinked"] = True
                    st["closed"] = False

                if st["votes"] >= NEED_FRAMES and (st["blinked"] or not REQUIRE_BLINK):
                    label, color = f"{names[sid]} ({d:.2f})", (0, 255, 0)
                    if sid not in done:
                        done.add(sid)
                        mark(sid)
                else:
                    label, color = f"{names[sid]} - Blink karo", (0, 165, 255)

            results.append(((left, top, right, bottom), label, color))

    for (left, top, right, bottom), label, color in results:
        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
        cv2.putText(frame, label, (left, top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    cv2.imshow(WIN, frame)
    key = cv2.waitKey(1) & 0xFF
    if key in (ord("q"), ord("Q"), 27):
        break
    if cv2.getWindowProperty(WIN, cv2.WND_PROP_VISIBLE) < 1:
        break

cam.release()
cv2.destroyAllWindows()
conn.close()