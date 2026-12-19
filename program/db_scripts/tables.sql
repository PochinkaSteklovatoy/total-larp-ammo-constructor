-- Ребут бд
DROP SCHEMA IF EXISTS public CASCADE;
CREATE SCHEMA IF NOT EXISTS public;

-- Производитель комплектующих
CREATE TABLE Manufacturer (
    manufacturer_id INT GENERATED AlWAYS AS IDENTITY PRIMARY KEY,
    manufacturer_name VARCHAR(100) UNIQUE NOT NULL, -- Название компании
    manufacturer_link VARCHAR(500) -- Ссылка на сайт производителя
);

-- Калибр патрона
CREATE TABLE Caliber (
    caliber_id SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    caliber_wid VARCHAR(50) NOT NULL, -- Ширина калибра. VARCHAR потому что есть дюймовые калибры, обозначающиеся через ".", к примеру .410
    caliber_len NUMERIC(3) NOT NULL CHECK(caliber_len > 0), -- Длина калибра (мм)
    UNIQUE (caliber_wid, caliber_len)
);

-- Виды посадончного гнезда капсюля, нужны для отслеживания совместимости гильзы и капсюля
CREATE TABLE Book_primer_slot (
    book_primer_slot_id SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    bps_type VARCHAR(50) UNIQUE NOT NULL -- Популярных типов на российском рынке три: Еврокапсюль, Жевело, ЦБО(он же Центробой)
);

-- Гильза
CREATE TABLE Cartridge_case (
    cartridge_case_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    case_manufacturer_id INT REFERENCES Manufacturer(manufacturer_id), -- Производитель
    case_caliber_id SMALLINT REFERENCES Caliber(caliber_id), -- Калибр
    case_primer_slot_id SMALLINT REFERENCES Book_primer_slot(book_primer_slot_id), -- Посадночное гнездо
    case_model VARCHAR(50) UNIQUE NOT NULL, -- Название модели гильзы
    case_length NUMERIC(5, 2) NOT NULL CHECK(case_length > 0), -- Длина гильзы (мм). Вроде как можно нормализовать, т.к. она по допускам одинаковая (но я пока этого не делал, TODO получается)
    case_width NUMERIC(5, 2) NOT NULL CHECK(case_width > 0), -- Внутренний диаметр гильзы (см), нужен для измерений с объёмом вмещаемого пороха
    case_material VARCHAR(50) NOT NULL, -- Материал гильзы (пластмассовая, железная, латунная, бумажная [она же папковая])
    case_weight NUMERIC(6, 2) NOT NULL CHECK(case_weight > 0), -- Масса (г)
    case_cost NUMERIC (7, 2) CHECK(case_cost > 0) -- Цена (руб\шт)
);

-- Капсюль, воспламенитель пороха в патроне
CREATE TABLE Primer (
    primer_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    prim_manufacturer_id INT REFERENCES Manufacturer(manufacturer_id) NOT NULL, -- Производитель
    prim_slot_type SMALLINT REFERENCES Book_primer_slot(book_primer_slot_id), -- Посадочное гнездо
    prim_model VARCHAR(50) NOT NULL,
    prim_power VARCHAR(20) NOT NULL, -- Мощность (низкая, средняя, высокая)
    prim_weight NUMERIC(6, 2) NOT NULL CHECK(prim_weight > 0), -- Масса (г)
    prim_cost NUMERIC(7, 2) CHECK(prim_cost > 0), -- Цена (руб\шт)
    UNIQUE (prim_model, prim_manufacturer_id)
);

-- Пыжи, контейнеры и им подобные
CREATE TABLE Wad_n_cup (
    wad_n_cup_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    wad_manufacturer_id INT REFERENCES Manufacturer(manufacturer_id) NOT NULL,
    wad_caliber_id SMALLINT REFERENCES Caliber(caliber_id) NOT NULL,
    wad_model VARCHAR(50) UNIQUE NOT NULL,
    wad_type VARCHAR(20) NOT NULL, -- Тип детали (пыж, пыж-обтюратор, пыж-контейнер, контейнер)
    wad_length NUMERIC(3, 0) NOT NULL CHECK(wad_length > 0), -- Длина (мм)
    wad_weight NUMERIC(6, 2) NOT NULL CHECK(wad_weight > 0), -- Масса (г)
    wad_cost NUMERIC(7, 2) CHECK(wad_cost > 0) -- Цена (руб\шт)
);

