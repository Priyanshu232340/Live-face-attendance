import sqlite3

conn = sqlite3.connect("attendance.db")
c = conn.cursor()

print("\n--- STUDENTS ---")
for sid, name in c.execute("SELECT id, name FROM students"):
    print(f"ID {sid}: {name}")

print("\n--- ATTENDANCE ---")
rows = c.execute("""
    SELECT students.name, attendance.date, attendance.time
    FROM attendance
    JOIN students ON students.id = attendance.student_id
    ORDER BY attendance.date DESC, attendance.time DESC
""").fetchall()

if rows:
    for name, date, time in rows:
        print(f"{date}  {time}  {name}")
else:
    print("Abhi koi attendance nahi lagi.")

conn.close()