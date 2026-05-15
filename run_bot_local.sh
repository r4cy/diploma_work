#!/usr/bin/env bash
set -e
echo "=== Запуск бота локально ==="

if [ ! -d "venv" ]; then
  echo "Создаю виртуальное окружение..."
  python -m venv venv
fi

source venv/Scripts/activate 2>/dev/null || source venv/bin/activate

echo "Устанавливаю зависимости (bot-only, Python 3.13 compatible)..."
pip install -r requirements-bot.txt -q

echo "Запускаю бота..."
export BACKEND_URL=http://localhost:8000
python -m app.bot.main
