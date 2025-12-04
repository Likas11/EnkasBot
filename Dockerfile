# Используем официальный базовый образ Python
FROM python:3.10-slim

# Устанавливаем рабочую директорию
WORKDIR /app

# Копируем файл зависимостей и устанавливаем их
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем главный файл бота
COPY quiz_bot.py .

# Команда для запуска бота
CMD ["python", "quiz_bot.py"]
