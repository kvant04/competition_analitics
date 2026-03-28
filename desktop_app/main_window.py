"""
Главное окно: вкладки как на сайте (текст, изображение, парсинг, история).
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

import desktop_logic
import formatters


class _TextWorker(QThread):
    done = pyqtSignal(bool, object, str)

    def __init__(self, text: str):
        super().__init__()
        self._text = text

    def run(self):
        try:
            ok, data, err = asyncio.run(
                desktop_logic.analyze_text_desktop(self._text)
            )
            self.done.emit(ok, data, err or "")
        except Exception as e:
            self.done.emit(False, None, str(e))


class _ImageWorker(QThread):
    done = pyqtSignal(bool, object, str)

    def __init__(self, path: str):
        super().__init__()
        self._path = path

    def run(self):
        try:
            ok, data, err = asyncio.run(
                desktop_logic.analyze_image_path(self._path)
            )
            self.done.emit(ok, data, err or "")
        except Exception as e:
            self.done.emit(False, None, str(e))


class _ParseWorker(QThread):
    done = pyqtSignal(bool, object, str)

    def __init__(self, url: str):
        super().__init__()
        self._url = url

    def run(self):
        try:
            r = asyncio.run(desktop_logic.parse_and_analyze_url(self._url))
            if r.success and r.data:
                self.done.emit(True, r.data.model_dump(), "")
            else:
                self.done.emit(False, None, r.error or "")
        except Exception as e:
            self.done.emit(False, None, str(e))


class _BatchWorker(QThread):
    done = pyqtSignal(bool, object, str)

    def run(self):
        try:
            ok, data, err = asyncio.run(
                desktop_logic.parse_competitors_batch()
            )
            self.done.emit(ok, data, err or "")
        except Exception as e:
            self.done.emit(False, None, str(e))


STYLESHEET = """
QWidget { background-color: #0a0f1c; color: #f1f5f9; font-size: 14px; }
QTabWidget::pane { border: 1px solid #1e293b; border-radius: 8px; top: -1px; }
QTabBar::tab {
    background: #111827; color: #94a3b8; padding: 10px 18px; margin-right: 4px;
    border-top-left-radius: 8px; border-top-right-radius: 8px;
}
QTabBar::tab:selected { background: #1a2234; color: #22d3ee; }
QPlainTextEdit, QLineEdit {
    background: #0d1320; border: 1px solid #1e293b; border-radius: 8px;
    padding: 10px; selection-background-color: #06b6d4;
}
QPushButton {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #06b6d4, stop:1 #22d3ee);
    color: white; border: none; border-radius: 8px; padding: 10px 20px; font-weight: 600;
}
QPushButton:hover { background: #22d3ee; }
QPushButton:disabled { opacity: 0.45; }
QPushButton#secondary {
    background: #243049; color: #94a3b8; border: 1px solid #334155;
}
QPushButton#secondary:hover { background: #334155; color: #f1f5f9; }
QTextBrowser { background: #0d1320; border: 1px solid #1e293b; border-radius: 8px; }
QListWidget { background: #1a2234; border: 1px solid #1e293b; border-radius: 8px; }
QGroupBox { border: 1px solid #1e293b; border-radius: 8px; margin-top: 8px; padding-top: 8px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; color: #22d3ee; }
QLabel#hint { color: #64748b; font-size: 12px; }
"""


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Мониторинг конкурентов")
        self.resize(1280, 820)
        self._worker: QThread | None = None

        root = QHBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        tabs = QTabWidget()
        tabs.addTab(self._build_text_tab(), "Анализ текста")
        tabs.addTab(self._build_image_tab(), "Изображения")
        tabs.addTab(self._build_parse_tab(), "Парсинг сайта")
        tabs.addTab(self._build_history_tab(), "История")

        self._results = QTextBrowser()
        self._results.setOpenExternalLinks(False)
        self._results.setMinimumWidth(420)

        splitter.addWidget(tabs)
        splitter.addWidget(self._results)
        splitter.setSizes([520, 700])

        root.addWidget(splitter)

    def _set_busy(self, busy: bool):
        if busy:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        else:
            QApplication.restoreOverrideCursor()

    def _show_result_html(self, inner: str):
        self._results.setHtml(formatters.wrap_html(inner))

    def _build_text_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel("Текст конкурента (не менее 10 символов):"))
        self._text_input = QPlainTextEdit()
        self._text_input.setPlaceholderText("Вставьте текст с сайта, рекламы…")
        self._text_input.setMinimumHeight(200)
        lay.addWidget(self._text_input)
        btn = QPushButton("Проанализировать")
        btn.clicked.connect(self._on_text_analyze)
        lay.addWidget(btn)
        lay.addStretch()
        return w

    def _build_image_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        row = QHBoxLayout()
        self._img_path = QLineEdit()
        self._img_path.setReadOnly(True)
        self._img_path.setPlaceholderText("Файл не выбран")
        pick = QPushButton("Выбрать…")
        pick.setObjectName("secondary")
        pick.clicked.connect(self._pick_image)
        row.addWidget(self._img_path)
        row.addWidget(pick)
        lay.addLayout(row)
        self._img_preview = QLabel()
        self._img_preview.setMinimumHeight(180)
        self._img_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._img_preview.setStyleSheet("background:#0d1320;border-radius:8px;")
        lay.addWidget(self._img_preview)
        btn = QPushButton("Проанализировать")
        btn.clicked.connect(self._on_image_analyze)
        lay.addWidget(btn)
        lay.addWidget(QLabel("PNG, JPG, GIF, WEBP", objectName="hint"))
        lay.addStretch()
        return w

    def _build_parse_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel("URL сайта:"))
        row = QHBoxLayout()
        self._url_prefix = QLabel("https://")
        self._url_input = QLineEdit()
        self._url_input.setPlaceholderText("example.com")
        row.addWidget(self._url_prefix)
        row.addWidget(self._url_input)
        lay.addLayout(row)
        row2 = QHBoxLayout()
        b1 = QPushButton("Парсить и анализировать")
        b1.clicked.connect(self._on_parse_one)
        b2 = QPushButton("Все URL из COMPETITOR_URLS")
        b2.setObjectName("secondary")
        b2.clicked.connect(self._on_parse_batch)
        row2.addWidget(b1)
        row2.addWidget(b2)
        lay.addLayout(row2)
        hint = QLabel(
            "Несколько конкурентов: COMPETITOR_URLS в .env через запятую. "
            "Пакет может занять несколько минут."
        )
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        lay.addStretch()
        return w

    def _build_history_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        row = QHBoxLayout()
        ref = QPushButton("Обновить")
        ref.setObjectName("secondary")
        ref.clicked.connect(self._refresh_history)
        clr = QPushButton("Очистить историю")
        clr.setObjectName("secondary")
        clr.clicked.connect(self._clear_history)
        row.addWidget(ref)
        row.addWidget(clr)
        row.addStretch()
        lay.addLayout(row)
        self._history_list = QListWidget()
        lay.addWidget(self._history_list)
        return w

    def _pick_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Изображение",
            "",
            "Images (*.png *.jpg *.jpeg *.gif *.webp)",
        )
        if path:
            self._img_path.setText(path)
            pix = QPixmap(path)
            if not pix.isNull():
                self._img_preview.setPixmap(
                    pix.scaled(
                        400,
                        220,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )

    def _on_text_analyze(self):
        text = self._text_input.toPlainText().strip()
        if len(text) < 10:
            QMessageBox.warning(self, "Текст", "Минимум 10 символов.")
            return
        self._start_worker(
            _TextWorker(text),
            lambda ok, data, err: self._after_text(ok, data, err),
        )

    def _after_text(self, ok: bool, data, err: str):
        if ok and data:
            self._show_result_html(formatters.format_text_analysis(data))
        else:
            self._show_result_html(f"<p style='color:#ef4444;'>{formatters.esc(err)}</p>")

    def _on_image_analyze(self):
        path = self._img_path.text().strip()
        if not path:
            QMessageBox.warning(self, "Файл", "Выберите изображение.")
            return
        self._start_worker(
            _ImageWorker(path),
            lambda ok, data, err: self._after_image(ok, data, err),
        )

    def _after_image(self, ok: bool, data, err: str):
        if ok and data:
            self._show_result_html(formatters.format_image_analysis(data))
        else:
            self._show_result_html(f"<p style='color:#ef4444;'>{formatters.esc(err)}</p>")

    def _on_parse_one(self):
        u = self._url_input.text().strip()
        if not u:
            QMessageBox.warning(self, "URL", "Введите адрес сайта.")
            return
        if not u.startswith(("http://", "https://")):
            u = "https://" + u
        self._start_worker(
            _ParseWorker(u),
            lambda ok, data, err: self._after_parse(ok, data, err),
        )

    def _after_parse(self, ok: bool, data, err: str):
        if ok and data:
            self._show_result_html(formatters.format_parsed_content(data))
        else:
            self._show_result_html(f"<p style='color:#ef4444;'>{formatters.esc(err)}</p>")

    def _on_parse_batch(self):
        reply = QMessageBox.question(
            self,
            "Пакетный парсинг",
            "Запустить парсинг всех URL из COMPETITOR_URLS? Это может занять много времени.",
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._start_worker(
            _BatchWorker(),
            lambda ok, data, err: self._after_batch(ok, data, err),
        )

    def _after_batch(self, ok: bool, data, err: str):
        if ok and data:
            self._show_result_html(formatters.format_batch(data))
        else:
            self._show_result_html(f"<p style='color:#ef4444;'>{formatters.esc(err)}</p>")
        self._refresh_history()

    def _start_worker(self, worker: QThread, on_done):
        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, "Занято", "Дождитесь завершения текущей задачи.")
            return
        self._set_busy(True)

        def wrapped(ok, data, err):
            self._set_busy(False)
            self._worker = None
            on_done(ok, data, err)
            self._refresh_history()

        self._worker = worker
        worker.done.connect(wrapped)
        worker.start()

    def _refresh_history(self):
        from backend.services.history_service import history_service

        self._history_list.clear()
        for item in history_service.get_history():
            ts = item.timestamp.strftime("%d.%m %H:%M")
            line = f"[{ts}] {item.request_type}: {item.request_summary[:80]}"
            self._history_list.addItem(QListWidgetItem(line))

    def _clear_history(self):
        if (
            QMessageBox.question(self, "История", "Очистить всю историю?")
            != QMessageBox.StandardButton.Yes
        ):
            return
        from backend.services.history_service import history_service

        history_service.clear_history()
        self._history_list.clear()

    def showEvent(self, event):
        super().showEvent(event)
        self._refresh_history()


def run_app() -> int:
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    app.setApplicationName("Мониторинг конкурентов")
    win = MainWindow()
    win.show()
    return app.exec()
