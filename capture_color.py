import cv2, os, time, sqlite3
import face_recognition

sid = input("Student ID (sirf number): ").strip()
name = input("Student Name: ").strip()
if not sid.isdigit() or not name:
    print("ID sirf number honi chahiye aur naam khali nahi.")
    exit()

folder = f"dataset_color/{int(sid)}"
os.makedirs(folder, exist_ok=True)
for f in os.listdir(folder):          # purani photos hata do
    os.remove(os.path.join(folder, f))

conn = sqlite3.connect("attendance.db")
conn.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
conn.execute("INSERT OR REPLACE INTO students VALUES (?, ?)", (int(sid), name))
conn.commit()
conn.close()

TOTAL = 25
cam = cv2.VideoCapture(0)
count, last = 0, 0

while count < TOTAL:
    ok, frame = cam.read()
    if not ok:
        print("Camera nahi mila")
        break

    small = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
    locs = face_recognition.face_locations(rgb)

    if len(locs) == 1:
        top, right, bottom, left = [v * 2 for v in locs[0]]
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        if time.time() - last > 0.5:
            count += 1
            cv2.imwrite(f"{folder}/{count}.jpg", frame)
            last = time.time()
    elif len(locs) > 1:
        cv2.putText(frame, "Sirf 1 face chahiye", (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

    cv2.putText(frame, f"Images: {count}/{TOTAL}", (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
    cv2.imshow("Color Registration - Q to Stop", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cam.release()
cv2.destroyAllWindows()
print(f"Done! {count} images saved in {folder}")