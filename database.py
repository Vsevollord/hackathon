import sqlite3
from functions import *


class DatabaseManager:
    def __init__(self, db_path):
        self.db_path = db_path
    def get_connection(self):
        return sqlite3.connect(self.db_path)

    # Редактировать задачу
    def edit_task(self, task_id, ugroup, potok, subj, hp, deadline, info):
        conn = self.get_connection()
        cursor = conn.cursor()
        edit_task(conn, cursor, task_id, ugroup, potok, subj, hp, deadline, info)
        conn.close()

    # Принудительно обновить рейтинги всех пользователей
    def update_all_ratings(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT ID FROM Users")
        users = cursor.fetchall()

        updated_count = 0
        for user in users:
            user_id = user[0]
            new_rating = user_rating(conn, cursor, user_id)
            cursor.execute("UPDATE Users SET Rating = ? WHERE ID = ?", (new_rating, user_id))
            updated_count += 1

        conn.commit()
        conn.close()
        print(f"Обновлено рейтингов: {updated_count}")
        return updated_count

    # Удалить задачу
    def delete_task(self, task_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        del_task(conn, cursor, task_id)
        conn.close()

    # Получить задачи пользователя
    def get_user_tasks(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()

        # Получаем ожидающие задачи
        waiting_tasks_raw = get_tasks(conn, cursor, user_id)
        waiting_tasks = []
        for task in waiting_tasks_raw:
            task_date = task[5]
            if isinstance(task_date, date):
                date_str = task_date.strftime("%d.%m.%Y")
            else:
                date_str = str(task_date)

            # Вычисляем приоритет на лету
            tp = task_tp_from_string(date_str)

            waiting_tasks.append({
                'id': task[0], 'group': task[1], 'potok': task[2],
                'subject': task[3], 'hardPoints': task[4],
                'deadline': date_str, 'info': task[6],
                'tp': tp
            })

        # Получаем выполненные задачи
        cursor.execute("SELECT Success FROM Users WHERE ID = ?", (user_id,))
        result = cursor.fetchone()
        completed_tasks = []

        if result and result[0]:
            completed_ids = [int(x) for x in result[0].split()]
            for task_id in completed_ids:
                cursor.execute("SELECT * FROM Tasks WHERE ID = ?", (task_id,))
                task = cursor.fetchone()
                if task:
                    completed_tasks.append({
                        'id': task[0], 'group': task[1], 'potok': task[2],
                        'subject': task[3], 'hardPoints': task[4],
                        'deadline': task[5], 'info': task[6],
                        'tp': 0  # Для выполненных задач приоритет не важен
                    })

        conn.close()
        return completed_tasks, waiting_tasks

    # Получить данные пользователя
    def get_user(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM Users WHERE ID = ?", (user_id,))
        result = cursor.fetchone()

        if not result:
            conn.close()
            return None

        user = {
            'id': result[0], 'name': result[1], 'group': result[2],
            'potok': result[3], 'Success': result[4] or "",
            'Wait': result[5] or "", 'Lossed': result[6] or "",
            'Rating': result[7] or 0.0
        }

        conn.close()
        return user

    # Получить всех пользователей группы
    def get_group_users(self, group_name):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM Users WHERE "Group" = ?', (group_name,))
        users = []
        for result in cursor.fetchall():
            users.append({
                'id': result[0], 'name': result[1], 'group': result[2],
                'potok': result[3], 'Success': result[4] or "",
                'Wait': result[5] or "", 'Lossed': result[6] or "",
                'Rating': result[7] or 0.0
            })

        conn.close()
        return users

    # Получить все задачи группы
    def get_group_tasks(self, group_name):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM Tasks WHERE "Group" = ?', (group_name,))
        tasks = []
        for result in cursor.fetchall():
            # Вычисляем приоритет для каждой задачи
            tp = task_tp_from_string(result[5])
            tasks.append({
                'id': result[0], 'group': result[1], 'potok': result[2],
                'subject': result[3], 'hardPoints': result[4],
                'deadline': result[5], 'info': result[6],
                'tp': tp
            })

        conn.close()
        return tasks

    # Отметить задачу как выполненную
    def mark_task_completed(self, user_id, task_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        success = done_task(conn, cursor, user_id, task_id)
        conn.close()
        return success

    # Регистрация нового пользователя
    def register_user(self, name, group, potok):
        conn = self.get_connection()
        cursor = conn.cursor()

        # Проверяем существование пользователя
        cursor.execute('SELECT ID FROM Users WHERE Name = ? AND "Group" = ?', (name, group))
        if cursor.fetchone():
            conn.close()
            return None

        # Получаем задачи группы
        cursor.execute('SELECT ID FROM Tasks WHERE "Group" = ?', (group,))
        group_tasks = [str(task[0]) for task in cursor.fetchall()]
        wait_tasks = " ".join(group_tasks) if group_tasks else ""

        # Создаем пользователя
        cursor.execute(
            'INSERT INTO Users (Name, "Group", Potok, Success, Wait, Lossed) VALUES (?, ?, ?, ?, ?, ?)',
            (name, group, potok, "", wait_tasks, "")
        )
        user_id = cursor.lastrowid

        # Рассчитываем начальный рейтинг
        rating = user_rating(conn, cursor, user_id)
        cursor.execute('UPDATE Users SET Rating = ? WHERE ID = ?', (rating, user_id))

        conn.commit()
        conn.close()
        return user_id

    # Получить место пользователя в рейтинге группы
    def get_user_rank(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        rank = get_group_rating(conn, cursor, user_id)
        conn.close()
        return rank

    # Получить студентов с такими же долгами
    def get_lossed_students(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        result = check_losses(conn, cursor, user_id)
        conn.close()
        return result

    # Получить информацию о задаче
    def get_task_info(self, task_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Tasks WHERE ID = ?", (task_id,))
        result = cursor.fetchone()
        conn.close()

        if result:
            return {
                'id': result[0], 'group': result[1], 'potok': result[2],
                'subject': result[3], 'hardPoints': result[4],
                'deadline': result[5], 'info': result[6],
                'tp': result[7] if len(result) > 7 else 1
            }
        return None

    # Получить имя пользователя по ID
    def get_user_name(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT Name FROM Users WHERE ID = ?", (user_id,))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else "Неизвестный"

    # Создать группу для пересдачи
    def create_retake_group(self, task_id, creator_id, name, description, meeting_time):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO RetakeGroups (TaskID, CreatorID, Name, Description, MeetingTime, Members) VALUES (?, ?, ?, ?, ?, ?)",
            (task_id, creator_id, name, description, meeting_time, str(creator_id))
        )
        group_id = cursor.lastrowid

        conn.commit()
        conn.close()
        return group_id

    # Присоединиться к группе пересдачи
    def join_retake_group(self, group_id, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT Members FROM RetakeGroups WHERE ID = ?", (group_id,))
        result = cursor.fetchone()
        if result:
            members = result[0].split()
            if str(user_id) not in members:
                members.append(str(user_id))
                cursor.execute("UPDATE RetakeGroups SET Members = ? WHERE ID = ?",
                               (" ".join(members), group_id))
                conn.commit()
                conn.close()
                return True

        conn.close()
        return False

    # Получить группы пересдачи
    def get_retake_groups(self, task_id=None):
        conn = self.get_connection()
        cursor = conn.cursor()

        if task_id:
            cursor.execute("SELECT * FROM RetakeGroups WHERE TaskID = ?", (task_id,))
        else:
            cursor.execute("SELECT * FROM RetakeGroups")

        groups = []
        for result in cursor.fetchall():
            groups.append({
                'id': result[0], 'task_id': result[1], 'creator_id': result[2],
                'name': result[3], 'description': result[4] or "",
                'meeting_time': result[5] or "", 'members': result[6].split() if result[6] else []
            })

        conn.close()
        return groups

    # Методы для администратора
    def get_all_tasks(self):
        """Получить все задачи (для администратора)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Tasks")
        tasks = []
        for result in cursor.fetchall():
            tasks.append({
                'id': result[0], 'group': result[1], 'potok': result[2],
                'subject': result[3], 'hardPoints': result[4],
                'deadline': result[5], 'info': result[6],
                'tp': result[7] if len(result) > 7 else 1
            })
        conn.close()
        return tasks

    # Получить всех пользователей (админ)
    def get_all_users(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Users WHERE Name != 'Преподаватель'")
        users = []
        for result in cursor.fetchall():
            users.append({
                'id': result[0], 'name': result[1], 'group': result[2],
                'potok': result[3], 'Success': result[4] or "",
                'Wait': result[5] or "", 'Lossed': result[6] or "",
                'Rating': result[7] or 0.0
            })
        conn.close()
        return users

    # Добавить задачу (админ)
    def add_task(self, ugroup, potok, subj, hp, deadline, info):
        conn = self.get_connection()
        cursor = conn.cursor()
        task_id = insert_task(conn, cursor, ugroup, potok, subj, hp, deadline, info)
        conn.close()
        return task_id

    # Отметить задачу выполненной для пользователя (админ)
    def mark_task_completed_for_user(self, user_id, task_id):
        return self.mark_task_completed(user_id, task_id)

    # Обновить все TP (админ)
    def update_all_tps(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        update_tps(conn, cursor)
        update_lossed_tasks(conn, cursor)
        conn.close()

    # Получить название типа задачи
    def get_task_type_name(self, task_type):
        return typedict.get(task_type, "Неизвестный тип")

    # Получить пользователя по имени и группе
    def get_user_by_name_and_group(self, name, group):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT ID FROM Users WHERE Name = ? AND "Group" = ?', (name, group))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None

    # Получить задачи по группе
    def get_tasks_by_group(self, group_name):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM Tasks WHERE "Group" = ?', (group_name,))
        tasks = []
        for result in cursor.fetchall():
            tasks.append({
                'id': result[0], 'group': result[1], 'potok': result[2],
                'subject': result[3], 'hardPoints': result[4],
                'deadline': result[5], 'info': result[6],
                'tp': result[7] if len(result) > 7 else 1
            })
        conn.close()
        return tasks

    # Получить количество выполненных задач пользователя
    def get_completed_tasks_count(self, user_id):
        user = self.get_user(user_id)
        if not user or not user['Success']:
            return 0
        return len(user['Success'].split())

    # Получить количество ожидающих задач пользователя
    def get_waiting_tasks_count(self, user_id):
        user = self.get_user(user_id)
        if not user or not user['Wait']:
            return 0
        return len(user['Wait'].split())

    # Получить количество долгов пользователя
    def get_lossed_tasks_count(self, user_id):
        user = self.get_user(user_id)
        if not user or not user['Lossed']:
            return 0
        return len(user['Lossed'].split())

    # Обновить существующие задачи, добавив типы заданий
    def update_existing_tasks_with_types(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT ID, HP, INFO FROM Tasks")
        tasks = cursor.fetchall()

        updated_count = 0
        for task_id, hp, current_info in tasks:
            if not current_info:
                continue

            # Проверяем, есть ли уже тип в информации (ищем любое значение из typedict)
            has_type = False
            for type_name in typedict.values():
                if current_info.startswith(type_name + ".") or current_info.startswith(type_name + ". "):
                    has_type = True
                    break

            if not has_type:
                # Добавляем тип задания
                task_type_name = typedict.get(hp, 'ДЗ')
                # Убираем лишние пробелы в начале если есть
                clean_info = current_info.lstrip()
                new_info = f"{task_type_name}. {clean_info}"

                cursor.execute("UPDATE Tasks SET INFO = ? WHERE ID = ?",
                               (new_info, task_id))
                updated_count += 1
                print(f"Обновлена задача {task_id}: {current_info} -> {new_info}")

        conn.commit()
        conn.close()
        print(f"Обновлено задач с типами: {updated_count}")
        return updated_count

    # Получить прогресс пользователя
    def get_user_progress(self, user_id):
        completed = self.get_completed_tasks_count(user_id)
        waiting = self.get_waiting_tasks_count(user_id)
        total = completed + waiting

        if total == 0:
            return 0
        return (completed / total) * 100

    # Получить средний прогресс по группе
    def get_group_progress(self, group_name):
        users = self.get_group_users(group_name)
        if not users:
            return 0

        total_progress = 0
        for user in users:
            total_progress += self.get_user_progress(user['id'])

        return total_progress / len(users)