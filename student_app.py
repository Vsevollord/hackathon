import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from managers import TaskManager, GroupStatistics

class StudentApp:
    def __init__(self, root, db_manager, student_id):
        self.root = root
        self.db = db_manager
        self.student_id = student_id
        self.student = self.db.get_user(student_id)
        self.task_manager = TaskManager(db_manager)
        self.group_stats = GroupStatistics(db_manager)

        self.setup_ui()
        self.show_dashboard()

    def setup_ui(self):
        self.root.title(f"Учебный портал - {self.student['name']}")
        self.root.geometry("1100x750")

        # Верхняя панель
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)

        rating = self.student['Rating']
        user_rank = self.db.get_user_rank(self.student_id)

        # Проверяем есть ли долги
        has_lossed = bool(self.student['Lossed'] and self.student['Lossed'].strip())
        lossed_indicator = " 🔴 Есть долги" if has_lossed else " 🟢 Все сдано"

        user_info = f"👤 {self.student['name']} | 🏫 {self.student['group']} | ⭐ {rating:.1f} баллов | 🏆 Место: {user_rank}{lossed_indicator}"
        ttk.Label(top_frame, text=user_info, font=("Arial", 10, "bold")).pack(side=tk.LEFT)

        # Навигация
        nav_frame = ttk.Frame(top_frame)
        nav_frame.pack(side=tk.RIGHT)

        for text, command in [
            ("📊 Дашборд", self.show_dashboard),
            ("📚 Предметы", self.show_subjects),
            ("🏆 Рейтинг", self.show_ranking),
            ("📈 Статистика", self.show_statistics),
            ("🔄 Долги", self.show_losses),
        ]:
            ttk.Button(nav_frame, text=text, command=command).pack(side=tk.LEFT, padx=2)

        ttk.Button(nav_frame, text="🚪 Выйти", command=self.logout).pack(side=tk.LEFT, padx=10)

        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)

    def clear_main_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    # Показать вкладку с долгами и группами пересдачи
    def show_losses(self):
        self.clear_main_frame()
        ttk.Label(self.main_frame, text="🔄 Долги и Пересдачи", font=("Arial", 16, "bold")).pack(pady=10)

        # Получаем информацию о долгах
        lossed_data = self.db.get_lossed_students(self.student_id)

        if not lossed_data:
            ttk.Label(self.main_frame, text="🎉 У вас нет долгов!",
                      foreground="green", font=("Arial", 12)).pack(pady=20)
            return

        notebook = ttk.Notebook(self.main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=10)

        # Вкладка с долгами
        losses_frame = ttk.Frame(notebook, padding="10")
        notebook.add(losses_frame, text="📝 Мои долги")

        for task_id, student_ids in lossed_data.items():
            task_info = self.db.get_task_info(task_id)
            if task_info:
                task_frame = ttk.LabelFrame(losses_frame, text=f"📚 {task_info['subject']}: {task_info['info']}",
                                            padding="10")
                task_frame.pack(fill=tk.X, pady=5)

                ttk.Label(task_frame, text=f"⭐ {task_info['hardPoints']} баллов | 📅 Дедлайн: {task_info['deadline']}",
                          font=("Arial", 10)).pack(anchor="w")

                # Студенты с таким же долгом
                ttk.Label(task_frame, text="👥 Студенты с таким же долгом:",
                          font=("Arial", 10, "bold")).pack(anchor="w", pady=(10, 5))

                for stud_id in student_ids:
                    if stud_id != self.student_id:  # Не показываем себя
                        stud_name = self.db.get_user_name(stud_id)
                        ttk.Label(task_frame, text=f"• {stud_name}").pack(anchor="w")

                # Кнопки для создания/присоединения к группам
                btn_frame = ttk.Frame(task_frame)
                btn_frame.pack(fill=tk.X, pady=10)

                ttk.Button(btn_frame, text="Создать группу пересдачи",
                           command=lambda t=task_id: self.create_retake_group(t)).pack(side=tk.LEFT, padx=5)

                ttk.Button(btn_frame, text="Посмотреть группы",
                           command=lambda t=task_id: self.show_retake_groups(t)).pack(side=tk.LEFT, padx=5)

        # Вкладка с группами пересдачи
        groups_frame = ttk.Frame(notebook, padding="10")
        notebook.add(groups_frame, text="👥 Группы пересдачи")

        self._populate_retake_groups(groups_frame)

    # Заполнить список групп пересдачи
    def _populate_retake_groups(self, parent):
        retake_groups = self.db.get_retake_groups()

        if not retake_groups:
            ttk.Label(parent, text="Пока нет созданных групп пересдачи",
                      font=("Arial", 11)).pack(pady=20)
            return

        for group in retake_groups:
            task_info = self.db.get_task_info(group['task_id'])
            if not task_info:
                continue

            group_frame = ttk.LabelFrame(parent, text=f"👥 {group['name']}", padding="10")
            group_frame.pack(fill=tk.X, pady=5)

            # Информация о группе
            ttk.Label(group_frame, text=f"📚 Задача: {task_info['subject']} - {task_info['info']}",
                      font=("Arial", 10, "bold")).pack(anchor="w")

            if group['description']:
                ttk.Label(group_frame, text=f"📋 Описание: {group['description']}").pack(anchor="w")

            if group['meeting_time']:
                ttk.Label(group_frame, text=f"🕐 Время встречи: {group['meeting_time']}").pack(anchor="w")

            # Участники
            members_text = ", ".join([self.db.get_user_name(int(uid)) for uid in group['members']])
            ttk.Label(group_frame, text=f"👥 Участники: {members_text}").pack(anchor="w")

            # Кнопка присоединения
            if str(self.student_id) not in group['members']:
                ttk.Button(group_frame, text="Присоединиться",
                           command=lambda g=group: self.join_retake_group(g['id'])).pack(anchor="e", pady=5)

    # Создать группу для пересдачи
    def create_retake_group(self, task_id):
        dialog = tk.Toplevel(self.root)
        dialog.title("Создание группы пересдачи")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="Создание группы пересдачи", font=("Arial", 12, "bold")).pack(pady=10)

        ttk.Label(dialog, text="Название группы:").pack(anchor="w", pady=5)
        name_entry = ttk.Entry(dialog, width=40)
        name_entry.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(dialog, text="Описание:").pack(anchor="w", pady=5)
        desc_entry = ttk.Entry(dialog, width=40)
        desc_entry.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(dialog, text="Время встречи:").pack(anchor="w", pady=5)
        time_entry = ttk.Entry(dialog, width=40)
        time_entry.pack(fill=tk.X, padx=10, pady=5)

        def create_group():
            name = name_entry.get().strip()
            description = desc_entry.get().strip()
            meeting_time = time_entry.get().strip()

            if not name:
                messagebox.showerror("Ошибка", "Введите название группы")
                return

            group_id = self.db.create_retake_group(task_id, self.student_id, name, description, meeting_time)
            if group_id:
                messagebox.showinfo("Успех", "Группа создана!")
                dialog.destroy()
                self.show_losses()
            else:
                messagebox.showerror("Ошибка", "Не удалось создать группу")

        ttk.Button(dialog, text="Создать", command=create_group).pack(pady=10)

    # Присоединиться к группе пересдачи
    def join_retake_group(self, group_id):
        if self.db.join_retake_group(group_id, self.student_id):
            messagebox.showinfo("Успех", "Вы присоединились к группе!")
            self.show_losses()
        else:
            messagebox.showerror("Ошибка", "Не удалось присоединиться к группе")

    # Показать группы пересдачи для конкретной задачи
    def show_retake_groups(self, task_id):
        dialog = tk.Toplevel(self.root)
        dialog.title("Группы пересдачи")
        dialog.geometry("500x400")
        dialog.transient(self.root)

        groups = self.db.get_retake_groups(task_id)
        task_info = self.db.get_task_info(task_id)

        if task_info:
            ttk.Label(dialog, text=f"Группы пересдачи: {task_info['subject']} - {task_info['info']}",
                      font=("Arial", 12, "bold")).pack(pady=10)

        if not groups:
            ttk.Label(dialog, text="Пока нет групп для этой задачи").pack(pady=20)
        else:
            for group in groups:
                frame = ttk.Frame(dialog, relief="solid", borderwidth=1)
                frame.pack(fill=tk.X, padx=10, pady=5)

                ttk.Label(frame, text=group['name'], font=("Arial", 10, "bold")).pack(anchor="w")
                if group['description']:
                    ttk.Label(frame, text=group['description']).pack(anchor="w")
                if group['meeting_time']:
                    ttk.Label(frame, text=f"Встреча: {group['meeting_time']}").pack(anchor="w")

                members_count = len(group['members'])
                ttk.Label(frame, text=f"Участников: {members_count}").pack(anchor="w")

                if str(self.student_id) not in group['members']:
                    ttk.Button(frame, text="Присоединиться",
                               command=lambda g=group: self._join_from_dialog(g['id'], dialog)).pack(anchor="e")

    # Присоединиться к группе из диалога
    def _join_from_dialog(self, group_id, dialog):
        if self.db.join_retake_group(group_id, self.student_id):
            messagebox.showinfo("Успех", "Вы присоединились к группе!")
            dialog.destroy()
            self.show_losses()
        else:
            messagebox.showerror("Ошибка", "Не удалось присоединиться")

    def show_dashboard(self):
        self.clear_main_frame()
        ttk.Label(self.main_frame, text="📊 Учебный Дашборд", font=("Arial", 16, "bold")).pack(pady=10)

        completed_tasks, waiting_tasks = self.task_manager.get_student_tasks(self.student_id)
        overdue_tasks = self.task_manager.get_overdue_tasks(self.student_id)
        urgent_tasks = self.task_manager.get_urgent_tasks(self.student_id)
        normal_tasks = self.task_manager.get_normal_tasks(self.student_id)

        # Статистика
        stats_frame = ttk.Frame(self.main_frame)
        stats_frame.pack(fill=tk.X, pady=10)

        for i, (title, value, color) in enumerate([
            ("✅ Выполнено", f"{len(completed_tasks)} задач", "green"),
            ("🚨 Просрочено", f"{len(overdue_tasks)} задач", "red"),
            ("⚠ Срочно", f"{len(urgent_tasks)} задач", "orange"),
            ("📝 Обычные", f"{len(normal_tasks)} задач", "blue"),
        ]):
            frame = ttk.LabelFrame(stats_frame, text=title, padding="10")
            frame.grid(row=0, column=i, padx=5, sticky="ew")
            ttk.Label(frame, text=value, foreground=color, font=("Arial", 12, "bold")).pack()

        # Вкладки
        notebook = ttk.Notebook(self.main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=10)

        self._create_priority_tab(notebook, overdue_tasks, urgent_tasks, normal_tasks, waiting_tasks)
        self._create_completed_tab(notebook, completed_tasks)

    # Создать вкладку с приоритетами
    def _create_priority_tab(self, notebook, overdue_tasks, urgent_tasks, normal_tasks, waiting_tasks):
        frame = ttk.Frame(notebook, padding="10")
        notebook.add(frame, text="🎯 По приоритетам")

        priority_sections = [
            ("🚨 ПРОСРОЧЕННЫЕ ЗАДАЧИ:", overdue_tasks, "red"),
            ("⚠ СРОЧНЫЕ ЗАДАЧИ (1-2 дня):", urgent_tasks, "orange"),
            ("📝 ОБЫЧНЫЕ ЗАДАЧИ:", normal_tasks, "blue"),
        ]

        for title, tasks, color in priority_sections:
            if tasks:
                ttk.Label(frame, text=title, font=("Arial", 12, "bold"), foreground=color).pack(anchor="w",
                                                                                                pady=(10, 5))
                for task in tasks:
                    self.create_task_card(frame, task, color)

        if not waiting_tasks:
            ttk.Label(frame, text="🎉 Все задачи выполнены!", foreground="green", font=("Arial", 12)).pack(pady=20)

    # Создать вкладку с выполненными задачами
    def _create_completed_tab(self, notebook, completed_tasks):
        frame = ttk.Frame(notebook, padding="10")
        notebook.add(frame, text="✅ Выполнено")

        for task in completed_tasks:
            self.create_task_card(frame, task, "green")

        if not completed_tasks:
            ttk.Label(frame, text="Пока нет выполненных задач").pack(pady=20)

    def show_subjects(self):
        self.clear_main_frame()
        ttk.Label(self.main_frame, text="📚 Предметы и Задания", font=("Arial", 16, "bold")).pack(pady=10)

        completed_tasks, waiting_tasks = self.task_manager.get_student_tasks(self.student_id)
        completed_ids = {t["id"] for t in completed_tasks}

        # Группируем задачи по предметам
        subjects = {}
        for task in completed_tasks + waiting_tasks:
            subjects.setdefault(task["subject"], []).append(task)

        for subject, tasks in subjects.items():
            subject_frame = ttk.LabelFrame(self.main_frame, text=subject.upper(), padding="10")
            subject_frame.pack(fill=tk.X, pady=5, padx=10)

            for task in tasks:
                self._create_subject_task_row(subject_frame, task, task["id"] in completed_ids)

    # Создать строку с задачей для вкладки предметов
    def _create_subject_task_row(self, parent, task, is_completed):
        color = "green" if is_completed else "black"
        status = "✅ Выполнено" if is_completed else "⏳ Ожидает"

        # Определяем приоритет для невыполненных задач
        priority_text = ""
        if not is_completed:
            tp = task.get('tp', 1)
            if tp == 3:
                priority_text = " 🚨 ПРОСРОЧЕНО"
                color = "red"
            elif tp == 2:
                priority_text = " ⚠ СРОЧНО"
                color = "orange"

        # Используем полную информацию из задачи (уже содержит тип)
        task_text = f"{task['info']} | ⭐{task['hardPoints']} | 📅{task['deadline']} | {status}{priority_text}"
        task_frame = ttk.Frame(parent)
        task_frame.pack(fill=tk.X, pady=2)

        ttk.Label(task_frame, text=task_text, foreground=color).pack(side=tk.LEFT)

        if not is_completed:
            ttk.Button(task_frame, text="Выполнить",
                       command=lambda t=task: self.complete_task(t)).pack(side=tk.RIGHT)

    def show_ranking(self):
        self.clear_main_frame()
        ttk.Label(self.main_frame, text="🏆 Рейтинг Группы",
                  font=("Arial", 16, "bold")).pack(pady=10)

        try:
            ranking = self.group_stats.get_group_ranking(self.student["group"])

            if not ranking:
                ttk.Label(self.main_frame, text="Нет данных для отображения рейтинга").pack(pady=20)
                return

            # Создаем фрейм для графика и таблицы
            content_frame = ttk.Frame(self.main_frame)
            content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

            # Левая часть - график
            graph_frame = ttk.Frame(content_frame)
            graph_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

            # График рейтинга
            fig, ax = plt.subplots(figsize=(8, 6))

            # Берем только топ-8 для лучшего отображения
            top_ranking = ranking[:8]
            names = []
            ratings = []
            colors = []

            for i, student in enumerate(top_ranking):
                # Сокращаем имя
                name_parts = student['name'].split()
                short_name = f"{name_parts[0]} {name_parts[1][0]}." if len(name_parts) > 1 else student['name'][:10]
                names.append(short_name)

                rating = float(student["Rating"] or 0.0)
                ratings.append(rating)

                # Цвет: текущий пользователь - золотой, остальные - синий
                if student["id"] == self.student_id:
                    colors.append("gold")
                else:
                    colors.append("skyblue")

            # Создаем график
            x_pos = range(len(names))
            bars = ax.bar(x_pos, ratings, color=colors, alpha=0.7)

            # Настраиваем график
            ax.set_xlabel('Студенты')
            ax.set_ylabel('Баллы')
            ax.set_title(f'Топ-8 рейтинга группы {self.student["group"]}')
            ax.set_xticks(x_pos)
            ax.set_xticklabels(names, rotation=45, ha='right')

            # Добавляем значения на столбцы
            for bar, rating in zip(bars, ratings):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2., height + 0.1,
                        f'{rating:.1f}', ha='center', va='bottom', fontsize=9)

            plt.tight_layout()

            # Вставляем график
            canvas = FigureCanvasTkAgg(fig, graph_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

            # Правая часть - таблица
            table_frame = ttk.Frame(content_frame)
            table_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)

            # Таблица рейтинга
            tree = ttk.Treeview(table_frame, columns=("place", "name", "rating", "completed"), show="headings",
                                height=15)

            columns = [
                ("place", "Место"),
                ("name", "Студент"),
                ("rating", "Баллы"),
                ("completed", "Выполнено")
            ]

            for col, text in columns:
                tree.heading(col, text=text)
                if col == "name":
                    tree.column(col, width=150)
                else:
                    tree.column(col, width=80)

            group_tasks = self.db.get_group_tasks(self.student["group"])
            total_tasks = len(group_tasks) if group_tasks else 0

            for i, student in enumerate(ranking, 1):
                completed_count = len(student["Success"].split()) if student["Success"] and student[
                    "Success"].strip() else 0
                rating = float(student["Rating"] or 0.0)
                tags = ("current",) if student["id"] == self.student_id else ()

                tree.insert("", "end", values=(
                    i,
                    student["name"],
                    f"{rating:.1f}",
                    f"{completed_count}/{total_tasks}"
                ), tags=tags)

            tree.tag_configure("current", background="lightblue")

            scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)

            tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        except Exception as e:
            print(f"Ошибка при отображении рейтинга: {e}")
            ttk.Label(self.main_frame, text=f"Ошибка при загрузке рейтинга: {e}").pack(pady=20)

    def _create_ranking_table(self, ranking):
        """Создать таблицу рейтинга"""
        table_frame = ttk.LabelFrame(self.main_frame, text="Полный рейтинг группы", padding="10")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        tree = ttk.Treeview(table_frame, columns=("place", "name", "rating", "completed", "progress"), show="headings")

        columns = [
            ("place", "Место"),
            ("name", "Студент"),
            ("rating", "Баллы"),
            ("completed", "Выполнено"),
            ("progress", "Прогресс %")
        ]

        for col, text in columns:
            tree.heading(col, text=text)
            if col == "name":
                tree.column(col, width=200)
            else:
                tree.column(col, width=100)

        group_tasks = self.db.get_group_tasks(self.student["group"])
        total_tasks = len(group_tasks)

        for i, student in enumerate(ranking, 1):
            completed_count = len(student["Success"].split()) if student["Success"] else 0
            rating = student["Rating"] or 0.0
            progress = (completed_count / total_tasks * 100) if total_tasks > 0 else 0
            tags = ("current",) if student["id"] == self.student_id else ()

            tree.insert("", "end", values=(
                i, student["name"], f"{rating:.1f}",
                f"{completed_count}/{total_tasks}", f"{progress:.1f}%"
            ), tags=tags)

        tree.tag_configure("current", background="lightblue")

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def show_statistics(self):
        self.clear_main_frame()
        ttk.Label(self.main_frame, text="📈 Статистика Группы",
                  font=("Arial", 16, "bold")).pack(pady=10)

        try:
            stats = self.group_stats.get_group_stats(self.student["group"])

            if not stats or stats["total_students"] == 0:
                ttk.Label(self.main_frame, text="Нет данных для отображения статистики").pack(pady=20)
                return

            # Вычисляем статистику текущего пользователя
            completed_tasks, waiting_tasks = self.task_manager.get_student_tasks(self.student_id)
            student_completed = len(completed_tasks)
            student_total = student_completed + len(waiting_tasks)
            student_rate = (student_completed / stats["total_tasks"]) * 100 if stats["total_tasks"] > 0 else 0
            user_rank = self.db.get_user_rank(self.student_id)

            # Отображаем текстовую статистику
            stats_text = f"""📊 Статистика группы {self.student['group']}:

    • Всего студентов: {stats['total_students']}
    • Всего задач: {stats['total_tasks']}
    • Среднее количество выполненных задач: {stats['average_completed']:.1f}
    • Средний прогресс по группе: {stats['average_completion_rate']:.1f}%

    🎯 Ваши показатели:
    • Выполнено задач: {student_completed}/{stats['total_tasks']}
    • Ваш прогресс: {student_rate:.1f}%
    • Ваше место в рейтинге: {user_rank}
    • Ваш рейтинг: {self.student['Rating']:.1f} баллов

    💡 Вы {'опережаете' if student_rate > stats['average_completion_rate'] else 'отстаете от'} среднего по группе"""

            text_frame = ttk.LabelFrame(self.main_frame, text="Общая статистика", padding="10")
            text_frame.pack(fill=tk.X, padx=20, pady=10)

            ttk.Label(text_frame, text=stats_text, justify="left",
                      font=("Arial", 11)).pack(anchor="w")

            # График прогресса
            if stats.get("completion_rates"):
                self._create_progress_chart(stats, student_rate)

        except Exception as e:
            print(f"Ошибка при отображении статистики: {e}")
            ttk.Label(self.main_frame, text=f"Ошибка при загрузке статистики: {e}").pack(pady=20)

    # Создать график прогресса
    def _create_progress_chart(self, stats, student_rate):
        try:
            fig, ax = plt.subplots(figsize=(10, 5))
            rates = stats["completion_rates"]

            if not rates:
                return

            # Сортируем прогресс для лучшего отображения
            sorted_rates = sorted(rates)
            students = range(1, len(sorted_rates) + 1)

            # Создаем цвета: текущий пользователь выделен
            colors = []
            user_position = None

            for i, rate in enumerate(sorted_rates):
                # Находим позицию текущего пользователя в отсортированном списке
                if abs(rate - student_rate) < 1.0:  # Нашли текущего пользователя
                    colors.append("gold")
                    user_position = i
                else:
                    colors.append("lightblue")

            bars = ax.bar(students, sorted_rates, color=colors, alpha=0.7)
            ax.axhline(y=stats['average_completion_rate'], color='red', linestyle='--', linewidth=2,
                       label=f'Средний по группе: {stats["average_completion_rate"]:.1f}%')

            # Подписываем позицию пользователя если нашли
            if user_position is not None:
                ax.text(user_position + 1, sorted_rates[user_position] + 3, 'ВЫ',
                        ha='center', va='bottom', fontweight='bold', fontsize=12, color='darkorange')

            ax.set_xlabel('Студенты (отсортированы по прогрессу)')
            ax.set_ylabel('Процент выполнения (%)')
            ax.set_title('Прогресс студентов группы')
            ax.set_ylim(0, 105)
            ax.legend()
            ax.grid(True, alpha=0.3)

            plt.tight_layout()

            # Вставляем график
            graph_frame = ttk.LabelFrame(self.main_frame, text="График прогресса", padding="10")
            graph_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

            canvas = FigureCanvasTkAgg(fig, graph_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        except Exception as e:
            print(f"Ошибка при создании графика прогресса: {e}")

    # Создать карточку задачи
    def create_task_card(self, parent, task, color):
        frame = ttk.Frame(parent, relief="solid", borderwidth=1)
        frame.pack(fill=tk.X, pady=2, padx=5)

        # Используем полную информацию из задачи (уже содержит тип)
        ttk.Label(frame, text=f"📚 {task['subject']}: {task['info']}",
                  font=("Arial", 11, "bold")).pack(anchor="w")
        ttk.Label(frame, text=f"⭐ {task['hardPoints']} баллов | 📅 {task['deadline']}").pack(anchor="w")

        status_texts = {
            "red": "🚨 ПРОСРОЧЕНО",
            "orange": "⚠ СРОЧНО (1-2 дня)",
            "blue": "📝 ОБЫЧНАЯ",
            "green": "✅ ВЫПОЛНЕНО"
        }

        ttk.Label(frame, text=status_texts[color], foreground=color,
                  font=("Arial", 10, "bold")).pack(anchor="w")

        if color != "green":
            ttk.Button(frame, text="Отметить выполненной",
                       command=lambda: self.complete_task(task)).pack(anchor="e", pady=5)

    # Отметить задачу как выполненную
    def complete_task(self, task):
        if self.task_manager.mark_task_completed(self.student_id, task["id"]):
            self.student = self.db.get_user(self.student_id)
            messagebox.showinfo("Успех", f"Задача '{task['info']}' выполнена!\n+{task['hardPoints']} баллов")
            self.show_dashboard()
        else:
            messagebox.showerror("Ошибка", "Не удалось отметить задачу как выполненную")

    def logout(self):
        self.root.destroy()
        from main import main
        main()