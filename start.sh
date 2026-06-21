#!/bin/bash
cd "$(dirname "$0")"
echo "🚀 Запуск Pilot Logbook..."

# Активируем виртуальное окружение
source venv/bin/activate 2>/dev/null

# Если нет виртуального окружения - создаем
if [ $? -ne 0 ]; then
    echo "📦 Создаю виртуальное окружение..."
    python3 -m venv venv
    source venv/bin/activate
fi

# Устанавливаем зависимости
echo "📦 Устанавливаю зависимости..."
pip install django djangorestframework pillow requests --quiet

# Делаем миграции
echo "🔄 Обновляю базу данных..."
python3 manage.py migrate --noinput

# Запускаем сервер
echo ""
echo "✅ Сервер запущен!"
echo "🌐 Открой в браузере: http://127.0.0.1:8000"
echo "🛑 Для остановки нажми: Ctrl + C"
echo ""

python3 manage.py runserver