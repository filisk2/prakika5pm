from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pymysql
import re
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__, static_folder='../frontend', static_url_path='')
CORS(app)

# --- Конфигурация БД (как в XAMPP по умолчанию) ---
DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': '',
    'database': 'korochki',
    'cursorclass': pymysql.cursors.DictCursor
}

def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

# --- Вспомогательные функции валидации ---
def is_valid_login(login):
    return re.fullmatch(r'[A-Za-z0-9]{6,}', login) is not None

def is_valid_phone(phone):
    return re.fullmatch(r'8\(\d{3}\)\d{3}-\d{2}-\d{2}', phone) is not None

def is_valid_email(email):
    return re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email) is not None

# --- Маршруты для статических HTML-страниц ---
@app.route('/')
@app.route('/<path:filename>')
def serve_frontend(filename='login.html'):
    return send_from_directory(app.static_folder, filename)

# --- API: Регистрация ---
@app.post('/api/register')
def register():
    data = request.get_json()
    login = data.get('login')
    password = data.get('password')
    full_name = data.get('full_name')
    phone = data.get('phone')
    email = data.get('email')

    # Валидация
    if not all([login, password, full_name, phone, email]):
        return jsonify({'error': 'Все поля обязательны'}), 400
    if not is_valid_login(login):
        return jsonify({'error': 'Логин: латиница/цифры, мин 6 символов'}), 400
    if len(password) < 8:
        return jsonify({'error': 'Пароль минимум 8 символов'}), 400
    if not is_valid_phone(phone):
        return jsonify({'error': 'Телефон в формате 8(XXX)XXX-XX-XX'}), 400
    if not is_valid_email(email):
        return jsonify({'error': 'Некорректный email'}), 400

    password_hash = generate_password_hash(password)
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO users (login, password_hash, full_name, phone, email, role_id) VALUES (%s, %s, %s, %s, %s, 1)",
                (login, password_hash, full_name, phone, email)
            )
            conn.commit()
            return jsonify({'success': True, 'user_id': cursor.lastrowid}), 200
    except pymysql.err.IntegrityError as e:
        return jsonify({'error': 'Логин или email уже существует'}), 400
    finally:
        conn.close()

# --- API: Авторизация ---
@app.post('/api/login')
def login():
    data = request.get_json()
    login = data.get('login')
    password = data.get('password')

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, password_hash, role_id FROM users WHERE login = %s", (login,))
            user = cursor.fetchone()
            if user and check_password_hash(user['password_hash'], password):
                return jsonify({
                    'success': True,
                    'user_id': user['id'],
                    'role_id': user['role_id']
                }), 200
            else:
                return jsonify({'error': 'Неверный логин или пароль'}), 401
    finally:
        conn.close()

# --- API: Создание бронирования (заявки) для Хостела ---
@app.post('/api/applications')
def create_application():
    data = request.get_json()
    user_id = data.get('user_id')
    bed_number = data.get('bed_number')
    check_in_date = data.get('check_in_date')
    check_out_date = data.get('check_out_date')
    guests_count = data.get('guests_count')
    payment_method_id = data.get('payment_method_id')

    if not all([user_id, bed_number, check_in_date, check_out_date, guests_count, payment_method_id]):
        return jsonify({'error': 'Заполните все поля'}), 400

    # Проверка дат
    if check_in_date >= check_out_date:
        return jsonify({'error': 'Дата выезда должна быть позже даты заезда'}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO applications (user_id, bed_number, check_in_date, check_out_date, guests_count, payment_method_id) VALUES (%s, %s, %s, %s, %s, %s)",
                (user_id, bed_number, check_in_date, check_out_date, guests_count, payment_method_id)
            )
            conn.commit()
            return jsonify({'success': True, 'id': cursor.lastrowid}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

# --- API: Получение бронирований текущего пользователя ---
@app.get('/api/applications/my')
def get_my_applications():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT a.id, a.bed_number, a.check_in_date, a.check_out_date, a.guests_count,
                       pm.name as payment_method, s.name as status
                FROM applications a
                JOIN payment_methods pm ON a.payment_method_id = pm.id
                JOIN application_statuses s ON a.status_id = s.id
                WHERE a.user_id = %s
                ORDER BY a.created_at DESC
            """, (user_id,))
            apps = cursor.fetchall()
            return jsonify(apps), 200
    finally:
        conn.close()

# --- API: Админ - все бронирования ---
@app.get('/api/admin/applications')
def admin_get_all_applications():
    # В реальном проекте тут нужна проверка role_id. Упрощенно: доверяем, что вызывает админ
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT a.id, u.login, a.bed_number, a.check_in_date, a.check_out_date, a.guests_count,
                       s.name as status
                FROM applications a
                JOIN users u ON a.user_id = u.id
                JOIN application_statuses s ON a.status_id = s.id
                ORDER BY a.created_at DESC
            """)
            apps = cursor.fetchall()
            return jsonify(apps), 200
    finally:
        conn.close()

# --- API: Админ - смена статуса ---
@app.patch('/api/admin/applications/<int:id>/status')
def change_status(id):
    data = request.get_json()
    new_status = data.get('status')  # ожидаем "Подтверждена", "Заселен" и т.д.
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Находим id статуса по имени
            cursor.execute("SELECT id FROM application_statuses WHERE name = %s", (new_status,))
            status_row = cursor.fetchone()
            if not status_row:
                return jsonify({'error': 'Неверный статус'}), 400
            cursor.execute("UPDATE applications SET status_id = %s WHERE id = %s", (status_row['id'], id))
            conn.commit()
            return jsonify({'success': True}), 200
    finally:
        conn.close()

if __name__ == '__main__':
    app.run(debug=True, port=5000)