import os
import sys
import json
import hashlib
import xml.etree.ElementTree as ET

from PyQt5.QtWidgets import (
    QApplication, QWidget, QDialog, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QMessageBox, QTableWidget, QTableWidgetItem,
    QFileDialog, QTextEdit
)

from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError


MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "library_mongo_db"


client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
db = client[DB_NAME]

users_collection = db["users"]
authors_collection = db["authors"]
books_collection = db["books"]


def hash_password(password):
    return hashlib.md5(password.encode("utf-8")).hexdigest()


def ping_server():
    try:
        client.admin.command("ping")
        return True
    except ServerSelectionTimeoutError:
        return False
    except:
        return False


def get_next_id(collection):
    doc = collection.find_one(sort=[("id", -1)])
    if doc is None:
        return 1
    return doc["id"] + 1


def init_database():
    if users_collection.count_documents({"login": "admin"}) == 0:
        users_collection.insert_one({
            "login": "admin",
            "password_hash": hash_password("admin")
        })


def check_user(login, password):
    user = users_collection.find_one({"login": login})
    if user is None:
        return False
    return user["password_hash"] == hash_password(password)


def export_author_to_json(author, file_path):
    text = "{\n"
    text += '  "name": "' + str(author.get("name", "")) + '",\n'
    text += '  "country": "' + str(author.get("country", "")) + '",\n'
    text += '  "years": [' + str(author.get("born_year", 0) or 0) + ", " + str(author.get("died_year", 0) or 0) + "]\n"
    text += "}\n"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)


def export_author_to_xml(author, file_path):
    born = "" if author.get("born_year") is None else str(author.get("born_year"))
    died = "" if author.get("died_year") is None else str(author.get("died_year"))

    text = "<author>\n"
    text += "  <name>" + str(author.get("name", "")) + "</name>\n"
    text += "  <country>" + str(author.get("country", "")) + "</country>\n"
    text += '  <years born="' + born + '" died="' + died + '"/>\n'
    text += "</author>\n"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)


