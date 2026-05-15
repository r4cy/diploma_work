@echo off
echo === Запуск бота локально ===

if not exist venv (
    echo Создаю виртуальное окружение...
    python -m venv venv
)

call venv\Scripts\activate.bat
echo Устанавливаю зависимости (bot-only, Python 3.13 compatible)...
pip install -r requirements-bot.txt -q

echo Запускаю бота...
set BACKEND_URL=http://localhost:8000
python -m app.bot.main
