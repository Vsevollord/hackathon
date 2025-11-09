import tkinter as tk
import os

# Путь к базе данных
DB_PATH = r'C:\Users\admin\PycharmProjects\Hahaton\Hackaton.db'

# Импорты из других файлов
from database import DatabaseManager
from login_window import LoginWindow
from student_app import StudentApp
from admin_app import AdminApp


def main():
    db_manager = DatabaseManager(DB_PATH)
    db_manager.update_existing_tasks_with_types()
    db_manager.update_all_ratings()
    root = tk.Tk()

    def on_login_success(user_id, role):
        root.destroy()
        app_root = tk.Tk()

        if role == 'admin':
            AdminApp(app_root, db_manager)
        else:
            StudentApp(app_root, db_manager, user_id)

        app_root.mainloop()

    login_window = LoginWindow(root, db_manager, on_login_success)
    root.mainloop()


if __name__ == "__main__":
    main()