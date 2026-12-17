import os
import sqlite3
import sys
import tkinter as tk
from datetime import date, timedelta
from pathlib import Path

import customtkinter as ctk

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


def get_database_path() -> Path:
  if sys.platform == "darwin":
    data_dir = Path.home() / "Library" / "Application Support" / "Task Manager"
  elif os.name == "nt":
    local_app_data = os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
    data_dir = Path(local_app_data) / "Task Manager"
  else:
    data_dir = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "task-manager"
  data_dir.mkdir(parents=True, exist_ok=True)
  return data_dir / "tasks.db"


class TaskDatabase:

  def __init__(self, db_name: str | Path | None = None):
    database_path = get_database_path() if db_name is None else db_name
    self.conn = sqlite3.connect(database_path)
    self.create_table()

  def create_table(self):
    with self.conn:
      self.conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0,
                    task_date TEXT NOT NULL
                )
            """)
      columns = {
          row[1] for row in self.conn.execute("PRAGMA table_info(tasks)")
      }
      if "task_date" not in columns:
        self.conn.execute("ALTER TABLE tasks ADD COLUMN task_date TEXT")
        self.conn.execute(
            "UPDATE tasks SET task_date = ? WHERE task_date IS NULL",
            (date.today().isoformat(),),
        )

  def get_tasks(
      self, filter_mode: str = "All", task_date: date | str | None = None
  ):
    selected_date = task_date or date.today()
    if isinstance(selected_date, date):
      selected_date = selected_date.isoformat()
    query = (
        "SELECT id, title, priority, completed FROM tasks WHERE task_date = ?"
    )
    parameters = [selected_date]
    if filter_mode == "Active":
      query += " AND completed = 0"
    elif filter_mode == "Completed":
      query += " AND completed = 1"
    query += " ORDER BY completed ASC, id DESC"
    return self.conn.execute(query, parameters).fetchall()

  def add_task(
      self, title: str, priority: str, task_date: date | str | None = None
  ):
    selected_date = task_date or date.today()
    if isinstance(selected_date, date):
      selected_date = selected_date.isoformat()
    with self.conn:
      self.conn.execute(
          "INSERT INTO tasks (title, priority, task_date) VALUES (?, ?, ?)",
          (title, priority, selected_date),
      )

  def toggle_task(self, task_id: int, completed: bool):
    with self.conn:
      self.conn.execute(
          "UPDATE tasks SET completed = ? WHERE id = ?",
          (int(completed), task_id),
      )

  def delete_task(self, task_id: int):
    with self.conn:
      self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))


class TaskManagerApp(ctk.CTk):

  def __init__(self):
    super().__init__()
    self.db = TaskDatabase()
    self.selected_date = date.today()
    self.title("Task Manager")
    icon_path = Path(__file__).resolve().parent / "assets" / "task-manager.gif"
    self._window_icon = tk.PhotoImage(file=str(icon_path))
    self.iconphoto(True, self._window_icon)
    self.geometry("600x500")
    self.minsize(480, 400)

    self._build_ui()
    self.refresh_tasks()

  def _build_ui(self):
    date_frame = ctk.CTkFrame(self)
    date_frame.pack(fill="x", padx=16, pady=(16, 8))

    previous_btn = ctk.CTkButton(
        date_frame, text="<", width=44, command=lambda: self._change_date(-1)
    )
    previous_btn.pack(side="left", padx=(8, 4), pady=8)

    self.date_entry = ctk.CTkEntry(date_frame, width=120, justify="center")
    self.date_entry.pack(side="left", padx=4, pady=8)
    self.date_entry.bind("<Return>", lambda event: self._show_date())

    view_date_btn = ctk.CTkButton(
        date_frame, text="View", width=56, command=self._show_date
    )
    view_date_btn.pack(side="left", padx=4, pady=8)

    today_btn = ctk.CTkButton(
        date_frame, text="Today", width=64, command=self._show_today
    )
    today_btn.pack(side="left", padx=4, pady=8)

    next_btn = ctk.CTkButton(
        date_frame, text=">", width=44, command=lambda: self._change_date(1)
    )
    next_btn.pack(side="left", padx=(4, 8), pady=8)
    self._sync_date_entry()

    # Top Input Frame
    input_frame = ctk.CTkFrame(self)
    input_frame.pack(fill="x", padx=16, pady=(0, 8))

    self.task_entry = ctk.CTkEntry(
        input_frame, placeholder_text="Enter a new task..."
    )
    self.task_entry.pack(side="left", fill="x", expand=True, padx=(10, 8), pady=10)
    self.task_entry.bind("<Return>", lambda event: self.handle_add())

    self.priority_menu = ctk.CTkOptionMenu(
        input_frame, values=["Low", "Medium", "High"], width=100
    )
    self.priority_menu.set("Medium")
    self.priority_menu.pack(side="left", padx=4, pady=10)

    add_btn = ctk.CTkButton(
        input_frame, text="Add", width=80, command=self.handle_add
    )
    add_btn.pack(side="left", padx=(4, 10), pady=10)

    # Center Scrollable Task List
    self.list_frame = ctk.CTkScrollableFrame(self)
    self.list_frame.pack(fill="both", expand=True, padx=16, pady=8)

    # Bottom Filter & Status Bar
    footer_frame = ctk.CTkFrame(self)
    footer_frame.pack(fill="x", padx=16, pady=(8, 16))

    self.status_label = ctk.CTkLabel(footer_frame, text="0 tasks remaining")
    self.status_label.pack(side="left", padx=12, pady=8)

    self.filter_var = ctk.StringVar(value="All")
    filter_tabs = ctk.CTkSegmentedButton(
        footer_frame,
        values=["All", "Active", "Completed"],
        variable=self.filter_var,
        command=lambda _: self.refresh_tasks(),
    )
    filter_tabs.pack(side="right", padx=12, pady=8)

  def handle_add(self):
    title = self.task_entry.get().strip()
    if not title:
      return
    self.db.add_task(title, self.priority_menu.get(), self.selected_date)
    self.task_entry.delete(0, "end")
    self.refresh_tasks()

  def _sync_date_entry(self):
    self.date_entry.delete(0, "end")
    self.date_entry.insert(0, self.selected_date.isoformat())

  def _change_date(self, days: int):
    self.selected_date += timedelta(days=days)
    self._sync_date_entry()
    self.refresh_tasks()

  def _show_date(self):
    value = self.date_entry.get().strip()
    try:
      selected_date = date.fromisoformat(value)
    except ValueError:
      self.status_label.configure(text="Enter a date as YYYY-MM-DD")
      return
    if selected_date.isoformat() != value:
      self.status_label.configure(text="Enter a date as YYYY-MM-DD")
      return
    self.selected_date = selected_date
    self.refresh_tasks()

  def _show_today(self):
    self.selected_date = date.today()
    self._sync_date_entry()
    self.refresh_tasks()

  def refresh_tasks(self):
    for widget in self.list_frame.winfo_children():
      widget.destroy()

    tasks = self.db.get_tasks(self.filter_var.get(), self.selected_date)
    active_count = sum(
        1 for t in self.db.get_tasks("Active", self.selected_date)
    )
    self.status_label.configure(
        text=(
            f"{self.selected_date.isoformat()} - {active_count} task"
            f"{'s' if active_count != 1 else ''} remaining"
        )
    )

    priority_colors = {
        "High": "#E05A47",
        "Medium": "#E0A847",
        "Low": "#47A8E0",
    }

    for task_id, title, priority, completed in tasks:
      row = ctk.CTkFrame(self.list_frame)
      row.pack(fill="x", pady=4, padx=4)

      var = ctk.BooleanVar(value=bool(completed))
      checkbox = ctk.CTkCheckBox(
          row,
          text=title,
          variable=var,
          command=lambda tid=task_id, v=var: self._on_toggle(tid, v.get()),
      )
      checkbox.pack(side="left", padx=10, pady=8, fill="x", expand=True)

      badge = ctk.CTkLabel(
          row,
          text=priority,
          text_color=priority_colors.get(priority, "gray"),
          font=ctk.CTkFont(size=12, weight="bold"),
      )
      badge.pack(side="left", padx=10)

      del_btn = ctk.CTkButton(
          row,
          text="Delete",
          width=60,
          fg_color="transparent",
          border_width=1,
          text_color=("gray10", "gray90"),
          command=lambda tid=task_id: self._on_delete(tid),
      )
      del_btn.pack(side="right", padx=10, pady=6)

  def _on_toggle(self, task_id: int, state: bool):
    self.db.toggle_task(task_id, state)
    self.refresh_tasks()

  def _on_delete(self, task_id: int):
    self.db.delete_task(task_id)
    self.refresh_tasks()


if __name__ == "__main__":
  if tk.TkVersion < 8.6:
    raise SystemExit(
        "Task Manager requires Tk 8.6 or newer. "
        f"This Python uses Tk {tk.TkVersion:.1f}. "
        "Install the current Python for macOS from python.org, then run "
        "`python3 app.py` with that Python."
    )
  app = TaskManagerApp()
  app.mainloop()
