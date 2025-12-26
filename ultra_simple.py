import json
import sqlite3
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime, date
from urllib.parse import urlparse, parse_qs
import threading


class BarbershopHandler(BaseHTTPRequestHandler):
    """Обработчик HTTP запросов для парикмахерской"""

    def do_GET(self):
        """Обработка GET запросов"""
        parsed = urlparse(self.path)

        if parsed.path == '/' or parsed.path == '/admin':
            self.send_admin_page()
        elif parsed.path == '/api/appointments':
            self.send_appointments()
        else:
            self.send_error(404, "Not Found")

    def do_POST(self):
        """Обработка POST запросов"""
        if self.path == '/api/appointments':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            appointment = json.loads(post_data)
            self.create_appointment(appointment)
        else:
            self.send_error(404, "Not Found")

    def do_DELETE(self):
        """Обработка DELETE запросов"""
        if self.path.startswith('/api/appointments/'):
            try:
                app_id = int(self.path.split('/')[-1])
                self.delete_appointment(app_id)
            except:
                self.send_error(400, "Bad Request")
        else:
            self.send_error(404, "Not Found")

    def do_PATCH(self):
        """Обработка PATCH запросов"""
        if '/reschedule' in self.path:
            try:
                app_id = int(self.path.split('/')[3])
                content_length = int(self.headers['Content-Length'])
                data = self.rfile.read(content_length)
                reschedule_data = json.loads(data)
                self.reschedule_appointment(app_id, reschedule_data['new_date'])
            except:
                self.send_error(400, "Bad Request")
        else:
            self.send_error(404, "Not Found")

    def send_response_json(self, data, status=200):
        """Отправка JSON ответа"""
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False, default=str).encode())

    def send_admin_page(self):
        """Отправка HTML страницы админки"""
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()

        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Парикмахерская - Админ</title>
            <style>
                body { font-family: Arial; margin: 20px; }
                .appointment { border: 1px solid #ccc; padding: 10px; margin: 10px 0; }
                input, select { padding: 5px; margin: 5px; }
                button { padding: 5px 10px; margin: 2px; }
            </style>
        </head>
        <body>
            <h1>✂️ Парикмахерская - Админ панель</h1>

            <h3>Добавить заявку:</h3>
            <input id="name" placeholder="Имя"><br>
            <select id="service">
                <option>Стрижка</option>
                <option>Бритье</option>
                <option>Укладка</option>
            </select><br>
            <input type="date" id="date"><br>
            <input type="time" id="time"><br>
            <input id="phone" placeholder="Телефон"><br>
            <button onclick="addAppointment()">Добавить</button>

            <h3>Заявки:</h3>
            <div id="list"></div>

            <script>
                async function loadAppointments() {
                    const res = await fetch('/api/appointments');
                    const apps = await res.json();
                    const container = document.getElementById('list');
                    container.innerHTML = '';

                    apps.forEach(app => {
                        const div = document.createElement('div');
                        div.className = 'appointment';
                        div.innerHTML = `
                            <strong>${app.client_name}</strong> - ${app.service}<br>
                            Дата: ${app.appointment_date} ${app.appointment_time}<br>
                            <button onclick="deleteApp(${app.id})">Удалить</button>
                            <input type="date" id="newDate${app.id}">
                            <button onclick="reschedule(${app.id})">Перенести</button>
                        `;
                        container.appendChild(div);
                    });
                }

                async function addAppointment() {
                    const appointment = {
                        client_name: document.getElementById('name').value,
                        service: document.getElementById('service').value,
                        appointment_date: document.getElementById('date').value,
                        appointment_time: document.getElementById('time').value,
                        phone: document.getElementById('phone').value
                    };

                    await fetch('/api/appointments', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(appointment)
                    });

                    loadAppointments();
                }

                async function deleteApp(id) {
                    if (confirm('Удалить?')) {
                        await fetch('/api/appointments/' + id, {method: 'DELETE'});
                        loadAppointments();
                    }
                }

                async function reschedule(id) {
                    const newDate = document.getElementById('newDate' + id).value;
                    if (!newDate) return alert('Выберите дату');

                    await fetch('/api/appointments/' + id + '/reschedule', {
                        method: 'PATCH',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({new_date: newDate})
                    });

                    loadAppointments();
                }

                // Установить сегодняшнюю дату
                document.getElementById('date').valueAsDate = new Date();

                // Загрузить при старте
                loadAppointments();
            </script>
        </body>
        </html>
        """
        self.wfile.write(html.encode('utf-8'))

    def send_appointments(self):
        """Отправка списка заявок"""
        conn = sqlite3.connect('barbershop.db')
        c = conn.cursor()
        c.execute("SELECT * FROM appointments ORDER BY appointment_date, appointment_time")
        rows = c.fetchall()
        conn.close()

        appointments = []
        for row in rows:
            appointments.append({
                'id': row[0],
                'client_name': row[1],
                'service': row[2],
                'appointment_date': row[3],
                'appointment_time': row[4],
                'phone': row[5],
                'notes': row[6]
            })

        self.send_response_json(appointments)

    def create_appointment(self, appointment):
        """Создание новой заявки"""
        conn = sqlite3.connect('barbershop.db')
        c = conn.cursor()
        c.execute('''
            INSERT INTO appointments (client_name, service, appointment_date, appointment_time, phone, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            appointment['client_name'],
            appointment['service'],
            appointment['appointment_date'],
            appointment['appointment_time'],
            appointment.get('phone', ''),
            appointment.get('notes', '')
        ))
        conn.commit()
        conn.close()

        self.send_response_json({'message': 'Заявка создана', 'id': c.lastrowid})

    def delete_appointment(self, app_id):
        """Удаление заявки"""
        conn = sqlite3.connect('barbershop.db')
        c = conn.cursor()
        c.execute("DELETE FROM appointments WHERE id = ?", (app_id,))
        deleted = c.rowcount > 0
        conn.commit()
        conn.close()

        if deleted:
            self.send_response_json({'message': 'Заявка удалена'})
        else:
            self.send_response_json({'error': 'Заявка не найдена'}, 404)

    def reschedule_appointment(self, app_id, new_date):
        """Перенос заявки на другую дату"""
        conn = sqlite3.connect('barbershop.db')
        c = conn.cursor()
        c.execute("UPDATE appointments SET appointment_date = ? WHERE id = ?", (new_date, app_id))
        updated = c.rowcount > 0
        conn.commit()
        conn.close()

        if updated:
            self.send_response_json({'message': 'Заявка перенесена'})
        else:
            self.send_response_json({'error': 'Заявка не найдена'}, 404)


def init_database():
    """Инициализация базы данных"""
    conn = sqlite3.connect('barbershop.db')
    c = conn.cursor()
    c.execute('''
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

    # Добавим тестовые данные, если таблица пуста
    c.execute("SELECT COUNT(*) FROM appointments")
    if c.fetchone()[0] == 0:
        test_data = [
            ('Иван Петров', 'Мужская стрижка', '2024-01-15', '10:00', '+79991112233', ''),
            ('Мария Иванова', 'Женская стрижка', '2024-01-15', '14:00', '+79992223344', 'Срочно'),
            ('Алексей Сидоров', 'Бритье', '2024-01-16', '11:00', '+79993334455', '')
        ]
        c.executemany('''
            INSERT INTO appointments (client_name, service, appointment_date, appointment_time, phone, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', test_data)

    conn.commit()
    conn.close()


def run_tests():
    """Простые тесты"""
    print("Запуск тестов...")

    # Тест базы данных
    conn = sqlite3.connect('barbershop.db')
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM appointments")
    count = c.fetchone()[0]
    print(f"✓ В базе {count} заявок")
    conn.close()

    # Тест HTTP (в отдельном потоке)
    import urllib.request
    import urllib.error

    def test_http():
        try:
            response = urllib.request.urlopen('http://localhost:8000/api/appointments')
            data = json.loads(response.read())
            print(f"✓ API работает, получено {len(data)} заявок")
        except:
            print("✗ API не отвечает")

    thread = threading.Thread(target=test_http)
    thread.start()
    thread.join(timeout=2)

    print("✓ Тесты завершены")


def main():
    """Главная функция"""
    print("=" * 50)
    print("СЕРВЕР ПАРИКМАХЕРСКОЙ (упрощенная версия)")
    print("=" * 50)

    # Инициализируем базу данных
    init_database()

    # Запускаем тесты
    run_tests()

    # Запускаем сервер
    server = HTTPServer(('localhost', 8000), BarbershopHandler)
    print(f"\n✅ Сервер запущен на http://localhost:8000")
    print(f"✅ Админ-панель: http://localhost:8000/admin")
    print(f"\n📋 Функционал:")
    print("  • Просмотр заявок")
    print("  • Добавление заявок")
    print("  • Удаление заявок")
    print("  • Перенос заявок на другую дату")
    print("\n🛑 Для остановки нажмите Ctrl+C")
    print("=" * 50)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен")
    finally:
        server.server_close()


if __name__ == '__main__':
    main()