import tkinter as tk
from tkinter import ttk, messagebox


class AdminApp:
    def __init__(self, root, db_manager):
        self.root = root
        self.db = db_manager
        self.setup_ui()
        self.show_tasks_management()

    def setup_ui(self):
        self.root.title("Панель администратора")
        self.root.geometry("1200x800")

        # Верхняя панель
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)

        ttk.Label(top_frame, text="⚙️ Панель администратора",
                  font=("Arial", 14, "bold")).pack(side=tk.LEFT)

        # Навигация
        nav_frame = ttk.Frame(top_frame)
        nav_frame.pack(side=tk.RIGHT)

        for text, command in [
            ("📝 Задачи", self.show_tasks_management),
            ("👥 Студенты", self.show_students_management),
            ("📊 Статистика", self.show_statistics),
            ("🔄 Обновить TP", self.update_tps),
            ("🚪 Выйти", self.logout),
        ]:
            ttk.Button(nav_frame, text=text, command=command).pack(side=tk.LEFT, padx=2)

        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)

    def clear_main_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()
    # Обработчик добавления задачи
    def add_task_handler(self):
        try:
            # Получаем значения из полей ввода
            group = self.entries['group_entry'].get()
            potok = self.entries['potok_entry'].get()
            subject = self.entries['subject_entry'].get()
            points = int(self.entries['points_entry'].get())
            deadline = self.entries['deadline_entry'].get()
            info = self.entries['info_entry'].get()

            if not all([group, potok, subject, deadline, info]):
                messagebox.showerror("Ошибка", "Заполните все поля")
                return

            # Используем метод add_task из DatabaseManager с правильными параметрами
            task_id = self.db.add_task(group, potok, subject, points, deadline, info)
            messagebox.showinfo("Успех", f"Задача добавлена! ID: {task_id}")

            # Очистка полей
            for entry in self.entries.values():
                if isinstance(entry, ttk.Entry):
                    entry.delete(0, tk.END)
                elif isinstance(entry, ttk.Combobox):
                    entry.set('')

            # Обновляем список задач
            self.show_tasks_list()

        except ValueError:
            messagebox.showerror("Ошибка", "Баллы должны быть числом")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при добавлении: {str(e)}")

    # Управление задачами
    def show_tasks_management(self):
        self.clear_main_frame()
        ttk.Label(self.main_frame, text="📝 Управление задачами",
                  font=("Arial", 16, "bold")).pack(pady=10)

        # Форма добавления задачи
        add_frame = ttk.LabelFrame(self.main_frame, text="Добавить новую задачу", padding="10")
        add_frame.pack(fill=tk.X, pady=10, padx=10)

        # Поля формы
        fields = [
            ("Группа:", "group_entry", ["ИДБ-25-04", "ИДБ-25-03"]),
            ("Поток:", "potok_entry", ["09.03.01"]),
            ("Предмет:", "subject_entry", ["math", "physics", "programming"]),
            ("Баллы:", "points_entry", []),
            ("Дедлайн (дд.мм.гггг):", "deadline_entry", []),
            ("Описание:", "info_entry", [])
        ]

        self.entries = {}  # Делаем entries атрибутом класса
        for i, (label, key, values) in enumerate(fields):
            ttk.Label(add_frame, text=label).grid(row=i, column=0, sticky="w", pady=2)
            if values:
                entry = ttk.Combobox(add_frame, values=values)
            else:
                entry = ttk.Entry(add_frame)
            entry.grid(row=i, column=1, sticky="ew", pady=2, padx=5)
            self.entries[key] = entry

        add_frame.columnconfigure(1, weight=1)

        # Кнопка добавления задачи
        ttk.Button(add_frame, text="Добавить задачу",
                   command=self.add_task_handler).grid(row=len(fields), column=1, sticky="e", pady=10)

        # Список задач
        self.show_tasks_list()

    # Показать список задач
    def show_tasks_list(self):
        # Сначала найдем и удалим существующий фрейм с задачами, если он есть
        for widget in self.main_frame.winfo_children():
            if isinstance(widget, ttk.LabelFrame) and "Все задачи" in widget.cget('text'):
                widget.destroy()
                break

        # Создаем новый фрейм для задач
        tasks_frame = ttk.LabelFrame(self.main_frame, text="Все задачи", padding="10")
        tasks_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=10)

        tasks = self.db.get_all_tasks()

        if not tasks:
            ttk.Label(tasks_frame, text="Нет задач").pack(pady=20)
            return

        # Таблица задач
        tree = ttk.Treeview(tasks_frame,
                            columns=("id", "group", "subject", "points", "deadline", "info", "tp", "actions"),
                            show="headings")

        columns = [
            ("id", "ID"),
            ("group", "Группа"),
            ("subject", "Предмет"),
            ("points", "Баллы"),
            ("deadline", "Дедлайн"),
            ("info", "Описание"),
            ("tp", "Приоритет"),
            ("actions", "Действия")
        ]

        for col, text in columns:
            tree.heading(col, text=text)
            if col == "actions":
                tree.column(col, width=150)
            else:
                tree.column(col, width=100)

        for task in tasks:
            tp_text = {1: "Обычный", 2: "Срочный", 3: "Просрочено"}.get(task.get('tp', 1), "Неизвестно")

            # Вставляем задачу без кнопок действий
            item = tree.insert("", "end", values=(
                task['id'], task['group'], task['subject'],
                task['hardPoints'], task['deadline'], task['info'], tp_text, ""
            ))

            # Сохраняем ID задачи в элементе дерева
            tree.set(item, "actions", f"{task['id']}")

        # Фрейм для кнопок действий
        actions_frame = ttk.Frame(tasks_frame)
        actions_frame.pack(fill=tk.X, pady=10)

        # Кнопки управления
        ttk.Button(actions_frame, text="🔄 Обновить список",
                   command=self.show_tasks_list).pack(side=tk.LEFT, padx=5)

        ttk.Button(actions_frame, text="✏️ Редактировать выбранную",
                   command=self.edit_selected_task).pack(side=tk.LEFT, padx=5)

        ttk.Button(actions_frame, text="🗑️ Удалить выбранную",
                   command=self.delete_selected_task).pack(side=tk.LEFT, padx=5)

        scrollbar = ttk.Scrollbar(tasks_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tasks_tree = tree

    # Редактировать выбранную задачу
    def edit_selected_task(self):
        selection = self.tasks_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите задачу для редактирования")
            return

        item = selection[0]
        task_id = int(self.tasks_tree.item(item, "values")[0])

        # Получаем текущие данные задачи
        task_info = self.db.get_task_info(task_id)
        if not task_info:
            messagebox.showerror("Ошибка", "Задача не найдена")
            return

        # Создаем диалоговое окно редактирования
        self.show_edit_task_dialog(task_info)

    # Показать диалог редактирования задачи
    def show_edit_task_dialog(self, task_info):

        dialog = tk.Toplevel(self.root)
        dialog.title("Редактирование задачи")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="✏️ Редактирование задачи",
                  font=("Arial", 14, "bold")).pack(pady=10)

        # Форма редактирования
        edit_frame = ttk.Frame(dialog, padding="10")
        edit_frame.pack(fill=tk.BOTH, expand=True, padx=20)

        fields = [
            ("ID задачи:", "id_entry", [], str(task_info['id']), True),
            ("Группа:", "group_entry", ["ИДБ-25-04", "ИДБ-25-03"], task_info['group'], False),
            ("Поток:", "potok_entry", ["09.03.01"], task_info['potok'], False),
            ("Предмет:", "subject_entry", ["math", "physics", "programming"], task_info['subject'], False),
            ("Баллы:", "points_entry", [], str(task_info['hardPoints']), False),
            ("Дедлайн (дд.мм.гггг):", "deadline_entry", [], task_info['deadline'], False),
            ("Описание:", "info_entry", [], task_info['info'], False)
        ]

        entries = {}
        for i, (label, key, values, default_value, readonly) in enumerate(fields):
            ttk.Label(edit_frame, text=label).grid(row=i, column=0, sticky="w", pady=5)

            if values:
                entry = ttk.Combobox(edit_frame, values=values)
            else:
                entry = ttk.Entry(edit_frame)

            entry.insert(0, default_value)
            if readonly:
                entry.config(state="readonly")

            entry.grid(row=i, column=1, sticky="ew", pady=5, padx=5)
            entries[key] = entry

        edit_frame.columnconfigure(1, weight=1)

        def save_changes():
            try:
                group = entries['group_entry'].get()
                potok = entries['potok_entry'].get()
                subject = entries['subject_entry'].get()
                points = int(entries['points_entry'].get())
                deadline = entries['deadline_entry'].get()
                info = entries['info_entry'].get()

                if not all([group, potok, subject, deadline, info]):
                    messagebox.showerror("Ошибка", "Заполните все поля")
                    return

                # Проверяем формат даты
                try:
                    day, month, year = map(int, deadline.split('.'))
                    if len(str(year)) != 4:
                        raise ValueError("Год должен быть 4-значным")
                except ValueError:
                    messagebox.showerror("Ошибка", "Неверный формат даты. Используйте дд.мм.гггг")
                    return

                # Сохраняем изменения
                self.db.edit_task(task_info['id'], group, potok, subject, points, deadline, info)
                messagebox.showinfo("Успех", "Задача успешно обновлена!")
                dialog.destroy()
                self.show_tasks_list()

            except ValueError:
                messagebox.showerror("Ошибка", "Баллы должны быть числом")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка при обновлении: {str(e)}")

        def cancel_edit():
            dialog.destroy()

        # Кнопки
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, pady=10, padx=20)

        ttk.Button(button_frame, text="💾 Сохранить",
                   command=save_changes).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="❌ Отмена",
                   command=cancel_edit).pack(side=tk.RIGHT, padx=5)

    # Удалить выбранную задачу
    def delete_selected_task(self):
        selection = self.tasks_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите задачу для удаления")
            return

        item = selection[0]
        task_id = int(self.tasks_tree.item(item, "values")[0])
        task_info = self.db.get_task_info(task_id)

        if not task_info:
            messagebox.showerror("Ошибка", "Задача не найдена")
            return

        # Подтверждение удаления
        confirm = messagebox.askyesno(
            "Подтверждение удаления",
            f"Вы уверены, что хотите удалить задачу?\n\n"
            f"ID: {task_info['id']}\n"
            f"Предмет: {task_info['subject']}\n"
            f"Описание: {task_info['info']}\n"
            f"Группа: {task_info['group']}\n\n"
            f"Это действие нельзя отменить!"
        )

        if confirm:
            try:
                self.db.delete_task(task_id)
                messagebox.showinfo("Успех", "Задача успешно удалена!")
                self.show_tasks_list()
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка при удалении: {str(e)}")

    # Управление студентами
    def show_students_management(self):
        self.clear_main_frame()
        ttk.Label(self.main_frame, text="👥 Управление студентами",
                  font=("Arial", 16, "bold")).pack(pady=10)

        students = self.db.get_all_users()

        if not students:
            ttk.Label(self.main_frame, text="Нет студентов").pack(pady=20)
            return

        # Таблица студентов
        tree_frame = ttk.LabelFrame(self.main_frame, text="Все студенты", padding="10")
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=10)

        tree = ttk.Treeview(tree_frame, columns=("id", "name", "group", "rating", "completed", "waiting", "lossed"),
                            show="headings")

        columns = [
            ("id", "ID"),
            ("name", "ФИО"),
            ("group", "Группа"),
            ("rating", "Рейтинг"),
            ("completed", "Выполнено"),
            ("waiting", "Ожидает"),
            ("lossed", "Долги")
        ]

        for col, text in columns:
            tree.heading(col, text=text)
            tree.column(col, width=120)

        for student in students:
            completed_count = len(student["Success"].split()) if student["Success"] else 0
            waiting_count = len(student["Wait"].split()) if student["Wait"] else 0
            lossed_count = len(student["Lossed"].split()) if student["Lossed"] else 0

            tree.insert("", "end", values=(
                student['id'], student['name'], student['group'],
                f"{student['Rating']:.1f}", completed_count, waiting_count, lossed_count
            ))

        # Фрейм для управления
        control_frame = ttk.Frame(tree_frame)
        control_frame.pack(fill=tk.X, pady=10)

        ttk.Label(control_frame, text="ID студента:").pack(side=tk.LEFT, padx=5)
        student_id_entry = ttk.Entry(control_frame, width=10)
        student_id_entry.pack(side=tk.LEFT, padx=5)

        ttk.Label(control_frame, text="ID задачи:").pack(side=tk.LEFT, padx=5)
        task_id_entry = ttk.Entry(control_frame, width=10)
        task_id_entry.pack(side=tk.LEFT, padx=5)

        def mark_completed():
            try:
                student_id = int(student_id_entry.get())
                task_id = int(task_id_entry.get())

                if self.db.mark_task_completed_for_user(student_id, task_id):
                    messagebox.showinfo("Успех", "Задача отмечена выполненной")
                    self.show_students_management()
                else:
                    messagebox.showerror("Ошибка", "Не удалось отметить задачу")

            except ValueError:
                messagebox.showerror("Ошибка", "Введите корректные ID")

        ttk.Button(control_frame, text="Отметить выполненной",
                   command=mark_completed).pack(side=tk.LEFT, padx=10)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    # Показать статистику
    def show_statistics(self):
        self.clear_main_frame()
        ttk.Label(self.main_frame, text="📊 Статистика системы",
                  font=("Arial", 16, "bold")).pack(pady=10)

        students = self.db.get_all_users()
        tasks = self.db.get_all_tasks()

        # Основная статистика
        stats_frame = ttk.LabelFrame(self.main_frame, text="Общая статистика", padding="10")
        stats_frame.pack(fill=tk.X, pady=10, padx=10)

        total_students = len(students)
        total_tasks = len(tasks)

        total_completed = 0
        total_waiting = 0
        total_lossed = 0

        for student in students:
            total_completed += len(student["Success"].split()) if student["Success"] else 0
            total_waiting += len(student["Wait"].split()) if student["Wait"] else 0
            total_lossed += len(student["Lossed"].split()) if student["Lossed"] else 0

        completion_rate = (
                    total_completed / (total_tasks * total_students) * 100) if total_tasks * total_students > 0 else 0

        stats_text = f"""
• Всего студентов: {total_students}
• Всего задач: {total_tasks}
• Всего выполнено задач: {total_completed}
• Всего ожидает выполнения: {total_waiting}
• Всего долгов: {total_lossed}
• Средняя выполненность: {completion_rate:.1f}%"""

        ttk.Label(stats_frame, text=stats_text, justify=tk.LEFT,
                  font=("Arial", 11)).pack(anchor="w")

        # Статистика по группам
        groups_frame = ttk.LabelFrame(self.main_frame, text="Статистика по группам", padding="10")
        groups_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=10)

        groups = {}
        for student in students:
            group = student['group']
            if group not in groups:
                groups[group] = {'students': 0, 'completed': 0, 'waiting': 0, 'lossed': 0}

            groups[group]['students'] += 1
            groups[group]['completed'] += len(student["Success"].split()) if student["Success"] else 0
            groups[group]['waiting'] += len(student["Wait"].split()) if student["Wait"] else 0
            groups[group]['lossed'] += len(student["Lossed"].split()) if student["Lossed"] else 0

        # Таблица статистики по группам
        tree = ttk.Treeview(groups_frame, columns=("group", "students", "completed", "waiting", "lossed", "progress"),
                            show="headings")

        columns = [
            ("group", "Группа"),
            ("students", "Студентов"),
            ("completed", "Выполнено"),
            ("waiting", "Ожидает"),
            ("lossed", "Долги"),
            ("progress", "Прогресс %")
        ]

        for col, text in columns:
            tree.heading(col, text=text)

        for group, data in groups.items():
            group_tasks = len([t for t in tasks if t['group'] == group])
            total_possible = group_tasks * data['students']
            progress = (data['completed'] / total_possible * 100) if total_possible > 0 else 0

            tree.insert("", "end", values=(
                group, data['students'], data['completed'],
                data['waiting'], data['lossed'], f"{progress:.1f}%"
            ))

        scrollbar = ttk.Scrollbar(groups_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    # Обновить приоритеты задач
    def update_tps(self):
        self.db.update_all_tps()
        messagebox.showinfo("Успех", "Приоритеты задач обновлены!")
        self.show_tasks_management()

    def logout(self):
        self.root.destroy()
        from main import main
        main()