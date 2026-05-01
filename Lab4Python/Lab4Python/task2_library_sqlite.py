import os
import sys
import json
import hashlib
import sqlite3
import xml.etree.ElementTree as ET

from PyQt5.QtWidgets import (
    QApplication, QWidget, QDialog, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QMessageBox, QTableWidget, QTableWidgetItem,
    QFileDialog
)


DB_PATH = os.path.join(os.path.dirname(__file__), "data", "library.db")


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)


def hash_password(password):
    return hashlib.md5(password.encode("utf-8")).hexdigest()


def init_database():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            login TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS authors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            country TEXT,
            years TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            author_id INTEGER,
            title TEXT,
            pages INTEGER,
            publisher TEXT,
            year INTEGER,
            FOREIGN KEY(author_id) REFERENCES authors(id)
        )
    """)

    cur.execute("SELECT COUNT(*) FROM users")
    count = cur.fetchone()[0]

    if count == 0:
        cur.execute(
            "INSERT INTO users (login, password_hash) VALUES (?, ?)",
            ("admin", hash_password("admin"))
        )

    conn.commit()
    conn.close()


def check_user(login, password):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT password_hash FROM users WHERE login = ?",
        (login,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        return False

    return row[0] == hash_password(password)


def get_authors():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, country, years FROM authors ORDER BY id")
    rows = cur.fetchall()
    conn.close()
    return rows


def get_books():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT books.id, books.author_id, books.title, books.pages, books.publisher, books.year
        FROM books
        ORDER BY books.id
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def add_author(name, country, years):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO authors (name, country, years) VALUES (?, ?, ?)",
        (name, country, years)
    )

    conn.commit()
    conn.close()


def add_book(author_id, title, pages, publisher, year):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO books (author_id, title, pages, publisher, year) VALUES (?, ?, ?, ?, ?)",
        (author_id, title, pages, publisher, year)
    )

    conn.commit()
    conn.close()


def get_author_by_id(author_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT id, name, country, years FROM authors WHERE id = ?",
        (author_id,)
    )
    row = cur.fetchone()
    conn.close()
    return row


def export_author_to_json(author, file_path):
    years_text = author[3] if author[3] else ""
    years_list = [0, 0]

    if "-" in years_text:
        parts = years_text.split("-")
        if len(parts) == 2:
            try:
                years_list = [int(parts[0]), int(parts[1])]
            except:
                years_list = [0, 0]

    data = {
        "name": author[1],
        "country": author[2],
        "years": years_list
    }

    text = "{\n"
    text += '  "name": "' + str(data["name"]) + '",\n'
    text += '  "country": "' + str(data["country"]) + '",\n'
    text += '  "years": [' + str(data["years"][0]) + ", " + str(data["years"][1]) + "]\n"
    text += "}\n"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)


def export_author_to_xml(author, file_path):
    years_text = author[3] if author[3] else ""
    born = ""
    died = ""

    if "-" in years_text:
        parts = years_text.split("-")
        if len(parts) == 2:
            born = parts[0]
            died = parts[1]

    text = "<author>\n"
    text += "  <name>" + str(author[1]) + "</name>\n"
    text += "  <country>" + str(author[2]) + "</country>\n"
    text += '  <years born="' + str(born) + '" died="' + str(died) + '"/>\n'
    text += "</author>\n"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)


def import_author_from_json(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    name = data.get("name", "")
    country = data.get("country", "")
    years = data.get("years", [0, 0])

    if isinstance(years, list) and len(years) == 2:
        years_text = str(years[0]) + "-" + str(years[1])
    else:
        years_text = ""

    return name, country, years_text


def import_author_from_xml(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()

    name = root.findtext("name", default="")
    country = root.findtext("country", default="")

    years_node = root.find("years")
    born = ""
    died = ""

    if years_node is not None:
        born = years_node.attrib.get("born", "")
        died = years_node.attrib.get("died", "")

    years_text = born + "-" + died
    return name, country, years_text


class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Авторизация")
        self.resize(300, 120)

        self.login_edit = QLineEdit()
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)

        self.login_button = QPushButton("Войти")
        self.login_button.clicked.connect(self.try_login)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Логин"))
        layout.addWidget(self.login_edit)
        layout.addWidget(QLabel("Пароль"))
        layout.addWidget(self.password_edit)
        layout.addWidget(self.login_button)
        self.setLayout(layout)

        self.success = False

    def try_login(self):
        login = self.login_edit.text().strip()
        password = self.password_edit.text().strip()

        if check_user(login, password):
            self.success = True
            self.accept()
        else:
            QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль")


class AddAuthorWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Добавление автора")
        self.resize(400, 220)

        self.name_edit = QLineEdit()
        self.country_edit = QLineEdit()
        self.years_edit = QLineEdit()

        self.import_button = QPushButton("Импорт из файла")
        self.import_button.clicked.connect(self.import_from_file)

        self.save_button = QPushButton("Сохранить")
        self.save_button.clicked.connect(self.save_author)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Имя"))
        layout.addWidget(self.name_edit)
        layout.addWidget(QLabel("Страна"))
        layout.addWidget(self.country_edit)
        layout.addWidget(QLabel("Годы жизни (например 1828-1910)"))
        layout.addWidget(self.years_edit)
        layout.addWidget(self.import_button)
        layout.addWidget(self.save_button)
        self.setLayout(layout)

    def import_from_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Открыть файл автора",
            "",
            "JSON Files (*.json);;XML Files (*.xml)"
        )

        if file_path == "":
            return

        try:
            if file_path.lower().endswith(".json"):
                name, country, years = import_author_from_json(file_path)
            else:
                name, country, years = import_author_from_xml(file_path)

            self.name_edit.setText(name)
            self.country_edit.setText(country)
            self.years_edit.setText(years)
        except:
            QMessageBox.warning(self, "Ошибка", "Не удалось прочитать файл")

    def save_author(self):
        name = self.name_edit.text().strip()
        country = self.country_edit.text().strip()
        years = self.years_edit.text().strip()

        if name == "":
            QMessageBox.warning(self, "Ошибка", "Имя автора пустое")
            return

        add_author(name, country, years)
        self.accept()


class AddBookWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Добавление книги")
        self.resize(400, 250)

        self.author_id_edit = QLineEdit()
        self.title_edit = QLineEdit()
        self.pages_edit = QLineEdit()
        self.publisher_edit = QLineEdit()
        self.year_edit = QLineEdit()

        self.save_button = QPushButton("Сохранить")
        self.save_button.clicked.connect(self.save_book)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("ID автора"))
        layout.addWidget(self.author_id_edit)
        layout.addWidget(QLabel("Название"))
        layout.addWidget(self.title_edit)
        layout.addWidget(QLabel("Количество страниц"))
        layout.addWidget(self.pages_edit)
        layout.addWidget(QLabel("Издательство"))
        layout.addWidget(self.publisher_edit)
        layout.addWidget(QLabel("Год издания"))
        layout.addWidget(self.year_edit)
        layout.addWidget(self.save_button)
        self.setLayout(layout)

    def save_book(self):
        try:
            author_id = int(self.author_id_edit.text().strip())
            pages = int(self.pages_edit.text().strip())
            year = int(self.year_edit.text().strip())
        except:
            QMessageBox.warning(self, "Ошибка", "Числовые поля заполнены неверно")
            return

        title = self.title_edit.text().strip()
        publisher = self.publisher_edit.text().strip()

        if title == "":
            QMessageBox.warning(self, "Ошибка", "Название книги пустое")
            return

        add_book(author_id, title, pages, publisher, year)
        self.accept()


class LibraryWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Информационная система библиотеки")
        self.resize(950, 500)

        self.authors_table = QTableWidget()
        self.authors_table.setColumnCount(4)
        self.authors_table.setHorizontalHeaderLabels(["ID", "Имя", "Страна", "Годы жизни"])

        self.books_table = QTableWidget()
        self.books_table.setColumnCount(6)
        self.books_table.setHorizontalHeaderLabels(["ID", "ID автора", "Название", "Страниц", "Издательство", "Год"])

        self.refresh_button = QPushButton("Обновить")
        self.refresh_button.clicked.connect(self.load_data)

        self.add_author_button = QPushButton("Добавить автора")
        self.add_author_button.clicked.connect(self.open_add_author)

        self.add_book_button = QPushButton("Добавить книгу")
        self.add_book_button.clicked.connect(self.open_add_book)

        self.export_json_button = QPushButton("Экспорт автора в JSON")
        self.export_json_button.clicked.connect(self.export_author_json)

        self.export_xml_button = QPushButton("Экспорт автора в XML")
        self.export_xml_button.clicked.connect(self.export_author_xml)

        top_buttons = QHBoxLayout()
        top_buttons.addWidget(self.refresh_button)
        top_buttons.addWidget(self.add_author_button)
        top_buttons.addWidget(self.add_book_button)
        top_buttons.addWidget(self.export_json_button)
        top_buttons.addWidget(self.export_xml_button)

        layout = QVBoxLayout()
        layout.addLayout(top_buttons)
        layout.addWidget(QLabel("Авторы"))
        layout.addWidget(self.authors_table)
        layout.addWidget(QLabel("Книги"))
        layout.addWidget(self.books_table)
        self.setLayout(layout)

        self.load_data()

    def load_data(self):
        authors = get_authors()
        books = get_books()

        self.authors_table.setRowCount(len(authors))
        for i, row in enumerate(authors):
            for j, value in enumerate(row):
                self.authors_table.setItem(i, j, QTableWidgetItem(str(value)))

        self.books_table.setRowCount(len(books))
        for i, row in enumerate(books):
            for j, value in enumerate(row):
                self.books_table.setItem(i, j, QTableWidgetItem(str(value)))

    def open_add_author(self):
        dialog = AddAuthorWindow()
        if dialog.exec_():
            self.load_data()

    def open_add_book(self):
        dialog = AddBookWindow()
        if dialog.exec_():
            self.load_data()

    def get_selected_author(self):
        row = self.authors_table.currentRow()

        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Сначала выберите автора")
            return None

        item = self.authors_table.item(row, 0)
        if item is None:
            return None

        author_id = int(item.text())
        return get_author_by_id(author_id)

    def export_author_json(self):
        author = self.get_selected_author()
        if author is None:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить автора в JSON",
            os.path.join(os.path.dirname(__file__), "exports", "author.json"),
            "JSON Files (*.json)"
        )

        if file_path == "":
            return

        try:
            export_author_to_json(author, file_path)
            QMessageBox.information(self, "Успех", "Автор сохранён в JSON")
        except:
            QMessageBox.warning(self, "Ошибка", "Не удалось сохранить файл")

    def export_author_xml(self):
        author = self.get_selected_author()
        if author is None:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить автора в XML",
            os.path.join(os.path.dirname(__file__), "exports", "author.xml"),
            "XML Files (*.xml)"
        )

        if file_path == "":
            return

        try:
            export_author_to_xml(author, file_path)
            QMessageBox.information(self, "Успех", "Автор сохранён в XML")
        except:
            QMessageBox.warning(self, "Ошибка", "Не удалось сохранить файл")


def run_task2():
    init_database()

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    login_window = LoginWindow()

    if login_window.exec_() == QDialog.Accepted:
        window = LibraryWindow()
        window.show()
        app.exec_()
