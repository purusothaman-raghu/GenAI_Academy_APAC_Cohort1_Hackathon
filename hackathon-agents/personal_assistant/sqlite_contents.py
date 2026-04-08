import sqlite3
conn = sqlite3.connect("assistant.db")
print("--- TASKS ---")
print(conn.execute("SELECT * FROM tasks").fetchall())
print("\n--- EVENTS ---")
print(conn.execute("SELECT * FROM calendar").fetchall())
conn.close()
