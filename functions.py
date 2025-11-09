import sqlite3
import datetime
from datetime import date

typedict = {
    1: 'ДЗ',
    2: 'Лабараторная/Семинар',
    3: 'КР',
    4: 'Модуль',
    5: 'Сессия',
    6: 'Курсовая'
}

# Добавление задачи
def insert_task(conn, cursor, ugroup, potok, subj, hp, deadline, info):
    # Автоматически определяем тип задания по HP
    task_type = hp if 1 <= hp <= 6 else 6  # HP напрямую соответствует типу
    task_type_name = typedict.get(task_type, 'ДЗ')

    # Формируем информацию о задаче с типом
    full_info = f"{task_type_name}. {info}"

    cursor.execute("""INSERT INTO Tasks
    ("Group", Potok, Subj, HP, Deadline, INFO)
    VALUES (?, ?, ?, ?, ?, ?)
    RETURNING ID;""", (ugroup, potok, subj, hp, deadline, full_info))

    task = cursor.fetchone()[0]

    # Обновляем TP если столбец существует
    cursor.execute("PRAGMA table_info(Tasks)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'TP' in columns:
        tp = task_tp_with_conn(conn, cursor, task)
        cursor.execute("UPDATE Tasks SET TP = ? WHERE ID = ?", (tp, task))

    # Добавляем задачу всем пользователям группы
    cursor.execute("SELECT ID FROM Users WHERE \"Group\" = ?", (ugroup,))
    users = cursor.fetchall()

    for user in users:
        user_id = user[0]
        cursor.execute("SELECT Wait FROM Users WHERE ID = ?", (user_id,))
        waits_result = cursor.fetchone()
        waits = waits_result[0] if waits_result else None

        if waits:
            cursor.execute("UPDATE Users SET Wait = ? WHERE ID = ?",
                           (f"{waits} {task}", user_id))
        else:
            cursor.execute("UPDATE Users SET Wait = ? WHERE ID = ?",
                           (str(task), user_id))

    # Обновляем рейтинги всех пользователей группы
    for user in users:
        user_id = user[0]
        new_rating = user_rating(conn, cursor, user_id)
        cursor.execute("UPDATE Users SET Rating = ? WHERE ID = ?", (new_rating, user_id))

    conn.commit()
    return task


# Получить задачи пользователя
def get_tasks(conn, cursor, user_id):
    cursor.execute("SELECT Wait FROM Users WHERE ID = ?", (user_id,))
    result = cursor.fetchone()
    if not result or not result[0]:
        return []

    waits = result[0]
    res = []
    for task_id in map(int, waits.split()):
        cursor.execute("SELECT * FROM Tasks WHERE ID = ?", (task_id,))
        task_data = cursor.fetchone()
        if task_data:
            temp = list(task_data)
            # Преобразуем дату из строки в объект date
            try:
                day, month, year = map(int, temp[5].split('.'))
                temp[5] = date(year, month, day)
            except (ValueError, IndexError):
                temp[5] = date.today()  # fallback
            res.append(tuple(temp))
    return res

# Получить место пользователя в рейтинге группы
def get_group_rating(conn, cursor, user_id):
    cursor.execute("SELECT Rating, \"Group\" FROM Users WHERE ID = ?", (user_id,))
    result = cursor.fetchone()
    if not result:
        return 0

    user_rating, user_group = result
    cursor.execute("SELECT Rating FROM Users WHERE \"Group\" = ?", (user_group,))
    all_ratings = sorted(set(r[0] for r in cursor.fetchall() if r[0] is not None), reverse=True)
    return all_ratings.index(user_rating) + 1 if user_rating in all_ratings else len(all_ratings) + 1



# Редактирование задачи
def edit_task(conn, cursor, task_id, ugroup, potok, subj, hp, deadline, info):
    cursor.execute(
        """UPDATE Tasks 
        SET "Group" = ?, Potok = ?, Subj = ?, HP = ?, Deadline = ?, INFO = ?
        WHERE ID = ?""",
        (ugroup, potok, subj, hp, deadline, info, task_id)
    )

    # Обновляем TP если столбец существует
    cursor.execute("PRAGMA table_info(Tasks)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'TP' in columns:
        tp = task_tp_with_conn(conn, cursor, task_id)
        cursor.execute("UPDATE Tasks SET TP = ? WHERE ID = ?", (tp, task_id))

    # Обновляем рейтинги всех пользователей, у которых есть эта задача
    cursor.execute("SELECT ID FROM Users WHERE Wait LIKE ? OR Success LIKE ?",
                   (f'%{task_id}%', f'%{task_id}%'))
    users = cursor.fetchall()

    for user in users:
        user_id = user[0]
        new_rating = user_rating(conn, cursor, user_id)
        cursor.execute("UPDATE Users SET Rating = ? WHERE ID = ?", (new_rating, user_id))

    conn.commit()


# Удаление задачи
def del_task(conn, cursor, task_id):
    cursor.execute("SELECT ID FROM Users")
    users = cursor.fetchall()

    for user in users:
        user_id = user[0]
        cursor.execute("SELECT Success, Wait, Lossed FROM Users WHERE ID = ?", (user_id,))
        result = cursor.fetchone()
        success, waits, lossed = result if result else (None, None, None)

        if success and str(task_id) in success.split():
            new_success = ' '.join([t for t in success.split() if t != str(task_id)])
            cursor.execute("UPDATE Users SET Success = ? WHERE ID = ?", (new_success, user_id))

        if waits and str(task_id) in waits.split():
            new_waits = ' '.join([t for t in waits.split() if t != str(task_id)])
            cursor.execute("UPDATE Users SET Wait = ? WHERE ID = ?", (new_waits, user_id))

        if lossed and str(task_id) in lossed.split():
            new_lossed = ' '.join([t for t in lossed.split() if t != str(task_id)])
            cursor.execute("UPDATE Users SET Lossed = ? WHERE ID = ?", (new_lossed, user_id))

    cursor.execute("DELETE FROM Tasks WHERE ID = ?", (task_id,))
    conn.commit()


# Рассчет рейтинга
def user_rating(conn, cursor, user_id):
    cursor.execute("SELECT Success FROM Users WHERE ID = ?", (user_id,))
    result = cursor.fetchone()

    if not result or not result[0]:
        return 0.0

    success_tasks = result[0].strip().split()
    total_points = 0.0

    for task_id_str in success_tasks:
        if not task_id_str.strip():
            continue
        try:
            task_id = int(task_id_str)
            cursor.execute("SELECT HP FROM Tasks WHERE ID = ?", (task_id,))
            hp_result = cursor.fetchone()
            if hp_result and hp_result[0]:
                total_points += float(hp_result[0])
        except (ValueError, TypeError):
            continue

    return round(total_points, 2)

# Задание выполнено
def done_task(conn, cursor, user_id, task_id):
    cursor.execute("SELECT Wait FROM Users WHERE ID = ?", (user_id,))
    waits_result = cursor.fetchone()

    if not waits_result or not waits_result[0]:
        return False

    waits = waits_result[0]
    wait_list = waits.split()

    if str(task_id) not in wait_list:
        return False

    # Убираем задачу из ожидающих
    wait_list.remove(str(task_id))
    new_waits = ' '.join(wait_list)

    # Добавляем задачу в выполненные
    cursor.execute("SELECT Success FROM Users WHERE ID = ?", (user_id,))
    success_result = cursor.fetchone()
    success = success_result[0] if success_result and success_result[0] else ""

    if success:
        new_success = f"{success} {task_id}"
    else:
        new_success = str(task_id)

    # Обновляем данные пользователя
    cursor.execute("UPDATE Users SET Wait = ?, Success = ? WHERE ID = ?",
                   (new_waits, new_success, user_id))

    # Убираем из долгов если есть
    cursor.execute("SELECT Lossed FROM Users WHERE ID = ?", (user_id,))
    lossed_result = cursor.fetchone()
    if lossed_result and lossed_result[0] and str(task_id) in lossed_result[0].split():
        lossed_list = lossed_result[0].split()
        lossed_list.remove(str(task_id))
        cursor.execute("UPDATE Users SET Lossed = ? WHERE ID = ?",
                       (' '.join(lossed_list), user_id))

    # Обновляем рейтинг
    new_rating = user_rating(conn, cursor, user_id)
    cursor.execute("UPDATE Users SET Rating = ? WHERE ID = ?", (new_rating, user_id))

    conn.commit()
    return True


# TP задачи (версия с подключением к БД)
def task_tp_with_conn(conn, cursor, task_id):
    cursor.execute("SELECT Deadline FROM Tasks WHERE ID = ?", (task_id,))
    result = cursor.fetchone()
    if not result:
        return 1

    date_str = result[0]
    return task_tp_from_string(date_str)


# TP задачи из строки даты
def task_tp_from_string(date_str):
    try:
        day, month, year = map(int, date_str.split('.'))
        date_obj = date(year, month, day)
        days_until = (date_obj - date.today()).days

        if days_until < 0:
            return 3  # Просрочено
        elif days_until <= 2:
            return 2  # Срочно
        else:
            return 1  # Обычный
    except (ValueError, IndexError):
        return 1


# Добавление в долги
def loss_it(conn, cursor, task_id):
    cursor.execute("SELECT \"Group\" FROM Tasks WHERE ID = ?", (task_id,))
    result = cursor.fetchone()
    if not result:
        return

    group = result[0]
    cursor.execute("SELECT ID FROM Users WHERE \"Group\" = ?", (group,))
    users = cursor.fetchall()

    for user in users:
        user_id = user[0]
        cursor.execute("SELECT Lossed FROM Users WHERE ID = ?", (user_id,))
        lossed_result = cursor.fetchone()
        lossed = lossed_result[0] if lossed_result else None

        if lossed and str(task_id) not in lossed.split():
            cursor.execute("UPDATE Users SET Lossed = ? WHERE ID = ?",
                           (f"{lossed} {task_id}", user_id))
        elif not lossed:
            cursor.execute("UPDATE Users SET Lossed = ? WHERE ID = ?",
                           (str(task_id), user_id))
    conn.commit()


# Обновить все TP
def update_tps(conn, cursor):
    # Проверяем есть ли столбец TP
    cursor.execute("PRAGMA table_info(Tasks)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'TP' not in columns:
        return

    cursor.execute("SELECT ID FROM Tasks")
    tasks = cursor.fetchall()

    for task in tasks:
        task_id = task[0]
        tp = task_tp_with_conn(conn, cursor, task_id)
        cursor.execute("UPDATE Tasks SET TP = ? WHERE ID = ?", (tp, task_id))

        if tp == 3:  # Просрочено
            loss_it(conn, cursor, task_id)

    conn.commit()

# Получить группы для пересдачи по задачам
def check_losses(conn, cursor, user_id):
    cursor.execute("SELECT \"Group\", Lossed FROM Users WHERE ID = ?", (user_id,))
    result = cursor.fetchone()
    if not result:
        return {}

    group, lossed = result
    if not lossed:
        return {}

    tasks = list(map(int, lossed.split()))
    res = {}
    for task in tasks:
        cursor.execute("SELECT ID, Lossed FROM Users WHERE \"Group\" = ?", (group,))
        users = cursor.fetchall()
        arr = []
        for user_id, other_lossed in users:
            if other_lossed:
                other_lossed_list = list(map(int, other_lossed.split()))
                if task in other_lossed_list:
                    arr.append(user_id)
        res[task] = tuple(arr)
    return res

# Обновить список просроченных задач для всех пользователей
def update_lossed_tasks(conn, cursor):
    cursor.execute("SELECT ID, Wait FROM Users")
    users = cursor.fetchall()

    for user_id, waits in users:
        if not waits:
            continue

        wait_list = list(map(int, waits.split()))
        lossed_tasks = []

        for task_id in wait_list:
            cursor.execute("SELECT Deadline FROM Tasks WHERE ID = ?", (task_id,))
            result = cursor.fetchone()
            if result:
                deadline = result[0]
                if task_tp_from_string(deadline) == 3:  # Просрочено
                    lossed_tasks.append(str(task_id))

        if lossed_tasks:
            cursor.execute("UPDATE Users SET Lossed = ? WHERE ID = ?",
                           (" ".join(lossed_tasks), user_id))
        else:
            cursor.execute("UPDATE Users SET Lossed = NULL WHERE ID = ?", (user_id,))

    conn.commit()