def import_author_from_json(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    name = data.get("name", "")
    country = data.get("country", "")
    years = data.get("years", [None, None])

    born_year = None
    died_year = None

    if isinstance(years, list) and len(years) == 2:
        try:
            born_year = int(years[0])
        except:
            born_year = None

        try:
            died_year = int(years[1])
        except:
            died_year = None

    return name, country, born_year, died_year


def import_author_from_xml(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()

    name = root.findtext("name", default="")
    country = root.findtext("country", default="")

    years_node = root.find("years")
    born_year = None
    died_year = None

    if years_node is not None:
        born_text = years_node.attrib.get("born", "")
        died_text = years_node.attrib.get("died", "")

        try:
            born_year = int(born_text)
        except:
            born_year = None

        try:
            died_year = int(died_text)
        except:
            died_year = None

    return name, country, born_year, died_year


def surname_from_name(full_name):
    if full_name is None:
        return ""

    text = full_name.strip()

    if "." in text:
        parts = text.split(".")
        if len(parts) > 0:
            return parts[-1]

    parts = text.split()
    if len(parts) > 0:
        return parts[-1]

    return text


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

    def try_login(self):
        login = self.login_edit.text().strip()
        password = self.password_edit.text().strip()

        if check_user(login, password):
            self.accept()
        else:
            QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль")


class AddEditAuthorWindow(QDialog):
    def __init__(self, author=None):
        super().__init__()
        self.author = author

        if self.author is None:
            self.setWindowTitle("Добавление автора")
        else:
            self.setWindowTitle("Редактирование автора")

        self.resize(400, 240)

        self.name_edit = QLineEdit()
        self.country_edit = QLineEdit()
        self.born_edit = QLineEdit()
        self.died_edit = QLineEdit()

        self.import_button = QPushButton("Импорт из файла")
        self.import_button.clicked.connect(self.import_from_file)

        self.save_button = QPushButton("Сохранить")
        self.save_button.clicked.connect(self.save_author)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Имя"))
        layout.addWidget(self.name_edit)
        layout.addWidget(QLabel("Страна"))
        layout.addWidget(self.country_edit)
        layout.addWidget(QLabel("Год рождения"))
        layout.addWidget(self.born_edit)
        layout.addWidget(QLabel("Год смерти"))
        layout.addWidget(self.died_edit)
        layout.addWidget(self.import_button)
        layout.addWidget(self.save_button)
        self.setLayout(layout)

        if self.author is not None:
            self.name_edit.setText(self.author.get("name", ""))
            self.country_edit.setText(self.author.get("country", ""))
            self.born_edit.setText("" if self.author.get("born_year") is None else str(self.author.get("born_year")))
            self.died_edit.setText("" if self.author.get("died_year") is None else str(self.author.get("died_year")))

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
                name, country, born_year, died_year = import_author_from_json(file_path)
            else:
                name, country, born_year, died_year = import_author_from_xml(file_path)

            self.name_edit.setText(name)
            self.country_edit.setText(country)
            self.born_edit.setText("" if born_year is None else str(born_year))
            self.died_edit.setText("" if died_year is None else str(died_year))
        except:
            QMessageBox.warning(self, "Ошибка", "Не удалось прочитать файл")

    def save_author(self):
        name = self.name_edit.text().strip()
        country = self.country_edit.text().strip()

        if name == "":
            QMessageBox.warning(self, "Ошибка", "Имя автора пустое")
            return

        born_text = self.born_edit.text().strip()
        died_text = self.died_edit.text().strip()

        born_year = None
        died_year = None

        if born_text != "":
            try:
                born_year = int(born_text)
            except:
                QMessageBox.warning(self, "Ошибка", "Год рождения должен быть числом")
                return

        if died_text != "":
            try:
                died_year = int(died_text)
            except:
                QMessageBox.warning(self, "Ошибка", "Год смерти должен быть числом")
                return

        if self.author is None:
            authors_collection.insert_one({
                "id": get_next_id(authors_collection),
                "name": name,
                "country": country,
                "born_year": born_year,
                "died_year": died_year
            })
        else:
            authors_collection.update_one(
                {"id": self.author["id"]},
                {"$set": {
                    "name": name,
                    "country": country,
                    "born_year": born_year,
                    "died_year": died_year
                }}
            )

        self.accept()


class AddEditBookWindow(QDialog):
    def __init__(self, book=None):
        super().__init__()
        self.book = book

        if self.book is None:
            self.setWindowTitle("Добавление книги")
        else:
            self.setWindowTitle("Редактирование книги")

        self.resize(400, 260)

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

        if self.book is not None:
            self.author_id_edit.setText("" if self.book.get("author_id") is None else str(self.book.get("author_id")))
            self.title_edit.setText(self.book.get("title", ""))
            self.pages_edit.setText("" if self.book.get("pages") is None else str(self.book.get("pages")))
            self.publisher_edit.setText(self.book.get("publisher", ""))
            self.year_edit.setText("" if self.book.get("year") is None else str(self.book.get("year")))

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

        author = authors_collection.find_one({"id": author_id})
        if author is None:
            QMessageBox.warning(self, "Ошибка", "Автора с таким ID нет")
            return

        if self.book is None:
            books_collection.insert_one({
                "id": get_next_id(books_collection),
                "author_id": author_id,
                "title": title,
                "pages": pages,
                "publisher": publisher,
                "year": year
            })
        else:
            books_collection.update_one(
                {"id": self.book["id"]},
                {"$set": {
                    "author_id": author_id,
                    "title": title,
                    "pages": pages,
                    "publisher": publisher,
                    "year": year
                }}
            )

        self.accept()


class LibraryMongoWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Библиотека на MongoDB")
        self.resize(1100, 650)

        self.authors_table = QTableWidget()
        self.authors_table.setColumnCount(4)
        self.authors_table.setHorizontalHeaderLabels(["ID", "Имя", "Страна", "Годы жизни"])

        self.books_table = QTableWidget()
        self.books_table.setColumnCount(6)
        self.books_table.setHorizontalHeaderLabels(["ID", "ID автора", "Название", "Страниц", "Издательство", "Год"])

        self.output_edit = QTextEdit()
        self.output_edit.setReadOnly(True)

        self.refresh_button = QPushButton("Обновить")
        self.refresh_button.clicked.connect(self.load_data)

        self.add_author_button = QPushButton("Добавить автора")
        self.add_author_button.clicked.connect(self.open_add_author)

        self.edit_author_button = QPushButton("Редактировать автора")
        self.edit_author_button.clicked.connect(self.open_edit_author)

        self.add_book_button = QPushButton("Добавить книгу")
        self.add_book_button.clicked.connect(self.open_add_book)

        self.edit_book_button = QPushButton("Редактировать книгу")
        self.edit_book_button.clicked.connect(self.open_edit_book)

        self.export_json_button = QPushButton("Экспорт автора в JSON")
        self.export_json_button.clicked.connect(self.export_author_json)

        self.export_xml_button = QPushButton("Экспорт автора в XML")
        self.export_xml_button.clicked.connect(self.export_author_xml)

        self.query1_button = QPushButton("Запрос 1")
        self.query1_button.clicked.connect(self.query_authors_between_years)

        self.query2_button = QPushButton("Запрос 2")
        self.query2_button.clicked.connect(self.query_books_russian_authors)

        self.query3_button = QPushButton("Запрос 3")
        self.query3_button.clicked.connect(self.query_books_pages_more_than_n)

        self.query4_button = QPushButton("Запрос 4")
        self.query4_button.clicked.connect(self.query_authors_books_more_than_n)

        buttons1 = QHBoxLayout()
        buttons1.addWidget(self.refresh_button)
        buttons1.addWidget(self.add_author_button)
        buttons1.addWidget(self.edit_author_button)
        buttons1.addWidget(self.add_book_button)
        buttons1.addWidget(self.edit_book_button)

        buttons2 = QHBoxLayout()
        buttons2.addWidget(self.export_json_button)
        buttons2.addWidget(self.export_xml_button)

        buttons3 = QHBoxLayout()
        buttons3.addWidget(self.query1_button)
        buttons3.addWidget(self.query2_button)
        buttons3.addWidget(self.query3_button)
        buttons3.addWidget(self.query4_button)

        layout = QVBoxLayout()
        layout.addLayout(buttons1)
        layout.addLayout(buttons2)
        layout.addWidget(QLabel("Авторы"))
        layout.addWidget(self.authors_table)
        layout.addWidget(QLabel("Книги"))
        layout.addWidget(self.books_table)
        layout.addLayout(buttons3)
        layout.addWidget(QLabel("Результат запросов"))
        layout.addWidget(self.output_edit)
        self.setLayout(layout)

        self.load_data()

    def years_text(self, author):
        born = "" if author.get("born_year") is None else str(author.get("born_year"))
        died = "" if author.get("died_year") is None else str(author.get("died_year"))
        return born + "-" + died

    def load_data(self):
        authors = list(authors_collection.find({}, {"_id": 0}).sort("id", 1))
        books = list(books_collection.find({}, {"_id": 0}).sort("id", 1))

        self.authors_table.setRowCount(len(authors))
        for i, author in enumerate(authors):
            self.authors_table.setItem(i, 0, QTableWidgetItem(str(author.get("id", ""))))
            self.authors_table.setItem(i, 1, QTableWidgetItem(str(author.get("name", ""))))
            self.authors_table.setItem(i, 2, QTableWidgetItem(str(author.get("country", ""))))
            self.authors_table.setItem(i, 3, QTableWidgetItem(self.years_text(author)))

        self.books_table.setRowCount(len(books))
        for i, book in enumerate(books):
            self.books_table.setItem(i, 0, QTableWidgetItem(str(book.get("id", ""))))
            self.books_table.setItem(i, 1, QTableWidgetItem(str(book.get("author_id", ""))))
            self.books_table.setItem(i, 2, QTableWidgetItem(str(book.get("title", ""))))
            self.books_table.setItem(i, 3, QTableWidgetItem(str(book.get("pages", ""))))
            self.books_table.setItem(i, 4, QTableWidgetItem(str(book.get("publisher", ""))))
            self.books_table.setItem(i, 5, QTableWidgetItem(str(book.get("year", ""))))

    def get_selected_author(self):
        row = self.authors_table.currentRow()

        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Сначала выберите автора")
            return None

        item = self.authors_table.item(row, 0)
        if item is None:
            return None

        author_id = int(item.text())
        return authors_collection.find_one({"id": author_id}, {"_id": 0})

    def get_selected_book(self):
        row = self.books_table.currentRow()

        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Сначала выберите книгу")
            return None

        item = self.books_table.item(row, 0)
        if item is None:
            return None

        book_id = int(item.text())
        return books_collection.find_one({"id": book_id}, {"_id": 0})

    def open_add_author(self):
        dialog = AddEditAuthorWindow()
        if dialog.exec_():
            self.load_data()

    def open_edit_author(self):
        author = self.get_selected_author()
        if author is None:
            return

        dialog = AddEditAuthorWindow(author)
        if dialog.exec_():
            self.load_data()

    def open_add_book(self):
        dialog = AddEditBookWindow()
        if dialog.exec_():
            self.load_data()

    def open_edit_book(self):
        book = self.get_selected_book()
        if book is None:
            return

        dialog = AddEditBookWindow(book)
        if dialog.exec_():
            self.load_data()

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

    def query_authors_between_years(self):
        X = 1800
        Y = 1900

        authors = list(authors_collection.find({
            "born_year": {"$gte": X, "$lte": Y}
        }, {"_id": 0}).sort("id", 1))

        lines = []
        lines.append("Фамилии авторов, родившихся между " + str(X) + " и " + str(Y) + ":")

        for author in authors:
            lines.append(surname_from_name(author.get("name", "")))

        if len(authors) == 0:
            lines.append("Нет данных")

        self.output_edit.setPlainText("\n".join(lines))

    def query_books_russian_authors(self):
        russian_authors = list(authors_collection.find({"country": "Russia"}, {"_id": 0, "id": 1}))
        author_ids = [a["id"] for a in russian_authors]

        books = list(books_collection.find({
            "author_id": {"$in": author_ids}
        }, {"_id": 0}).sort("id", 1))

        lines = []
        lines.append("Книги авторов из России:")

        for book in books:
            lines.append(book.get("title", ""))

        if len(books) == 0:
            lines.append("Нет данных")

        self.output_edit.setPlainText("\n".join(lines))

    def query_books_pages_more_than_n(self):
        N = 300

        books = list(books_collection.find({
            "pages": {"$gt": N}
        }, {"_id": 0}).sort("id", 1))

        lines = []
        lines.append("Книги с количеством страниц больше " + str(N) + ":")

        for book in books:
            lines.append(str(book.get("title", "")) + " (" + str(book.get("pages", "")) + " стр.)")

        if len(books) == 0:
            lines.append("Нет данных")

        self.output_edit.setPlainText("\n".join(lines))

    def query_authors_books_more_than_n(self):
        N = 1

        pipeline = [
            {"$group": {"_id": "$author_id", "book_count": {"$sum": 1}}},
            {"$match": {"book_count": {"$gt": N}}},
            {"$sort": {"_id": 1}}
        ]

        rows = list(books_collection.aggregate(pipeline))

        lines = []
        lines.append("Авторы с числом книг больше " + str(N) + ":")

        for row in rows:
            author = authors_collection.find_one({"id": row["_id"]}, {"_id": 0, "name": 1})
            if author is not None:
                lines.append(str(author.get("name", "")) + " - " + str(row["book_count"]) + " книг")

        if len(rows) == 0:
            lines.append("Нет данных")

        self.output_edit.setPlainText("\n".join(lines))


def run_task4():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    if not ping_server():
        QMessageBox.warning(
            None,
            "MongoDB",
            "MongoDB не запущен или недоступен по адресу mongodb://localhost:27017/"
        )
        return

    init_database()

    login_window = LoginWindow()

    if login_window.exec_() == QDialog.Accepted:
        window = LibraryMongoWindow()
        window.show()
        app.exec_()
