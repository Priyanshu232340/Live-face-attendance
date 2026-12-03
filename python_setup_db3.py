import sqlite3

conn = sqlite3.connect("attendance.db")
c = conn.cursor()

c.execute("""CREATE TABLE IF NOT EXISTS students (
id INTEGER PRIMARY KEY,
name TEXT NOT NULL)""")

c.execute("""CREATE TABLE IF NOT EXISTS attendance (
id INTEGER PRIMARY KEY AUTOINCREMENT,
student_id INTEGER,
date TEXT,
time TEXT,
UNIQUE(Student_id, date))""")


while True:
    sid = input("Student ID (for deleting press q): ")
    if sid.lower() == "q":
        break
    name =input("Name:")
    c.execute("INSERT OR REPLACE INTO Students VALUES (?,?)",(int(sid),name))
    conn.commit()
conn.close()
print("done!")
