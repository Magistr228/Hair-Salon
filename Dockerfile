FROM python:3.11-slim

WORKDIR /app

# Установка системных пакетов
RUN apt-get update && apt-get install -y \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Копируем requirements
COPY requirements.txt .

# Устанавливаем Python пакеты
RUN pip install --no-cache-dir -r requirements.txt

# Копируем весь код
COPY . .

# Создаем папку для данных
RUN mkdir -p /app/data

# Открываем порт
EXPOSE 8000

# Запускаем приложение
CMD ["python", "app.py"]