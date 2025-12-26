"""
Парикмахерская - Упрощенная версия для Docker
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, List
import sqlite3
import os
import json

app = FastAPI(title="Парикмахерская", version="1.0")

# Модели данных
class Appointment(BaseModel):
    client_name: str
    service: str
    appointment_date: date
    appointment_time: str
    phone: Optional[str] = None
    notes: Optional[str] = None

class RescheduleRequest(BaseModel):
    new_date: date

# База данных
DB_PATH = "/app/data/barbershop.db"

def init_db():
    """Инициализация базы данных"""
    conn = sqlite3.connect(DB_PATH)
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

    # Добавляем тестовые данные
    c.execute("SELECT COUNT(*) FROM appointments")
    if c.fetchone()[0] == 0:
        test_data = [
            ('Иван Иванов', 'Мужская стрижка', '2024-01-20', '10:00', '+79991112233', ''),
            ('Мария Петрова', 'Женская стрижка', '2024-01-20', '14:00', '+79992223344', ''),
            ('Алексей Сидоров', 'Стрижка+Бритье', '2024-01-21', '11:00', '+79993334455', 'Срочно')
        ]

        c.executemany('''
            INSERT INTO appointments (client_name, service, appointment_date, appointment_time, phone, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', test_data)

    conn.commit()
    conn.close()

# Инициализация при старте
@app.on_event("startup")
def startup():
    init_db()
    print("✅ База данных инициализирована")

# API endpoints
@app.get("/")
def home():
    return {"message": "Парикмахерская API", "admin": "/admin", "docs": "/docs"}

@app.get("/health")
def health():
    """Health check endpoint"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("SELECT 1")
        conn.close()
        return {"status": "healthy", "service": "barbershop"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}

@app.get("/api/appointments")
def get_appointments():
    """Получить все заявки"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM appointments ORDER BY appointment_date, appointment_time")

    appointments = []
    for row in c.fetchall():
        appointments.append({
            "id": row[0],
            "client_name": row[1],
            "service": row[2],
            "appointment_date": row[3],
            "appointment_time": row[4],
            "phone": row[5],
            "notes": row[6],
            "created_at": row[7]
        })

    conn.close()
    return appointments

@app.post("/api/appointments")
def create_appointment(appointment: Appointment):
    """Создать новую заявку"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''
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
    app_id = c.lastrowid
    conn.close()

    return {"id": app_id, "message": "Заявка создана"}

@app.delete("/api/appointments/{app_id}")
def delete_appointment(app_id: int):
    """Удалить заявку"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM appointments WHERE id = ?", (app_id,))
    deleted = c.rowcount > 0
    conn.commit()
    conn.close()

    if not deleted:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    return {"message": "Заявка удалена"}

@app.patch("/api/appointments/{app_id}/reschedule")
def reschedule_appointment(app_id: int, req: RescheduleRequest):
    """Перенести заявку на другую дату"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE appointments SET appointment_date = ? WHERE id = ?",
              (req.new_date.isoformat(), app_id))
    updated = c.rowcount > 0
    conn.commit()
    conn.close()

    if not updated:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    return {"message": "Заявка перенесена"}

# Простой фронтенд
@app.get("/admin")
def admin_panel():
    html = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Парикмахерская - Админ</title>
        <meta charset="UTF-8">
        <style>
            body { font-family: Arial; max-width: 800px; margin: 20px auto; padding: 20px; }
            .appointment { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }
            .actions button { margin: 5px; padding: 5px 10px; }
            .add-form { background: #f5f5f5; padding: 20px; border-radius: 5px; margin-top: 20px; }
            input, select, textarea { width: 100%%; padding: 8px; margin: 5px 0; }
            button { padding: 10px; background: #4CAF50; color: white; border: none; border-radius: 5px; cursor: pointer; }
        </style>
    </head>
    <body>
        <h1>✂️ Парикмахерская - Админ панель</h1>
        
        <div class="add-form">
            <h3>➕ Новая заявка</h3>
            <input id="name" placeholder="Имя клиента"><br>
            <select id="service">
                <option>Мужская стрижка</option>
                <option>Женская стрижка</option>
                <option>Детская стрижка</option>
            </select><br>
            <input type="date" id="date"><br>
            <input type="time" id="time"><br>
            <input id="phone" placeholder="Телефон"><br>
            <textarea id="notes" placeholder="Примечания" rows="3"></textarea><br>
            <button onclick="addAppointment()">Добавить</button>
        </div>
        
        <div id="appointments">
            <h3>📋 Заявки:</h3>
        </div>
        
        <script>
            const API_URL = window.location.origin + '/api';
            
            async function loadAppointments() {
                try {
                    const res = await fetch(API_URL + '/appointments');
                    const apps = await res.json();
                    const container = document.getElementById('appointments');
                    container.innerHTML = '<h3>📋 Заявки:</h3>';
                    
                    if (apps.length === 0) {
                        container.innerHTML += '<p>Нет заявок</p>';
                        return;
                    }
                    
                    apps.forEach(app => {
                        const div = document.createElement('div');
                        div.className = 'appointment';
                        div.innerHTML = `
                            <strong>${app.client_name}</strong> - ${app.service}<br>
                            Дата: ${app.appointment_date} ${app.appointment_time}<br>
                            ${app.phone ? 'Телефон: ' + app.phone + '<br>' : ''}
                            <div class="actions">
                                <button onclick="deleteApp(${app.id})">Удалить</button>
                                <input type="date" id="newDate${app.id}">
                                <button onclick="reschedule(${app.id})">Перенести</button>
                            </div>
                        `;
                        container.appendChild(div);
                    });
                } catch (error) {
                    console.error('Error loading appointments:', error);
                }
            }
            
            async function addAppointment() {
                const appointment = {
                    client_name: document.getElementById('name').value,
                    service: document.getElementById('service').value,
                    appointment_date: document.getElementById('date').value,
                    appointment_time: document.getElementById('time').value,
                    phone: document.getElementById('phone').value,
                    notes: document.getElementById('notes').value
                };
                
                try {
                    await fetch(API_URL + '/appointments', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(appointment)
                    });
                    
                    // Очищаем форму
                    document.getElementById('name').value = '';
                    document.getElementById('service').value = '';
                    document.getElementById('phone').value = '';
                    document.getElementById('notes').value = '';
                    
                    // Обновляем список
                    loadAppointments();
                } catch (error) {
                    console.error('Error adding appointment:', error);
                    alert('Ошибка при добавлении заявки');
                }
            }
            
            async function deleteApp(id) {
                if (!confirm('Удалить заявку?')) return;
                
                try {
                    await fetch(API_URL + '/appointments/' + id, {method: 'DELETE'});
                    loadAppointments();
                } catch (error) {
                    console.error('Error deleting appointment:', error);
                    alert('Ошибка при удалении заявки');
                }
            }
            
            async function reschedule(id) {
                const newDate = document.getElementById('newDate' + id).value;
                if (!newDate) {
                    alert('Выберите новую дату');
                    return;
                }
                
                try {
                    await fetch(API_URL + '/appointments/' + id + '/reschedule', {
                        method: 'PATCH',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({new_date: newDate})
                    });
                    
                    loadAppointments();
                } catch (error) {
                    console.error('Error rescheduling:', error);
                    alert('Ошибка при переносе заявки');
                }
            }
            
            // Установить сегодняшнюю дату
            document.getElementById('date').valueAsDate = new Date();
            
            // Загрузить заявки при старте
            loadAppointments();
        </script>
    </body>
    </html>
    '''
    return HTMLResponse(content=html)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)