import tkinter as tk
from tkinter import messagebox
import cv2, os, csv, sqlite3, pickle, time, subprocess, sys, shutil
from datetime import datetime, timedelta
import face_recognition

DB = "attendance.db"
DATASET = "dataset_color"
os.makedirs(DATASET, exist_ok=True)

def db():
    conn = sqlite3.connect(DB)
    conn.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
    conn.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER,
        date TEXT, time TEXT, UNIQUE(student_id, date))""")
    return conn

def build_encodings():
    encs, ids = [], []
    for folder in sorted(os.listdir(DATASET)):
        path = os.path.join(DATASET, folder)
        if not (os.path.isdir(path) and folder.isdigit()):
            continue
        for f in os.listdir(path):
            if not f.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            img = face_recognition.load_image_file(os.path.join(path, f))
            locs = face_recognition.face_locations(img)
            if len(locs) != 1:
                continue
            encs.append(face_recognition.face_encodings(img, locs)[0])
            ids.append(int(folder))
    with open("encodings.pickle", "wb") as fh:
        pickle.dump({"encodings": encs, "ids": ids}, fh)
    return len(encs), len(set(ids))

def add_student():
    sid, name = id_entry.get().strip(), name_entry.get().strip()
    if not sid.isdigit() or not name:
        messagebox.showerror("Error", "ID sirf number (1,2,3) aur Name bharo")
        return
    folder = f"{DATASET}/{int(sid)}"
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        os.remove(os.path.join(folder, f))

    TOTAL, count, last = 25, 0, 0
    cam = cv2.VideoCapture(0)
    while count < TOTAL:
        ok, frame = cam.read()
        if not ok:
            break
        small = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        locs = face_recognition.face_locations(rgb)
        if len(locs) == 1:
            t, r, b, l = [v * 2 for v in locs[0]]
            cv2.rectangle(frame, (l, t), (r, b), (0, 255, 0), 2)
            if time.time() - last > 0.5:
                count += 1
                cv2.imwrite(f"{folder}/{count}.jpg", frame)
                last = time.time()
        elif len(locs) > 1:
            cv2.putText(frame, "Sirf 1 face chahiye", (20, 80),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.putText(frame, f"Images: {count}/{TOTAL}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
        cv2.imshow("Registration - Q to Stop", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cam.release()
    cv2.destroyAllWindows()

    if count < 15:
        messagebox.showwarning("Warning", f"Sirf {count} photos aayi. Kam se kam 15 chahiye, dobara try karo.")
        return
    conn = db()
    conn.execute("INSERT OR REPLACE INTO students VALUES (?, ?)", (int(sid), name))
    conn.commit(); conn.close()
    n, s = build_encodings()
    messagebox.showinfo("Done", f"{name} add ho gaya. Total: {n} encodings, {s} students.")
    id_entry.delete(0, tk.END); name_entry.delete(0, tk.END)

child = {"p": None}

def start_attendance():
    if not os.path.exists("encodings.pickle"):
        messagebox.showerror("Error", "Pehle kam se kam 1 student add karo")
        return
    p = child["p"]
    if p and p.poll() is None:
        messagebox.showinfo("Info", "Attendance pehle se chal rahi hai")
        return
    base = os.path.dirname(os.path.abspath(__file__))
    py = os.path.join(base, "venv311", "Scripts", "python.exe")
    if not os.path.exists(py):
        py = sys.executable
    child["p"] = subprocess.Popen([py, os.path.join(base, "attendance_fr.py")], cwd=base)

def on_close():
    p = child["p"]
    if p and p.poll() is None:
        p.terminate()
    root.destroy()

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
    
def show_last_days():
    win = tk.Toplevel(root)
    win.title("Last 3 Days Report")
    win.configure(bg="#eef2f7")
    tk.Label(win, text="Last 3 Days - Present / Absent", font=("Segoe UI", 14, "bold"),
                 bg="#1e3a8a", fg="white", pady=10).pack(fill="x")
    txt = tk.Text(win, width=48, height=26, font=("Consolas", 11),
                      relief="flat", bg="white", padx=12, pady=10)
    txt.pack(padx=15, pady=15)
    txt.tag_config("d", foreground="#1e3a8a", font=("Consolas", 12, "bold"))
    txt.tag_config("p", foreground="#16a34a", font=("Consolas", 11, "bold"))
    txt.tag_config("a", foreground="#dc2626", font=("Consolas", 11, "bold"))
    labels = ["Aaj", "Kal", "Parso"]
    for i in range(3):
            day = datetime.now() - timedelta(days=i)
            date = day.strftime("%Y-%m-%d")
            present, absent = get_report(date)
            txt.insert(tk.END, f"=== {day.strftime('%d-%m-%Y')} ({labels[i]}) ===\n", "d")
            txt.insert(tk.END, f"PRESENT ({len(present)})\n", "p")
            for n, (sid, name, t) in enumerate(present, 1):
                txt.insert(tk.END, f"  {n}. {name} (ID {sid}) - {t}\n")
            txt.insert(tk.END, f"ABSENT ({len(absent)})\n", "a")
            for n, (sid, name) in enumerate(absent, 1):
                txt.insert(tk.END, f"  {n}. {name} (ID {sid})\n")
            txt.insert(tk.END, "\n")
    txt.config(state="disabled")

def manage_students():
    win = tk.Toplevel(root)
    win.title("Manage Students")
    win.configure(bg="#eef2f7")
    win.geometry("380x470")
    tk.Label(win, text="Students List", font=("Segoe UI", 14, "bold"),
             bg="#1e3a8a", fg="white", pady=10).pack(fill="x")
    lb = tk.Listbox(win, font=("Consolas", 12), height=14, selectmode="single",
                    relief="flat", activestyle="none")
    lb.pack(fill="both", expand=True, padx=15, pady=12)

    def refresh():
        lb.delete(0, tk.END)
        conn = db()
        rows = conn.execute("SELECT id, name FROM students ORDER BY id").fetchall()
        conn.close()
        for sid, name in rows:
            lb.insert(tk.END, f"{sid} - {name}")

    def delete_selected():
        sel = lb.curselection()
        if not sel:
            messagebox.showwarning("Warning", "Pehle list se student chuno", parent=win)
            return
        sid_text, name = lb.get(sel[0]).split(" - ", 1)
        sid = int(sid_text)
        if not messagebox.askyesno("Confirm",
                f"{name} (ID {sid}) ko delete karein?\nIski photos aur saari attendance bhi hat jayegi.",
                parent=win):
            return
        conn = db()
        conn.execute("DELETE FROM students WHERE id=?", (sid,))
        conn.execute("DELETE FROM attendance WHERE student_id=?", (sid,))
        conn.commit()
        conn.close()
        shutil.rmtree(f"{DATASET}/{sid}", ignore_errors=True)
        n, s = build_encodings()
        if n == 0 and os.path.exists("encodings.pickle"):
            os.remove("encodings.pickle")
        refresh()
        messagebox.showinfo("Done", f"{name} delete ho gaya.", parent=win)

    tk.Button(win, text="Delete Selected Student", command=delete_selected,
              font=("Segoe UI", 11, "bold"), bg="#dc2626", fg="white",
              activebackground="#b91c1c", activeforeground="white",
              relief="flat", cursor="hand2", bd=0).pack(fill="x", padx=15, pady=(0, 15), ipady=7)
    refresh()

# ---------- STYLED UI ----------


    # style


BG = "#eef2f7"
root = tk.Tk()
root.title("Face Attendance System")
root.geometry("420x790")
root.configure(bg=BG)
root.resizable(False, False)

header = tk.Frame(root, bg="#1e3a8a")
header.pack(fill="x")
tk.Label(header, text="SR Institute of Management and Technology",
         font=("Segoe UI", 11, "bold"), bg="#1e3a8a", fg="#fde68a",
         wraplength=400).pack(pady=(14, 0))
tk.Label(header, text="Face Attendance System", font=("Segoe UI", 18, "bold"),
         bg="#1e3a8a", fg="white").pack(pady=(4, 2))
tk.Label(header, text="Smart face recognition attendance", font=("Segoe UI", 9),
         bg="#1e3a8a", fg="#bfdbfe").pack(pady=(0, 14))

wrap = tk.Frame(root, bg=BG, width=360, height=560)
wrap.pack(pady=25)
shadow = tk.Frame(wrap, bg="#c3cad6")
shadow.place(x=8, y=8, width=340, height=540)
card = tk.Frame(wrap, bg="white")
card.place(x=0, y=0, width=340, height=540)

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
make_button("Last 3 Days Report", show_last_days, "#0d9488", "#0f766e")
make_button("Manage / Delete Students", manage_students, "#dc2626", "#b91c1c")

tk.Label(root, text="Camera band karne ke liye window par 'q' dabao",
         font=("Segoe UI", 9), bg=BG, fg="#64748b").pack()

tk.Label(root, text="Design by Priyanshu Sharma",
         font=("Segoe UI", 9, "italic"), bg=BG, fg="#475569"
         ).place(relx=1.0, rely=1.0, anchor="se", x=-15, y=-8)
root.protocol("WM_DELETE_WINDOW" , on_close)
root.mainloop()