-- Снаряд (пуля, картечь, дробь)
CREATE TABLE Projectile (
    projectile_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proj_manufacturer_id INT REFERENCES Manufacturer(manufacturer_id) NOT NULL,
    proj_caliber_id SMALLINT REFERENCES Caliber(caliber_id) NOT NULL,
    proj_container_id INT REFERENCES Wad_n_cup(wad_n_cup_id), -- Контейнер, если он нужен для снаряда
    proj_model VARCHAR(50) NOT NULL,
    proj_type VARCHAR(50) NOT NULL, -- Тип снаряда: калиберная пуля, подкалиберная пуля, картечь или дробь
    proj_weight NUMERIC(6, 2) NOT NULL CHECK(proj_weight > 0), -- Масса (г)
    proj_cost NUMERIC(7, 2) CHECK(proj_cost > 0), -- Цена (руб\шт)
    UNIQUE (proj_manufacturer_id, proj_caliber_id, proj_model)
);

-- Порох
CREATE TABLE Powder (
    powder_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    powd_manufacturer_id INT REFERENCES Manufacturer(manufacturer_id) NOT NULL,
    powd_model VARCHAR(50) UNIQUE NOT NULL,
    powd_density NUMERIC(4, 3) NOT NULL CHECK(powd_density > 0), -- Насыпная плотность пороха (г\см^3). Это плотность пороха при его заряжании в патрон.
    powd_cost NUMERIC(7, 2) CHECK(powd_cost > 0) -- Цена (руб/кг)
);

-- Пользователь
CREATE TABLE Users (
    user_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_nickname VARCHAR(100) UNIQUE NOT NULL, -- Имя пользователя
    user_status VARCHAR(500), -- Статус/Описание
    user_avatar BYTEA -- Аватарка
);

-- Аутентификация пользователей
CREATE TABLE Auth (
    auth_user_id INT REFERENCES Users(user_id),
    auth_email VARCHAR(100) UNIQUE NULL, -- Эл. почта
    auth_password_hash TEXT NOT NULL -- Хэш пароля
);

--"Сборка" патрона, т.е. набор совместимых комплектующих, из которых и состоит конкретный патрон
CREATE TABLE Ammo_build (
    build_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    build_name VARCHAR(100)  NOT NULL, -- Название 
    build_author_id INT REFERENCES Users(user_id) NOT NULL, -- Пользователь-автор сборки
    build_caliber_id SMALLINT REFERENCES Caliber(caliber_id) NOT NULL, -- Калибр
    build_cartridge_case_id INT REFERENCES Cartridge_case(cartridge_case_id), -- Гильза
    build_projectile_id INT REFERENCES Projectile(projectile_id), -- Снаряд
    build_powder_id INT REFERENCES Powder(powder_id), -- Порох
    build_primer_id INT REFERENCES Primer(primer_id), -- Капсюль
    build_wad_or_wadcup_id INT REFERENCES Wad_n_cup(wad_n_cup_id), -- Пыж, пыж-обтюратор или пыж-контейнер.
    build_cup_id INT REFERENCES Wad_n_cup(wad_n_cup_id), -- Контейнер. Присутствует только если снаряд - дробь, картечь или подкалиберная пуля, и если в wad_or_wadcup находится не пыж-контейнер.
    build_powder_height NUMERIC(4, 2) CHECK(build_powder_height >= 0), -- "Высота" пороха (см) - длина промежутка вдоль гильзы, которая занята порохом. Нужна для вычисления объёма и массы.
    build_weight NUMERIC(6, 3) CHECK(build_weight >= 0), -- Масса всей сборки (г)
    build_cost NUMERIC(7, 2) CHECK(build_cost >= 0) -- Цена всей сборки (руб)
);

-- Тред/Пост/Топик/Обсуждение
CREATE TABLE Thread (
    thrd_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    thrd_author_id INT REFERENCES Users(user_id) NOT NULL, -- Автор треда
    thrd_build_id INT REFERENCES Ammo_build(build_id), -- Прикреплённая сборка
    thrd_image BYTEA, -- Прикреплённое изображение
    thrd_text VARCHAR(5000) NOT NULL, -- Текст треда
    thrd_date TIMESTAMPTZ(2) NOT NULL DEFAULT now() -- Время создания треда, задаётся автоматически
);

CREATE TABLE Comment_thread (
    comment_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    comment_parent_id BIGINT REFERENCES Comment_thread(comment_id), -- Родительский комментарий. Ссылается на комментарий, в ответ на который создан текущий комментарий. Если комментарий создан не в ответ на другой, то NULL
    comment_thrd_id BIGINT REFERENCES Thread(thrd_id) NOT NULL, -- Тред, под которым написан комментарий.
    comment_author_id INT REFERENCES Users(user_id) NOT NULL, -- Автор комментария
    comment_build_id INT REFERENCES Ammo_build(build_id), -- Прикреплённая к комментарию сборка
    comment_image BYTEA, -- Прикреплённое изображение
    comment_text VARCHAR(5000) NOT NULL, -- Текст комментария
    comment_date TIMESTAMPTZ(2) NOT NULL DEFAULT now() -- Время создания комментария, задаётся автоматически
);
