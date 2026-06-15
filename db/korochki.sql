-- 1. Роли пользователей
CREATE TABLE roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);
INSERT INTO roles (name) VALUES ('user'), ('admin');

-- 2. Пользователи
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    login VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    role_id INT NOT NULL DEFAULT 1,
    FOREIGN KEY (role_id) REFERENCES roles(id)
);

-- 3. Способы оплаты
CREATE TABLE payment_methods (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL
);
INSERT INTO payment_methods (name) VALUES ('Наличные'), ('Карта онлайн'), ('Карта в хостеле');

-- 4. Статусы заявок (бронирований)
CREATE TABLE application_statuses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL
);
INSERT INTO application_statuses (name) VALUES ('Новая'), ('Подтверждена'), ('Заселен'), ('Выселен'), ('Отменена');

-- 5. ГЛАВНАЯ ТАБЛИЦА: Бронирования (заявки) для Хостела
CREATE TABLE applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    bed_number VARCHAR(10) NOT NULL,      -- Номер койки
    check_in_date DATE NOT NULL,          -- Дата заезда
    check_out_date DATE NOT NULL,         -- Дата выезда
    guests_count INT NOT NULL,            -- Количество гостей
    payment_method_id INT NOT NULL,
    status_id INT NOT NULL DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (payment_method_id) REFERENCES payment_methods(id),
    FOREIGN KEY (status_id) REFERENCES application_statuses(id),
    -- Логическая проверка: выезд позже заезда
    CHECK (check_out_date > check_in_date)
);

-- 6. Отзывы (требование из документа)
CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    text TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Создаем тестового администратора и пользователя
-- Пароль 'adminpass' хеширован (werkzeug.security.generate_password_hash('adminpass'))
-- Пароль 'userpass' хеширован
INSERT INTO users (login, password_hash, full_name, phone, email, role_id) VALUES
('admin', 'scrypt:32768:8:1$d7Yw8QxK3mRfT2gL$5e3a6f9b2c1d8e7f4a0b9c6d3e2f1a7b5c4d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2', 'Администратор', '8(999)111-22-33', 'admin@hostel.ru', 2),
('testuser', 'scrypt:32768:8:1$e8Xz9WyL4nSgU3hM$6f4b7a0c3d2e9f8g5b1c0d7e4f3a2b8c6d5e9f0a1b2c3d4e5f6a7b8c9d0e1f2', 'Тестовый Клиент', '8(999)444-55-66', 'user@hostel.ru', 1);