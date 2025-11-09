from database import DatabaseManager
import datetime as dt

class TaskManager:
    def __init__(self, db_manager):
        self.db = db_manager

    def get_student_tasks(self, student_id):
        return self.db.get_user_tasks(student_id)

    # Получить просроченные задачи (TP = 3)
    def get_overdue_tasks(self, student_id):
        _, waiting_tasks = self.db.get_user_tasks(student_id)
        return [task for task in waiting_tasks if task.get('tp', 1) == 3]

    # Получить срочные задачи (TP = 2)
    def get_urgent_tasks(self, student_id):
        _, waiting_tasks = self.db.get_user_tasks(student_id)
        return [task for task in waiting_tasks if task.get('tp', 1) == 2]

    # Получить обычные задачи (TP = 1)
    def get_normal_tasks(self, student_id):
        _, waiting_tasks = self.db.get_user_tasks(student_id)
        return [task for task in waiting_tasks if task.get('tp', 1) == 1]

    # Получить ближайшие дедлайны
    def get_upcoming_deadlines(self, student_id, days=7):
        _, waiting_tasks = self.db.get_user_tasks(student_id)
        upcoming = []
        for task in waiting_tasks:
            try:
                deadline = dt.strptime(task["deadline"], "%d.%m.%Y")
                days_until = (deadline - dt.now()).days
                if 0 <= days_until <= days:
                    upcoming.append({"task": task, "days_until": days_until})
            except ValueError:
                continue
        return sorted(upcoming, key=lambda x: x["days_until"])

    def mark_task_completed(self, student_id, task_id):
        return self.db.mark_task_completed(student_id, task_id)


class GroupStatistics:
    def __init__(self, db_manager):
        self.db = db_manager

    # Получить статистику по группе
    def get_group_stats(self, group_name):
        try:
            group_students = [u for u in self.db.get_group_users(group_name) if u['name'] != 'Преподаватель']
            group_tasks = self.db.get_group_tasks(group_name)

            if not group_students or not group_tasks:
                return {
                    "total_students": 0,
                    "total_tasks": 0,
                    "average_completed": 0,
                    "average_completion_rate": 0,
                    "completion_rates": []
                }

            total_completed = 0
            completion_rates = []

            for student in group_students:
                completed_count = len(student["Success"].split()) if student["Success"] and student["Success"].strip() else 0
                total_completed += completed_count
                completion_rate = (completed_count / len(group_tasks)) * 100 if group_tasks else 0
                completion_rates.append(completion_rate)

            avg_completed = total_completed / len(group_students) if group_students else 0
            avg_completion_rate = sum(completion_rates) / len(completion_rates) if completion_rates else 0

            return {
                "total_students": len(group_students),
                "total_tasks": len(group_tasks),
                "average_completed": round(avg_completed, 2),
                "average_completion_rate": round(avg_completion_rate, 2),
                "completion_rates": [round(rate, 2) for rate in completion_rates]
            }
        except Exception as e:
            print(f"Ошибка в get_group_stats: {e}")
            return {}

    # Получить рейтинг студентов в группе
    def get_group_ranking(self, group_name):
        try:
            group_students = [u for u in self.db.get_group_users(group_name) if u['name'] != 'Преподаватель']
            # Сортируем по рейтингу (сумме баллов) по убыванию
            return sorted(group_students, key=lambda x: float(x["Rating"] or 0.0), reverse=True)
        except Exception as e:
            print(f"Ошибка в get_group_ranking: {e}")
            return []


class AuthManager:
    def __init__(self, db_manager):
        self.db = db_manager

    # Авторизация пользователя
    def login_user(self, name, group):
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT ID FROM Users WHERE Name = ? AND "Group" = ?', (name, group))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None

    # Проверить, является ли пользователь администратором
    def is_admin(self, user_id):
        user = self.db.get_user(user_id)
        return user and user['name'] == 'Преподаватель'