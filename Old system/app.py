import tkinter as tk
from tkinter import messagebox
import cv2, os, csv, sqlite3
import numpy as np
from datetime import datetime

DB = "attendance.db"
DATASET = "dataset"
os.makedirs(DATASET, exist_ok=True)

def db():
    conn = sqlite3.connect(DB)
    conn.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
    conn.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER,
        date TEXT, time TEXT, UNIQUE(student_id, date))""")
    return conn

detector = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

#for blink eye detect reason because anyone try to marking attendance by using phone in the front of camera

eye_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_eye.xml")



def train_model():
    faces, ids = [], []
    for f in os.listdir(DATASET):
        if f.lower().endswith(".jpg"):
            faces.append(cv2.imread(f"{DATASET}/{f}", cv2.IMREAD_GRAYSCALE))
            ids.append(int(f.split(".")[1]))
    if not faces:
        return 0
    rec = cv2.face.LBPHFaceRecognizer_create()
    rec.train(faces, np.array(ids))
    rec.save("trainer.yml")
    return len(set(ids))

def add_student():
    sid, name = id_entry.get().strip(), name_entry.get().strip()
    if not sid.isdigit() or not name:
        messagebox.showerror("Error", "ID sirf number (1,2,3) aur Name bharo")
        return
    cam = cv2.VideoCapture(0)
    count = 0
    while count < 30:
        ok, frame = cam.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector.detectMultiScale(gray, 1.1, 5, minSize=(100, 100))
        if len(faces) == 1:
            x, y, w, h = faces[0]
            count += 1
            face = cv2.resize(gray[y:y+h, x:x+w], (200, 200))
            cv2.imwrite(f"{DATASET}/User.{int(sid)}.{count}.jpg", face)
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            cv2.putText(frame, f"Images: {count}/30", (x, y-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.imshow("Registration - Q to Stop", frame)
        if cv2.waitKey(100) & 0xFF == ord("q"):
            break
    cam.release()
    cv2.destroyAllWindows()
    if count == 0:
        messagebox.showwarning("Warning", "Koi face capture nahi hua")
        return
    conn = db()
    conn.execute("INSERT OR REPLACE INTO students VALUES (?, ?)", (int(sid), name))
    conn.commit(); conn.close()
    n = train_model()
    messagebox.showinfo("Done", f"{name} add ho gaya ({count} images). Total students: {n}")
    id_entry.delete(0, tk.END); name_entry.delete(0, tk.END)

def start_attendance():
    if not os.path.exists("trainer.yml"):
        messagebox.showerror("Error", "Pehle kam se kam 1 student add karo")
        return
    rec = cv2.face.LBPHFaceRecognizer_create()
    rec.read("trainer.yml")
    conn = db()
    names = dict(conn.execute("SELECT id, name FROM students").fetchall())
    state = {}   # har student ka blink status
    cam = cv2.VideoCapture(0)
    while True:
        ok, frame = cam.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        for (x, y, w, h) in detector.detectMultiScale(gray, 1.1, 5, minSize=(100, 100)):
            face = cv2.resize(gray[y:y+h, x:x+w], (200, 200))
            sid, conf = rec.predict(face)

            if conf < 50 and sid in names:
                st = state.setdefault(sid, {"open": False, "closed": 0, "ok": False})

                if not st["ok"]:
                    roi = gray[y:y + h // 2, x:x + w]   # face ka upar wala hissa
                    eyes = eye_detector.detectMultiScale(roi, 1.1, 8, minSize=(20, 20))
                    if len(eyes) >= 2:
                        if st["open"] and 2 <= st["closed"] <= 15:
                            st["ok"] = True              # blink mil gaya
                        st["open"] = True
                        st["closed"] = 0
                    elif st["open"]:
                        st["closed"] += 1

                if st["ok"]:
                    label, color = names[sid], (0, 255, 0)
                    now = datetime.now()
                    try:
                        conn.execute(
                            "INSERT INTO attendance (student_id,date,time) VALUES (?,?,?)",
                            (sid, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")))
                        conn.commit()
                    except sqlite3.IntegrityError:
                        pass
                else:
                    label, color = f"{names[sid]} - Blink karo", (0, 165, 255)
            else:
                label, color = "Unknown", (0, 0, 255)

            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            cv2.putText(frame, label, (x, y-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        cv2.imshow("Attendance - Q to Quit", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cam.release()
    cv2.destroyAllWindows()
    conn.close()

def get_report(date):
    conn = db()
    present = conn.execute("""SELECT students.id, students.name, attendance.time
        FROM attendance JOIN students ON students.id = attendance.student_id
        WHERE attendance.date=? ORDER BY attendance.time""", (date,)).fetchall()
    pids = {p[0] for p in present}
    absent = [s for s in conn.execute("SELECT id, name FROM students ORDER BY id") if s[0] not in pids]
    conn.close()
    return present, absent
def show_report():
    date = datetime.now().strftime("%Y-%m-%d")
    present, absent = get_report(date)
    win = tk.Toplevel(root)
    win.title(f"Report {date}")
    win.configure(bg="#eef2f7")
    tk.Label(win, text=f"Attendance Report - {date}", font=("Segoe UI", 14, "bold"),
             bg="#1e3a8a", fg="white", pady=10).pack(fill="x")
    txt = tk.Text(win, width=42, height=18, font=("Consolas", 11),
                  relief="flat", bg="white", padx=12, pady=10)
    txt.pack(padx=15, pady=15)
    txt.tag_config("p", foreground="#16a34a", font=("Consolas", 11, "bold"))
    txt.tag_config("a", foreground="#dc2626", font=("Consolas", 11, "bold"))
    txt.insert(tk.END, f"PRESENT ({len(present)})\n", "p")
    for i, (sid, n, t) in enumerate(present, 1):
        txt.insert(tk.END, f"  {i}. {n} (ID {sid}) - {t}\n")
    txt.insert(tk.END, f"\nABSENT ({len(absent)})\n", "a")
    for i, (sid, n) in enumerate(absent, 1):
        txt.insert(tk.END, f"  {i}. {n} (ID {sid})\n")
    txt.config(state="disabled")

def export_csv():
    date = datetime.now().strftime("%Y-%m-%d")
    present, absent = get_report(date)
    fname = f"report_{date}.csv"
    with open(fname, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Name", "Date", "Time", "Status"])
        for sid, n, t in present:
            w.writerow([sid, n, date, t, "Present"])
        w.writerow([])
        for sid, n in absent:
            w.writerow([sid, n, date, "-", "Absent"])
    messagebox.showinfo("Saved", f"Report save ho gayi: {fname}")

# ---------- STYLED UI ----------
BG = "#eef2f7"
root = tk.Tk()
root.title("Face Attendance System")
root.geometry("420x700")
root.configure(bg=BG)
root.resizable(False, False)

header = tk.Frame(root, bg="#1e3a8a")
header.pack(fill="x")
tk.Label(header, text="Face Attendance System", font=("Segoe UI", 18, "bold"),
         bg="#1e3a8a", fg="white").pack(pady=(16, 2))
tk.Label(header, text="Smart face recognition attendance", font=("Segoe UI", 9),
         bg="#1e3a8a", fg="#bfdbfe").pack(pady=(0, 14))

# Shadow box: grey frame peeche, white card aage
wrap = tk.Frame(root, bg=BG, width=360, height=470)
wrap.pack(pady=25)
shadow = tk.Frame(wrap, bg="#c3cad6")
shadow.place(x=8, y=8, width=340, height=450)
card = tk.Frame(wrap, bg="white")
card.place(x=0, y=0, width=340, height=450)

def make_entry(label):
    tk.Label(card, text=label, font=("Segoe UI", 10, "bold"),
             bg="white", fg="#334155").pack(anchor="w", padx=30, pady=(16, 2))
    e = tk.Entry(card, font=("Segoe UI", 12), relief="flat", bg="#f1f5f9",
                 highlightthickness=1, highlightbackground="#cbd5e1",
                 highlightcolor="#2563eb")
    e.pack(fill="x", padx=30, ipady=6)
    return e

def make_button(text, cmd, color, hover):
    b = tk.Button(card, text=text, command=cmd, font=("Segoe UI", 11, "bold"),
                  bg=color, fg="white", activebackground=hover,
                  activeforeground="white", relief="flat", cursor="hand2", bd=0)
    b.pack(fill="x", padx=30, pady=7, ipady=7)
    b.bind("<Enter>", lambda e: b.config(bg=hover))
    b.bind("<Leave>", lambda e: b.config(bg=color))

id_entry = make_entry("Student ID (sirf number)")
name_entry = make_entry("Student Name")

tk.Frame(card, bg="white", height=10).pack()
make_button("Add Student", add_student, "#16a34a", "#15803d")
make_button("Start Attendance", start_attendance, "#2563eb", "#1d4ed8")
make_button("View Today's Report", show_report, "#7c3aed", "#6d28d9")
make_button("Export Report (CSV)", export_csv, "#ea580c", "#c2410c")

tk.Label(root, text="Camera band karne ke liye window par 'q' dabao",
         font=("Segoe UI", 9), bg=BG, fg="#64748b").pack()

# Footer (bottom-right corner)
tk.Label(root, text="Design by Priyanshu Sharma",
         font=("Segoe UI", 9, "italic"), bg=BG, fg="#475569"
         ).place(relx=1.0, rely=1.0, anchor="se", x=-15, y=-8)

root.mainloop()