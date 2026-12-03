import sqlite3
import csv
from datetime import datetime

date = input("Date (YYYY-MM-DD) ya Enter dabao aaj ke liye: ").strip()
if not date:
    date = datetime.now().strftime("%Y-%m-%d")

conn = sqlite3.connect("attendance.db")
c = conn.cursor()

# Present students
present = c.execute("""
    SELECT students.id, students.name, attendance.time
    FROM attendance
    JOIN students ON students.id = attendance.student_id
    WHERE attendance.date = ?
    ORDER BY attendance.time
""", (date,)).fetchall()

present_ids = {row[0] for row in present}

# Absent students
all_students = c.execute("SELECT id, name FROM students ORDER BY id").fetchall()
absent = [(sid, name) for sid, name in all_students if sid not in present_ids]

# Terminal mein print
print(f"\n===== ATTENDANCE REPORT: {date} =====")

print(f"\nPRESENT ({len(present)}):")
if present:
    for i, (sid, name, time) in enumerate(present, 1):
        print(f"  {i}. {name} (ID {sid}) - {time}")
else:
    print("  Koi present nahi")

print(f"\nABSENT ({len(absent)}):")
if absent:
    for i, (sid, name) in enumerate(absent, 1):
        print(f"  {i}. {name} (ID {sid})")
else:
    print("  Koi absent nahi")

# CSV file
filename = f"report_{date}.csv"
with open(filename, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["ID", "Name", "Date", "Time", "Status"])
    for sid, name, time in present:
        w.writerow([sid, name, date, time, "Present"])
    w.writerow([])
    for sid, name in absent:
        w.writerow([sid, name, date, "-", "Absent"])

conn.close()
print(f"\nReport save ho gayi: {filename}")