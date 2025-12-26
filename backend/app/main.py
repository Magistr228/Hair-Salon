from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, List
import sqlite3
import json
import os

app = FastAPI(title="Barbershop Service", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic модели
class AppointmentBase(BaseModel):
    client_name: str
    service: str
    appointment_date: date
    appointment_time: str
    phone: Optional[str] = None
    notes: Optional[str] = None


class AppointmentReschedule(BaseModel):
    new_date: date


class AppointmentResponse(AppointmentBase):
    id: int
    created_at: str


# База данных
DATABASE = "barbershop.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # Чтобы получить результаты как словарь
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            service TEXT NOT NULL,
            appointment_date DATE NOT NULL,
            appointment_time TEXT NOT NULL,
            phone TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


@app.on_event("startup")
def startup():
    init_db()


# API Endpoints
@app.get("/")
async def root():
    return {"message": "Barbershop API"}


@app.get("/api/appointments", response_model=List[AppointmentResponse])
async def read_appointments():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT id, client_name, service, appointment_date, appointment_time, 
               phone, notes, created_at
        FROM appointments 
        ORDER BY appointment_date, appointment_time
    ''')

    appointments = []
    for row in cursor.fetchall():
        appointments.append({
            "id": row["id"],
            "client_name": row["client_name"],
            "service": row["service"],
            "appointment_date": row["appointment_date"],
            "appointment_time": row["appointment_time"],
            "phone": row["phone"],
            "notes": row["notes"],
            "created_at": row["created_at"]
        })

    conn.close()
    return appointments


@app.get("/api/appointments/{appointment_id}", response_model=AppointmentResponse)
async def read_appointment(appointment_id: int):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM appointments WHERE id = ?', (appointment_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Appointment not found")

    return dict(row)


@app.post("/api/appointments", response_model=AppointmentResponse)
async def create_appointment(appointment: AppointmentBase):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO appointments (client_name, service, appointment_date, appointment_time, phone, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        appointment.client_name,
        appointment.service,
        appointment.appointment_date.isoformat(),
        appointment.appointment_time,
        appointment.phone,
        appointment.notes
    ))

    conn.commit()
    appointment_id = cursor.lastrowid

    # Получаем созданную запись
    cursor.execute('SELECT * FROM appointments WHERE id = ?', (appointment_id,))
    row = cursor.fetchone()
    conn.close()

    return dict(row)


@app.delete("/api/appointments/{appointment_id}")
async def delete_appointment(appointment_id: int):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('DELETE FROM appointments WHERE id = ?', (appointment_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()

    if not deleted:
        raise HTTPException(status_code=404, detail="Appointment not found")

    return {"message": "Appointment deleted successfully"}


@app.patch("/api/appointments/{appointment_id}/reschedule", response_model=AppointmentResponse)
async def reschedule_appointment(appointment_id: int, reschedule: AppointmentReschedule):
    conn = get_db()
    cursor = conn.cursor()

    # Проверяем существование записи
    cursor.execute('SELECT id FROM appointments WHERE id = ?', (appointment_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Appointment not found")

    # Обновляем дату
    cursor.execute('''
        UPDATE appointments 
        SET appointment_date = ?
        WHERE id = ?
    ''', (reschedule.new_date.isoformat(), appointment_id))

    conn.commit()

    # Получаем обновленную запись
    cursor.execute('SELECT * FROM appointments WHERE id = ?', (appointment_id,))
    row = cursor.fetchone()
    conn.close()

    return dict(row)


# Простой фронтенд
@app.get("/admin", response_class=HTMLResponse)
async def admin_frontend():
    html_content = """
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Парикмахерская - Админ панель</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f5f5f5;
            }
            h1 { color: #333; text-align: center; }
            .appointment {
                background: white;
                padding: 15px;
                margin: 10px 0;
                border-radius: 8px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
            }
            .actions button {
                margin: 5px;
                padding: 5px 10px;
                border: none;
                border-radius: 4px;
                cursor: pointer;
            }
            .delete-btn { background: #ff4444; color: white; }
            .add-form {
                background: white;
                padding: 20px;
                margin-top: 20px;
                border-radius: 8px;
            }
            input, select, textarea {
                width: 100%;
                padding: 8px;
                margin: 5px 0;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            .btn {
                background: #4CAF50;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 4px;
                cursor: pointer;
                width: 100%;
                margin-top: 10px;
            }
        </style>
    </head>
    <body>
        <h1>✂️ Парикмахерская - Админ панель</h1>

        <div id="appointments"></div>

        <div class="add-form">
            <h2>➕ Новая заявка</h2>
            <input type="text" id="client_name" placeholder="Имя клиента" required>
            <select id="service" required>
                <option value="">Выберите услугу</option>
                <option value="Мужская стрижка">Мужская стрижка</option>
                <option value="Женская стрижка">Женская стрижка</option>
                <option value="Детская стрижка">Детская стрижка</option>
            </select>
            <input type="date" id="appointment_date" required>
            <input type="time" id="appointment_time" required>
            <input type="tel" id="phone" placeholder="Телефон">
            <textarea id="notes" placeholder="Примечания" rows="3"></textarea>
            <button class="btn" onclick="addAppointment()">Добавить заявку</button>
        </div>

        <script>
            const API_URL = 'http://localhost:8000/api';

            // Загрузка заявок
            async function loadAppointments() {
                const response = await fetch(`${API_URL}/appointments`);
                const appointments = await response.json();

                const container = document.getElementById('appointments');
                container.innerHTML = '<h2>📋 Заявки</h2>';

                appointments.forEach(app => {
                    const div = document.createElement('div');
                    div.className = 'appointment';
                    div.innerHTML = `
                        <strong>${app.client_name}</strong><br>
                        Услуга: ${app.service}<br>
                        Дата: ${app.appointment_date}<br>
                        Время: ${app.appointment_time}<br>
                        ${app.phone ? 'Телефон: ' + app.phone + '<br>' : ''}
                        <div class="actions">
                            <button onclick="reschedule(${app.id})">Перенести</button>
                            <button class="delete-btn" onclick="deleteAppointment(${app.id})">Удалить</button>
                        </div>
                        <div id="reschedule-${app.id}" style="display:none; margin-top:10px;">
                            <input type="date" id="new-date-${app.id}">
                            <button onclick="saveReschedule(${app.id})">Сохранить</button>
                        </div>
                    `;
                    container.appendChild(div);
                });
            }

            // Добавление заявки
            async function addAppointment() {
                const appointment = {
                    client_name: document.getElementById('client_name').value,
                    service: document.getElementById('service').value,
                    appointment_date: document.getElementById('appointment_date').value,
                    appointment_time: document.getElementById('appointment_time').value,
                    phone: document.getElementById('phone').value,
                    notes: document.getElementById('notes').value
                };

                const response = await fetch(`${API_URL}/appointments`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(appointment)
                });

                if (response.ok) {
                    alert('Заявка добавлена!');
                    loadAppointments();
                    // Очистка формы
                    document.getElementById('client_name').value = '';
                    document.getElementById('service').value = '';
                    document.getElementById('appointment_date').value = '';
                    document.getElementById('appointment_time').value = '';
                    document.getElementById('phone').value = '';
                    document.getElementById('notes').value = '';
                } else {
                    alert('Ошибка при добавлении');
                }
            }

            // Удаление заявки
            async function deleteAppointment(id) {
                if (confirm('Удалить заявку?')) {
                    await fetch(`${API_URL}/appointments/${id}`, { method: 'DELETE' });
                    loadAppointments();
                }
            }

            // Показ формы переноса
            function reschedule(id) {
                const form = document.getElementById(`reschedule-${id}`);
                form.style.display = form.style.display === 'none' ? 'block' : 'none';
            }

            // Сохранение переноса
            async function saveReschedule(id) {
                const newDate = document.getElementById(`new-date-${id}`).value;
                if (!newDate) {
                    alert('Выберите новую дату');
                    return;
                }

                const response = await fetch(`${API_URL}/appointments/${id}/reschedule`, {
                    method: 'PATCH',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ new_date: newDate })
                });

                if (response.ok) {
                    alert('Заявка перенесена!');
                    loadAppointments();
                } else {
                    alert('Ошибка при переносе');
                }
            }

            // Установка сегодняшней даты по умолчанию
            window.onload = function() {
                const today = new Date().toISOString().split('T')[0];
                document.getElementById('appointment_date').value = today;
                loadAppointments();
            };
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)