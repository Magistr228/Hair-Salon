"""
Инициализация базы данных
"""
import sqlite3
import os


def init_database():
    """Создает базу данных и тестовые данные"""
    db_path = "data/barbershop.db"

    # Создаем папку если её нет
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Создаем таблицу
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            service TEXT NOT NULL,
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            phone TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Проверяем есть ли данные
    cursor.execute("SELECT COUNT(*) FROM appointments")
    count = cursor.fetchone()[0]

    if count == 0:
        # Добавляем тестовые данные
        test_data = [
            ('Иван Иванов', 'Мужская стрижка', '2024-01-20', '10:00', '+79991112233', ''),
            ('Мария Петрова', 'Женская стрижка', '2024-01-20', '14:00', '+79992223344', 'Предварительная консультация'),
            ('Алексей Сидоров', 'Стрижка+Бритье', '2024-01-21', '11:00', '+79993334455', 'Срочно'),
            ('Ольга Николаева', 'Окрашивание', '2024-01-22', '16:00', '+79994445566', 'Консультация по цвету'),
            ('Дмитрий Васильев', 'Детская стрижка', '2024-01-22', '09:00', '+79995556677', 'Ребенок 5 лет')
        ]

        cursor.executemany('''
            INSERT INTO appointments (client_name, service, appointment_date, appointment_time, phone, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', test_data)

        print(f"✅ Добавлено {len(test_data)} тестовых заявок")

    conn.commit()
    conn.close()
    print(f"✅ База данных создана: {db_path}")

    return db_path


if __name__ == "__main__":
    init_database()