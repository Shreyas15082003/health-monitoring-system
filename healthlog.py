import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime

# -------------------- DATABASE SETUP --------------------
conn = sqlite3.connect("health_log.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS health_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    log_date TEXT,
    calories INTEGER,
    steps INTEGER,
    water REAL,
    sleep REAL,
    FOREIGN KEY(user_id) REFERENCES users(user_id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    message TEXT,
    log_date TEXT
)
""")

cursor.execute("DROP TRIGGER IF EXISTS sleep_alert")
cursor.execute("""
CREATE TRIGGER sleep_alert
AFTER INSERT ON health_logs
FOR EACH ROW
WHEN CAST(NEW.sleep AS REAL) < 4.0
BEGIN
    INSERT INTO alerts (message, log_date)
    VALUES ('⚠️ Low Sleep Detected (<4 hours)', NEW.log_date);
END;
""")
conn.commit()


# -------------------- MAIN APPLICATION --------------------
root = tk.Tk()
root.title("💪 Health Log Monitoring App")
root.geometry("950x700")
root.configure(bg="#202030")

# Style configuration
style = ttk.Style()
style.configure("TLabel", background="#202030", foreground="white", font=("Segoe UI", 11))
style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=8)
style.configure("TEntry", font=("Segoe UI", 10))
style.configure("TFrame", background="#2b2b3c")


# -------------------- CONSOLE OUTPUT --------------------
console = tk.Text(root, height=15, width=110, bg="#151521", fg="#00FF00", font=("Consolas", 10))
console.place(x=40, y=420)

def log_console(message):
    console.insert(tk.END, f"{datetime.now().strftime('%H:%M:%S')} ➤ {message}\n")
    console.see(tk.END)


# -------------------- FUNCTIONS --------------------
def add_user():
    name = entry_name.get()
    if name:
        cursor.execute("INSERT INTO users (name) VALUES (?)", (name,))
        conn.commit()
        log_console(f"✅ User '{name}' added.")
        entry_name.delete(0, tk.END)
        refresh_users()
    else:
        messagebox.showwarning("Warning", "Enter user name!")


def delete_user():
    if not combo_user.get():
        messagebox.showwarning("Warning", "Select a user to delete!")
        return

    user_id, name = combo_user.get().split(" - ")

    confirm = messagebox.askyesno("Delete User",
                                  f"Are you sure you want to delete user '{name}' and all their logs?")
    if confirm:
        cursor.execute("DELETE FROM health_logs WHERE user_id=?", (user_id,))
        cursor.execute("DELETE FROM users WHERE user_id=?", (user_id,))
        conn.commit()

        log_console(f"🗑️ User '{name}' deleted.")
        refresh_users()


def log_health_data():
    try:
        user_id = combo_user.get().split(" - ")[0]
        calories = int(entry_calories.get())
        steps = int(entry_steps.get())
        water = float(entry_water.get())
        sleep = float(entry_sleep.get())

        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO health_logs (user_id, log_date, calories, steps, water, sleep)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, date, calories, steps, water, sleep))
        conn.commit()

        log_console(f"📝 Log added for User {user_id}.")

        cursor.execute("SELECT message FROM alerts WHERE log_date=?", (date,))
        alert = cursor.fetchone()
        if alert:
            log_console(f"🚨 ALERT: {alert[0]}")

        entry_calories.delete(0, tk.END)
        entry_steps.delete(0, tk.END)
        entry_water.delete(0, tk.END)
        entry_sleep.delete(0, tk.END)

    except Exception as e:
        messagebox.showerror("Error", f"Invalid Input: {e}")


def show_alerts():
    cursor.execute("SELECT * FROM alerts ORDER BY alert_id DESC")
    alerts = cursor.fetchall()
    log_console("🔔 Recent Alerts:")
    for a in alerts:
        log_console(f"{a[2]} - {a[1]}")


def export_logs():
    filename = filedialog.asksaveasfilename(defaultextension=".txt",
                                            filetypes=[("Text Files", "*.txt")])
    if not filename:
        return

    cursor.execute("""
        SELECT u.name, h.log_date, h.calories, h.steps, h.water, h.sleep
        FROM users u
        JOIN health_logs h ON u.user_id = h.user_id
    """)

    records = cursor.fetchall()

    with open(filename, "w") as f:
        for r in records:
            f.write(f"{r}\n")

    log_console("📤 Health logs exported successfully.")


def view_joined_data():
    cursor.execute("""
        SELECT u.name, h.log_date, h.calories, h.steps, h.water, h.sleep
        FROM users u
        JOIN health_logs h ON u.user_id = h.user_id
        ORDER BY h.log_date DESC
    """)
    records = cursor.fetchall()
    log_console("📊 Combined User Data:")
    for row in records:
        log_console(f"{row}")


def view_summary():
    cursor.execute("""
        SELECT u.name,
               SUM(h.calories),
               SUM(h.steps),
               AVG(h.water),
               AVG(h.sleep)
        FROM users u
        JOIN health_logs h ON u.user_id = h.user_id
        GROUP BY u.user_id
    """)

    data = cursor.fetchall()
    log_console("📘 User Summary Report:")
    for d in data:
        log_console(f"👤 {d[0]} | 🔥 {d[1]} kcal | 🚶 {d[2]} steps | 💧 {d[3]:.1f} L | 💤 {d[4]:.1f} hrs")


def clear_console():
    console.delete(1.0, tk.END)


def refresh_users():
    cursor.execute("SELECT user_id, name FROM users")
    users = cursor.fetchall()
    combo_user["values"] = [f"{u[0]} - {u[1]}" for u in users]


# -------------------- UI LAYOUT --------------------
# Title
tk.Label(root, text="💪 HEALTH LOG MONITORING SYSTEM", bg="#202030",
         fg="cyan", font=("Segoe UI", 18, "bold")).place(x=220, y=10)

# User Section Frame
frame_user = ttk.Frame(root)
frame_user.place(x=40, y=60, width=850, height=100)

ttk.Label(frame_user, text="User Name:").place(x=20, y=20)
entry_name = ttk.Entry(frame_user, width=30)
entry_name.place(x=120, y=20)

ttk.Button(frame_user, text="Add User", command=add_user).place(x=350, y=17)
ttk.Button(frame_user, text="Delete User", command=delete_user).place(x=450, y=17)

# Health Log Frame
frame_log = ttk.Frame(root)
frame_log.place(x=40, y=180, width=850, height=160)

ttk.Label(frame_log, text="Select User:").place(x=20, y=20)
combo_user = ttk.Combobox(frame_log, width=30, state="readonly")
combo_user.place(x=120, y=20)
refresh_users()

ttk.Label(frame_log, text="Calories:").place(x=20, y=70)
entry_calories = ttk.Entry(frame_log, width=10)
entry_calories.place(x=120, y=70)

ttk.Label(frame_log, text="Steps:").place(x=200, y=70)
entry_steps = ttk.Entry(frame_log, width=10)
entry_steps.place(x=260, y=70)

ttk.Label(frame_log, text="Water (L):").place(x=350, y=70)
entry_water = ttk.Entry(frame_log, width=10)
entry_water.place(x=430, y=70)

ttk.Label(frame_log, text="Sleep (hrs):").place(x=520, y=70)
entry_sleep = ttk.Entry(frame_log, width=10)
entry_sleep.place(x=610, y=70)

ttk.Button(frame_log, text="Add Log", command=log_health_data).place(x=720, y=20)
ttk.Button(frame_log, text="Show Alerts", command=show_alerts).place(x=720, y=60)

# Bottom Buttons
ttk.Button(root, text="View Joined Data", command=view_joined_data).place(x=40, y=360)
ttk.Button(root, text="View Summary", command=view_summary).place(x=180, y=360)
ttk.Button(root, text="Export Logs", command=export_logs).place(x=300, y=360)
ttk.Button(root, text="Clear Console", command=clear_console).place(x=420, y=360)


# -------------------- RUN --------------------
log_console("💡 Application Started Successfully.")
root.mainloop()
conn.close()
