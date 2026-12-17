import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

from app import TaskDatabase


class TaskDatabaseDateTests(unittest.TestCase):

  def test_tasks_are_saved_and_filtered_by_date(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      database_path = Path(temp_dir) / "tasks.db"
      first_day = date(2026, 12, 15)
      second_day = date(2026, 12, 16)
      database = TaskDatabase(database_path)

      database.add_task("Review yesterday", "High", first_day)
      database.add_task("Plan today", "Medium", second_day)

      self.assertEqual(
          [task[1] for task in database.get_tasks(task_date=first_day)],
          ["Review yesterday"],
      )
      self.assertEqual(
          [task[1] for task in database.get_tasks(task_date=second_day)],
          ["Plan today"],
      )
      database.conn.close()

      reopened_database = TaskDatabase(database_path)
      self.assertEqual(
          [task[1] for task in reopened_database.get_tasks(task_date=first_day)],
          ["Review yesterday"],
      )
      reopened_database.conn.close()

  def test_existing_tasks_are_assigned_to_today_during_migration(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      database_path = Path(temp_dir) / "tasks.db"
      connection = sqlite3.connect(database_path)
      connection.execute("""
          CREATE TABLE tasks (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              title TEXT NOT NULL,
              priority TEXT NOT NULL,
              completed INTEGER NOT NULL DEFAULT 0
          )
      """)
      connection.execute(
          "INSERT INTO tasks (title, priority) VALUES (?, ?)",
          ("Existing task", "Low"),
      )
      connection.commit()
      connection.close()

      database = TaskDatabase(database_path)
      self.assertEqual(
          [task[1] for task in database.get_tasks(task_date=date.today())],
          ["Existing task"],
      )
      database.conn.close()


if __name__ == "__main__":
  unittest.main()
