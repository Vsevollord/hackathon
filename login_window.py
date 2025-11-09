import tkinter as tk
from tkinter import ttk, messagebox
from managers import AuthManager

class LoginWindow:
    def __init__(self, root, db_manager, on_login_success):
        self.root = root
        self.db = db_manager
        self.on_login_success = on_login_success
        self.setup_ui()

    def setup_ui(self):
        self.root.title("Учебный портал - Вход")
        self.root.geometry("400x300")

        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="🎓 Учебный Портал", font=("Arial", 16, "bold")).pack(pady=20)

        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=10)

        self.setup_login_tab(ttk.Frame(notebook))
        self.setup_register_tab(ttk.Frame(notebook))

        notebook.add(self.login_frame, text="Вход")
        notebook.add(self.register_frame, text="Регистрация")

    def setup_login_tab(self, parent):
        self.login_frame = parent

        ttk.Label(parent, text="ФИО:").pack(anchor="w", pady=5)
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT Name FROM Users')
        user_names = [row[0] for row in cursor.fetchall()]
        conn.close()

        self.login_name = ttk.Combobox(parent, values=user_names)
        self.login_name.pack(fill=tk.X, pady=5)

        ttk.Label(parent, text="Группа:").pack(anchor="w", pady=5)
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT DISTINCT "Group" FROM Users')
        groups = [row[0] for row in cursor.fetchall()]
        conn.close()

        self.login_group = ttk.Combobox(parent, values=groups)
        self.login_group.pack(fill=tk.X, pady=5)

        ttk.Button(parent, text="Войти", command=self.login).pack(pady=10)

    def setup_register_tab(self, parent):
        self.register_frame = parent

        ttk.Label(parent, text="ФИО:").pack(anchor="w", pady=5)
        self.reg_name = ttk.Entry(parent)
        self.reg_name.pack(fill=tk.X, pady=5)

        ttk.Label(parent, text="Группа:").pack(anchor="w", pady=5)
        self.reg_group = ttk.Combobox(parent, values=["ИДБ-25-04", "ИДБ-25-03"])
        self.reg_group.pack(fill=tk.X, pady=5)

        ttk.Label(parent, text="Поток:").pack(anchor="w", pady=5)
        self.reg_potok = ttk.Combobox(parent, values=["09.03.01"])
        self.reg_potok.pack(fill=tk.X, pady=5)

        ttk.Button(parent, text="Зарегистрироваться", command=self.register).pack(pady=10)

    def login(self):
        name = self.login_name.get().strip()
        group = self.login_group.get().strip()

        if not name or not group:
            messagebox.showerror("Ошибка", "Заполните все поля")
            return

        auth = AuthManager(self.db)
        user_id = auth.login_user(name, group)

        if user_id:
            # Проверяем, является ли пользователь администратором
            if auth.is_admin(user_id):
                self.on_login_success(user_id, 'admin')
            else:
                self.on_login_success(user_id, 'student')
        else:
            messagebox.showerror("Ошибка", "Пользователь не найден")

    def register(self):
        name = self.reg_name.get().strip()
        group = self.reg_group.get().strip()
        potok = self.reg_potok.get().strip()

        if not all([name, group, potok]):
            messagebox.showerror("Ошибка", "Заполните все поля")
            return

        user_id = self.db.register_user(name, group, potok)

        if user_id:
            messagebox.showinfo("Успех", "Регистрация завершена!")
            self.on_login_success(user_id, 'student')
        else:
            messagebox.showerror("Ошибка", "Пользователь уже существует")