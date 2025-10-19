# -*- coding: utf-8 -*-
import psycopg2
import random
import time
import argparse
from datetime import datetime, timedelta
import sys

# Настройка корректного вывода Unicode
sys.stdout.reconfigure(encoding='utf-8')

# Параметры командной строки
parser = argparse.ArgumentParser(description="Auto insert random eventhistory and update events.date")
parser.add_argument("--interval", type=int, default=10, help="Interval between updates (in seconds)")
args = parser.parse_args()
INTERVAL = args.interval

# Конфигурация базы данных
DB_CONFIG = {
    "dbname": "techno_events",
    "user": "postgres",
    "password": "2005",  # 🔒 замени на свой пароль
    "host": "localhost",
    "port": "5432"
}


def get_connection():
    """Создаёт соединение с базой данных"""
    return psycopg2.connect(**DB_CONFIG)


def get_valid_ranges(cursor):
    """Получаем диапазоны id пользователей и событий"""
    cursor.execute("SELECT MIN(id), MAX(id) FROM users;")
    user_min, user_max = cursor.fetchone() or (1, 1)
    cursor.execute("SELECT MIN(id), MAX(id) FROM events;")
    event_min, event_max = cursor.fetchone() or (1, 1)
    return user_min, user_max, event_min, event_max


def insert_random_eventhistory(cursor, user_min, user_max, event_min, event_max):
    """Добавляем новую случайную запись в eventhistory"""
    user_id = random.randint(user_min, user_max)
    event_id = random.randint(event_min, event_max)
    has_attended = random.choice([0, 1])
    is_interested = random.choice([0, 1])
    rate = random.randint(1, 5)

    cursor.execute("""
        INSERT INTO eventhistory (userid, eventid, hasattended, isinterested, rate)
        VALUES (%s, %s, %s, %s, %s);
    """, (user_id, event_id, has_attended, is_interested, rate))

    print(f"[{datetime.now().strftime('%H:%M:%S')}] ➕ Added: user={user_id}, event={event_id}, attended={has_attended}")


def update_random_event_date(cursor):
    """Случайно обновляет дату события (чтобы Superset-график двигался)"""
    cursor.execute("SELECT id FROM events ORDER BY RANDOM() LIMIT 1;")
    row = cursor.fetchone()
    if not row:
        return
    event_id = row[0]
    new_date = (datetime.now() + timedelta(days=random.randint(-2, 2))).strftime('%Y-%m-%d %H:%M:%S')

    cursor.execute("""
        UPDATE events
        SET date = %s
        WHERE id = %s;
    """, (new_date, event_id))

    print(f"[{datetime.now().strftime('%H:%M:%S')}] 🕒 Updated event.id={event_id} → {new_date}")


def main():
    print(f"⚡ Auto refresh started — inserting & updating every {INTERVAL}s (Ctrl+C to stop)")
    while True:
        try:
            conn = get_connection()
            cursor = conn.cursor()

            # Получаем диапазоны id
            user_min, user_max, event_min, event_max = get_valid_ranges(cursor)

            # 1️⃣ Добавляем новую запись в eventhistory
            insert_random_eventhistory(cursor, user_min, user_max, event_min, event_max)

            # 2️⃣ Обновляем случайную дату события
            update_random_event_date(cursor)

            # Сохраняем изменения
            conn.commit()

            cursor.close()
            conn.close()

            time.sleep(INTERVAL)

        except KeyboardInterrupt:
            print("\n🛑 Auto refresh stopped by user.")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
