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

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, func
from sqlalchemy.orm import declarative_base, relationship, sessionmaker


DB_PATH = os.path.join(os.path.dirname(__file__), "data", "library_sqlalchemy.db")
ENGINE = create_engine("sqlite:///" + DB_PATH, echo=False)
Session = sessionmaker(bind=ENGINE)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    login = Column(String, primary_key=True)
    password_hash = Column(String, nullable=False)


class Author(Base):
    __tablename__ = "authors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String)
    country = Column(String)
    born_year = Column(Integer)
    died_year = Column(Integer)

    books = relationship("Book", back_populates="author")

    def years_text(self):
        born = "" if self.born_year is None else str(self.born_year)
        died = "" if self.died_year is None else str(self.died_year)
        return born + "-" + died


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, autoincrement=True)
    author_id = Column(Integer, ForeignKey("authors.id"))
    title = Column(String)
    pages = Column(Integer)
    publisher = Column(String)
    year = Column(Integer)

    author = relationship("Author", back_populates="books")


def hash_password(password):
    return hashlib.md5(password.encode("utf-8")).hexdigest()


def init_database():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    Base.metadata.create_all(ENGINE)

    session = Session()

    user = session.query(User).filter_by(login="admin").first()
    if user is None:
        user = User(login="admin", password_hash=hash_password("admin"))
        session.add(user)
        session.commit()

    session.close()


def check_user(login, password):
    session = Session()
    user = session.query(User).filter_by(login=login).first()
    session.close()

    if user is None:
        return False

    return user.password_hash == hash_password(password)


def export_author_to_json(author, file_path):
    text = "{\n"
    text += '  "name": "' + str(author.name) + '",\n'
    text += '  "country": "' + str(author.country) + '",\n'
    text += '  "years": [' + str(author.born_year or 0) + ", " + str(author.died_year or 0) + "]\n"
    text += "}\n"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)


def export_author_to_xml(author, file_path):
    born = "" if author.born_year is None else str(author.born_year)
    died = "" if author.died_year is None else str(author.died_year)

    text = "<author>\n"
    text += "  <name>" + str(author.name) + "</name>\n"
    text += "  <country>" + str(author.country) + "</country>\n"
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
            self.name_edit.setText(self.author.name or "")
            self.country_edit.setText(self.author.country or "")
            self.born_edit.setText("" if self.author.born_year is None else str(self.author.born_year))
            self.died_edit.setText("" if self.author.died_year is None else str(self.author.died_year))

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

        session = Session()

        if self.author is None:
            author = Author(
                name=name,
                country=country,
                born_year=born_year,
                died_year=died_year
            )
            session.add(author)
        else:
            author = session.query(Author).filter_by(id=self.author.id).first()
            if author is not None:
                author.name = name
                author.country = country
                author.born_year = born_year
                author.died_year = died_year

        session.commit()
        session.close()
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
            self.author_id_edit.setText("" if self.book.author_id is None else str(self.book.author_id))
            self.title_edit.setText(self.book.title or "")
            self.pages_edit.setText("" if self.book.pages is None else str(self.book.pages))
            self.publisher_edit.setText(self.book.publisher or "")
            self.year_edit.setText("" if self.book.year is None else str(self.book.year))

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

        session = Session()
        author = session.query(Author).filter_by(id=author_id).first()

        if author is None:
            session.close()
            QMessageBox.warning(self, "Ошибка", "Автора с таким ID нет")
            return

        if self.book is None:
            book = Book(
                author_id=author_id,
                title=title,
                pages=pages,
                publisher=publisher,
                year=year
            )
            session.add(book)
        else:
            book = session.query(Book).filter_by(id=self.book.id).first()
            if book is not None:
                book.author_id = author_id
                book.title = title
                book.pages = pages
                book.publisher = publisher
                book.year = year

        session.commit()
        session.close()
        self.accept()


class LibraryAlchemyWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Библиотека на SQLAlchemy")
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

    def load_data(self):
        session = Session()

        authors = session.query(Author).order_by(Author.id).all()
        books = session.query(Book).order_by(Book.id).all()

        self.authors_table.setRowCount(len(authors))
        for i, author in enumerate(authors):
            self.authors_table.setItem(i, 0, QTableWidgetItem(str(author.id)))
            self.authors_table.setItem(i, 1, QTableWidgetItem(str(author.name)))
            self.authors_table.setItem(i, 2, QTableWidgetItem(str(author.country)))
            self.authors_table.setItem(i, 3, QTableWidgetItem(author.years_text()))

        self.books_table.setRowCount(len(books))
        for i, book in enumerate(books):
            self.books_table.setItem(i, 0, QTableWidgetItem(str(book.id)))
            self.books_table.setItem(i, 1, QTableWidgetItem(str(book.author_id)))
            self.books_table.setItem(i, 2, QTableWidgetItem(str(book.title)))
            self.books_table.setItem(i, 3, QTableWidgetItem(str(book.pages)))
            self.books_table.setItem(i, 4, QTableWidgetItem(str(book.publisher)))
            self.books_table.setItem(i, 5, QTableWidgetItem(str(book.year)))

        session.close()

    def get_selected_author(self):
        row = self.authors_table.currentRow()

        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Сначала выберите автора")
            return None

        item = self.authors_table.item(row, 0)
        if item is None:
            return None

        author_id = int(item.text())

        session = Session()
        author = session.query(Author).filter_by(id=author_id).first()
        session.expunge_all()
        session.close()
        return author

    def get_selected_book(self):
        row = self.books_table.currentRow()

        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Сначала выберите книгу")
            return None

        item = self.books_table.item(row, 0)
        if item is None:
            return None

        book_id = int(item.text())

        session = Session()
        book = session.query(Book).filter_by(id=book_id).first()
        session.expunge_all()
        session.close()
        return book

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

        session = Session()
        authors = session.query(Author).filter(Author.born_year >= X, Author.born_year <= Y).all()
        session.close()

        lines = []
        lines.append("Фамилии авторов, родившихся между " + str(X) + " и " + str(Y) + ":")

        for author in authors:
            lines.append(surname_from_name(author.name))

        if len(authors) == 0:
            lines.append("Нет данных")

        self.output_edit.setPlainText("\n".join(lines))

    def query_books_russian_authors(self):
        session = Session()
        books = session.query(Book).join(Author).filter(Author.country == "Russia").all()
        session.close()

        lines = []
        lines.append("Книги авторов из России:")

        for book in books:
            lines.append(book.title)

        if len(books) == 0:
            lines.append("Нет данных")

        self.output_edit.setPlainText("\n".join(lines))

    def query_books_pages_more_than_n(self):
        N = 300

        session = Session()
        books = session.query(Book).filter(Book.pages > N).all()
        session.close()

        lines = []
        lines.append("Книги с количеством страниц больше " + str(N) + ":")

        for book in books:
            lines.append(book.title + " (" + str(book.pages) + " стр.)")

        if len(books) == 0:
            lines.append("Нет данных")

        self.output_edit.setPlainText("\n".join(lines))

    def query_authors_books_more_than_n(self):
        N = 1

        session = Session()
        rows = (
            session.query(Author.name, func.count(Book.id))
            .join(Book)
            .group_by(Author.id)
            .having(func.count(Book.id) > N)
            .all()
        )
        session.close()

        lines = []
        lines.append("Авторы с числом книг больше " + str(N) + ":")

        for row in rows:
            lines.append(str(row[0]) + " - " + str(row[1]) + " книг")

        if len(rows) == 0:
            lines.append("Нет данных")

        self.output_edit.setPlainText("\n".join(lines))


def run_task3():
    init_database()

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    login_window = LoginWindow()

    if login_window.exec_() == QDialog.Accepted:
        window = LibraryAlchemyWindow()
        window.show()
        app.exec_()
