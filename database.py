import sqlite3
from typing import List, Dict

class Database:
    def __init__(self, db_file: str):  # Подключаемся к базе, файл создаётся, если отсутствует
        self.conn = sqlite3.connect(db_file, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Чтобы можно было обращаться к столбцам по имени
        self.cur = self.conn.cursor()  # создаём курсор для запросов

    def create_tables(self):
        self.cur.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )
        ''')
        self.conn.commit()

    def insert_user(self, name: str, email: str, password: str) -> bool:
        try:
            self.cur.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)"
                , (name, email, password))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            # email должен быть уникальным
            return False

    def insert_book(self, title: str, author: str, price: float): # Вставляем новую книгу, безопасно подставляя значения
        self.cur.execute(
            "INSERT INTO books (title, author, price) VALUES (?, ?, ?)",
            (title, author, price)
        )
        self.conn.commit()  # сохраняем изменения

    def get_books(self) -> List[Dict]: # Получаем все записи из таблицы
        self.cur.execute("SELECT * FROM books")
        rows = self.cur.fetchall()  # получаем все строки
        return [dict(row) for row in rows]  # Преобразуем каждый row (sqlite3.Row) в словарь для удобства

    def get_book(self, id:int) -> List[Dict]: # Получаем все записи из таблицы
        self.cur.execute("SELECT * FROM books WHERE id = ?", (id,))
        rows = self.cur.fetchone()  # получаем все строки
        return dict(rows)  # Преобразуем каждый row (sqlite3.Row) в словарь для удобства

    def get_user_by_email(self, email: str) -> List[Dict]:
        self.cur.execute("SELECT * FROM users WHERE email=?", (email,))
        row = self.cur.fetchone()
        return dict(row)

    # Создать таблицу корзины, если ещё нет
    def create_cart_table(self):
        self.cur.execute('''
            CREATE TABLE IF NOT EXISTS cart (
                user_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (user_id, book_id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (book_id) REFERENCES books(id)
            )
        ''')
        self.conn.commit()

    # Добавить книгу в корзину (увеличиваем quantity, если уже в корзине)
    def add_to_cart(self, user_id: int, book_id: int):
        self.cur.execute("SELECT quantity FROM cart WHERE user_id=? AND book_id=?", (user_id, book_id))
        row = self.cur.fetchone()
        if row:
            new_qty = row["quantity"] + 1
            self.cur.execute("UPDATE cart SET quantity=? WHERE user_id=? AND book_id=?", (new_qty, user_id, book_id))
        else:
            self.cur.execute("INSERT INTO cart (user_id, book_id, quantity) VALUES (?, ?, 1)", (user_id, book_id))
        self.conn.commit()

    # Удалить книгу из корзины целиком
    def remove_from_cart(self, user_id: int, book_id: int):
        self.cur.execute("DELETE FROM cart WHERE user_id=? AND book_id=?", (user_id, book_id))
        self.conn.commit()

    # Получить содержимое корзины с данными книг и количеством
    def get_cart(self, user_id: int):
        self.cur.execute('''
            SELECT books.id, books.title, books.author, cart.quantity
            FROM cart
            JOIN books ON cart.book_id = books.id
            WHERE cart.user_id = ?
        ''', (user_id,))
        return [dict(row) for row in self.cur.fetchall()]

    def close(self):
        self.cur.close()   # закрываем курсор
        self.conn.close()  # закрываем соединение