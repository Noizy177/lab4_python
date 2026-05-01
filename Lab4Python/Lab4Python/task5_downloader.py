import os
import sys
import time
from urllib.parse import urlparse

import requests

from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QMessageBox, QProgressBar
)

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


DOWNLOADS_FOLDER = os.path.join(os.path.dirname(__file__), "downloads")


def format_time_ms(ms):
    seconds = ms // 1000
    milliseconds = ms % 1000
    return str(seconds) + "s " + str(milliseconds) + "ms"


def format_size(size_bytes):
    return f"{size_bytes:,}".replace(",", " ") + " B"


def get_filename_from_url(url, index):
    path = urlparse(url).path
    name = os.path.basename(path)

    if name == "":
        name = "file_" + str(index + 1) + ".bin"

    return name


class DownloadThread(QThread):
    progress_changed = pyqtSignal(int, int)
    percent_changed = pyqtSignal(int, str)
    finished_download = pyqtSignal(int, str, int, int)
    error_download = pyqtSignal(int, str)

    def __init__(self, index, url):
        super().__init__()
        self.index = index
        self.url = url

    def run(self):
        try:
            os.makedirs(DOWNLOADS_FOLDER, exist_ok=True)

            file_name = get_filename_from_url(self.url, self.index)
            save_path = os.path.join(DOWNLOADS_FOLDER, file_name)

            start_time = time.perf_counter()

            response = requests.get(self.url, stream=True, timeout=30)
            response.raise_for_status()

            total_size = int(response.headers.get("Content-Length", 0))
            downloaded_size = 0

            with open(save_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=4096):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)

                        if total_size > 0:
                            percent = int(downloaded_size * 100 / total_size)
                            if percent > 100:
                                percent = 100
                            self.progress_changed.emit(self.index, percent)
                            self.percent_changed.emit(self.index, str(percent) + "%")

            elapsed_ms = int((time.perf_counter() - start_time) * 1000)

            self.progress_changed.emit(self.index, 100)
            self.percent_changed.emit(self.index, "100%")
            self.finished_download.emit(self.index, file_name, elapsed_ms, downloaded_size)

        except Exception as e:
            self.error_download.emit(self.index, str(e))


class ChartWindow(QWidget):
    def __init__(self, results):
        super().__init__()
        self.setWindowTitle("Files info")
        self.resize(900, 500)

        layout = QVBoxLayout()

        figure = Figure()
        canvas = FigureCanvas(figure)

        ax1 = figure.add_subplot(121)
        ax2 = figure.add_subplot(122)

        names = [item["file_name"] for item in results]
        times_seconds = [item["elapsed_ms"] / 1000.0 for item in results]
        sizes_mb = [item["size_bytes"] / (1024 * 1024) for item in results]

        bars = ax1.bar(names, times_seconds)
        ax1.set_title("Download time plot")
        ax1.set_ylabel("Download time")
        ax1.set_xlabel("Files")

        for i, bar in enumerate(bars):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                format_time_ms(results[i]["elapsed_ms"]),
                ha="center",
                va="bottom"
            )

        labels = []
        for i in range(len(names)):
            labels.append(names[i] + "\n[" + format_size(results[i]["size_bytes"]) + "]")

        ax2.pie(sizes_mb, labels=labels)
        ax2.set_title("File size")

        figure.tight_layout()

        layout.addWidget(canvas)
        self.setLayout(layout)


class DownloaderWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Загрузка файлов")
        self.resize(700, 300)

        self.threads = []
        self.results = {}
        self.finished_count = 0
        self.active_count = 0
        self.chart_window = None

        self.url_edit_1 = QLineEdit()
        self.url_edit_2 = QLineEdit()
        self.url_edit_3 = QLineEdit()

        self.progress_1 = QProgressBar()
        self.progress_2 = QProgressBar()
        self.progress_3 = QProgressBar()

        self.percent_1 = QLabel("0%")
        self.percent_2 = QLabel("0%")
        self.percent_3 = QLabel("0%")

        self.start_button = QPushButton("Start downloading!")
        self.start_button.clicked.connect(self.start_downloading)

        main_layout = QVBoxLayout()

        self.add_download_row(main_layout, "URL 1:", self.url_edit_1, self.progress_1, self.percent_1)
        self.add_download_row(main_layout, "URL 2:", self.url_edit_2, self.progress_2, self.percent_2)
        self.add_download_row(main_layout, "URL 3:", self.url_edit_3, self.progress_3, self.percent_3)

        main_layout.addWidget(self.start_button)

        self.setLayout(main_layout)

    def add_download_row(self, main_layout, label_text, line_edit, progress_bar, percent_label):
        row1 = QHBoxLayout()
        row1.addWidget(QLabel(label_text))
        row1.addWidget(line_edit)

        row2 = QHBoxLayout()
        row2.addWidget(progress_bar)
        row2.addWidget(percent_label)

        main_layout.addLayout(row1)
        main_layout.addLayout(row2)

    def start_downloading(self):
        urls = [
            self.url_edit_1.text().strip(),
            self.url_edit_2.text().strip(),
            self.url_edit_3.text().strip()
        ]

        active_urls = [(i, url) for i, url in enumerate(urls) if url != ""]

        if len(active_urls) == 0:
            QMessageBox.warning(self, "Ошибка", "Введите хотя бы один URL")
            return

        self.progress_1.setValue(0)
        self.progress_2.setValue(0)
        self.progress_3.setValue(0)

        self.percent_1.setText("0%")
        self.percent_2.setText("0%")
        self.percent_3.setText("0%")

        self.results = {}
        self.finished_count = 0
        self.active_count = len(active_urls)
        self.threads = []

        self.start_button.setEnabled(False)

        for index, url in active_urls:
            thread = DownloadThread(index, url)
            thread.progress_changed.connect(self.update_progress)
            thread.percent_changed.connect(self.update_percent)
            thread.finished_download.connect(self.download_finished)
            thread.error_download.connect(self.download_error)
            self.threads.append(thread)
            thread.start()

    def update_progress(self, index, percent):
        if index == 0:
            self.progress_1.setValue(percent)
        elif index == 1:
            self.progress_2.setValue(percent)
        elif index == 2:
            self.progress_3.setValue(percent)

    def update_percent(self, index, text):
        if index == 0:
            self.percent_1.setText(text)
        elif index == 1:
            self.percent_2.setText(text)
        elif index == 2:
            self.percent_3.setText(text)

    def download_finished(self, index, file_name, elapsed_ms, size_bytes):
        self.results[index] = {
            "file_name": file_name,
            "elapsed_ms": elapsed_ms,
            "size_bytes": size_bytes
        }

        self.finished_count += 1
        self.check_all_finished()

    def download_error(self, index, error_text):
        if index == 0:
            self.percent_1.setText("Ошибка")
        elif index == 1:
            self.percent_2.setText("Ошибка")
        elif index == 2:
            self.percent_3.setText("Ошибка")

        QMessageBox.warning(self, "Ошибка загрузки", error_text)

        self.finished_count += 1
        self.check_all_finished()

    def check_all_finished(self):
        if self.finished_count == self.active_count:
            self.start_button.setEnabled(True)

            if len(self.results) > 0:
                ordered_results = []
                for key in sorted(self.results.keys()):
                    ordered_results.append(self.results[key])

                self.chart_window = ChartWindow(ordered_results)
                self.chart_window.show()


def run_task5():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    window = DownloaderWindow()
    window.show()
    app.exec_()
