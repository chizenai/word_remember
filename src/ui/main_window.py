"""主窗口"""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QStackedWidget, QLabel, QLineEdit,
    QMessageBox, QStatusBar
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QShortcut, QKeySequence

from src.services.storage_service import StorageService


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self, storage: StorageService = None):
        super().__init__()
        self.storage = storage or StorageService()
        self.storage.initialize_schema()
        self._dark_mode = False
        self._page_indices = {}

        self.setWindowTitle("近形词背单词助手")
        self.setMinimumSize(1000, 700)

        self._setup_ui()
        self._setup_shortcuts()

    def _setup_ui(self):
        """设置UI"""
        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        nav_bar = self._create_nav_bar()
        layout.addWidget(nav_bar)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self._create_pages()

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 | 快捷键: Ctrl+F 搜索, Ctrl+N 新建单词")

    def _create_pages(self):
        """创建所有页面"""
        from src.ui.word_list_page import WordListPage
        from src.ui.confusable_page import ConfusablePage
        from src.ui.review_page import ReviewPage
        from src.ui.import_page import ImportPage
        from src.ui.stats_page import StatsPage
        from src.ui.practice_center_page import PracticeCenterPage
        from src.ui.spelling_page import SpellingPage
        from src.ui.flashcard_page import FlashcardPage
        from src.ui.listening_page import ListeningPage
        from src.ui.fill_blank_page import FillBlankPage

        self.word_page = WordListPage(self.storage)
        self.confusable_page = ConfusablePage(self.storage)
        self.review_page = ReviewPage(self.storage)
        self.import_page = ImportPage(self.storage)
        self.stats_page = StatsPage(self.storage)

        self.practice_center_page = PracticeCenterPage(self.storage, self)
        self.spelling_page = SpellingPage(self.storage)
        self.flashcard_page = FlashcardPage(self.storage)
        self.listening_page = ListeningPage(self.storage)
        self.fill_blank_page = FillBlankPage(self.storage)

        idx = 0
        self.stack.addWidget(self.word_page)
        self._page_indices["word"] = idx
        idx += 1

        self.stack.addWidget(self.confusable_page)
        self._page_indices["confusable"] = idx
        idx += 1

        self.stack.addWidget(self.practice_center_page)
        self._page_indices["practice_center"] = idx
        idx += 1

        self.stack.addWidget(self.spelling_page)
        self._page_indices["spelling"] = idx
        idx += 1

        self.stack.addWidget(self.flashcard_page)
        self._page_indices["flashcard"] = idx
        idx += 1

        self.stack.addWidget(self.listening_page)
        self._page_indices["listening"] = idx
        idx += 1

        self.stack.addWidget(self.fill_blank_page)
        self._page_indices["fill_blank"] = idx
        idx += 1

        self.stack.addWidget(self.review_page)
        self._page_indices["review"] = idx
        idx += 1

        self.stack.addWidget(self.import_page)
        self._page_indices["import"] = idx
        idx += 1

        self.stack.addWidget(self.stats_page)
        self._page_indices["stats"] = idx
        idx += 1

    def _create_nav_bar(self) -> QWidget:
        """创建导航栏"""
        nav = QWidget()
        nav.setStyleSheet("""
            QWidget {
                background-color: #2c3e50;
                padding: 5px;
            }
            QPushButton {
                background-color: transparent;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #34495e;
            }
            QPushButton:checked {
                background-color: #3498db;
            }
            QLineEdit {
                padding: 8px;
                border-radius: 5px;
                border: none;
                background-color: #34495e;
                color: white;
            }
            QLineEdit::placeholder {
                color: #95a5a6;
            }
        """)

        layout = QHBoxLayout(nav)
        layout.setContentsMargins(10, 5, 10, 5)

        self.btn_words = QPushButton("📚 单词管理")
        self.btn_words.setCheckable(True)
        self.btn_words.setChecked(True)
        self.btn_words.clicked.connect(lambda: self._switch_page("word"))

        self.btn_confusable = QPushButton("🔗 近形词")
        self.btn_confusable.setCheckable(True)
        self.btn_confusable.clicked.connect(lambda: self._switch_page("confusable"))

        self.btn_practice = QPushButton("🎯 练习中心")
        self.btn_practice.setCheckable(True)
        self.btn_practice.clicked.connect(lambda: self._switch_page("practice_center"))

        self.btn_review = QPushButton("📝 复习")
        self.btn_review.setCheckable(True)
        self.btn_review.clicked.connect(lambda: self._switch_page("review"))

        self.btn_import = QPushButton("📥 导入导出")
        self.btn_import.setCheckable(True)
        self.btn_import.clicked.connect(lambda: self._switch_page("import"))

        self.btn_stats = QPushButton("📊 统计")
        self.btn_stats.setCheckable(True)
        self.btn_stats.clicked.connect(lambda: self._switch_page("stats"))

        self.nav_buttons = {
            "word": self.btn_words,
            "confusable": self.btn_confusable,
            "practice_center": self.btn_practice,
            "review": self.btn_review,
            "import": self.btn_import,
            "stats": self.btn_stats
        }

        layout.addWidget(self.btn_words)
        layout.addWidget(self.btn_confusable)
        layout.addWidget(self.btn_practice)
        layout.addWidget(self.btn_review)
        layout.addWidget(self.btn_import)
        layout.addWidget(self.btn_stats)

        layout.addStretch()

        self.btn_dark_mode = QPushButton("🌙")
        self.btn_dark_mode.setToolTip("切换深色模式")
        self.btn_dark_mode.setFixedWidth(40)
        self.btn_dark_mode.clicked.connect(self._toggle_dark_mode)
        layout.addWidget(self.btn_dark_mode)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 搜索单词... (Ctrl+F)")
        self.search_input.setFixedWidth(200)
        self.search_input.returnPressed.connect(self._on_search)
        layout.addWidget(self.search_input)

        return nav

    def navigate_to_practice(self, practice_type: str):
        """导航到指定的练习页面"""
        if practice_type in self._page_indices:
            idx = self._page_indices[practice_type]
            self.stack.setCurrentIndex(idx)

            for key, btn in self.nav_buttons.items():
                btn.setChecked(key == "practice_center")

            current = self.stack.currentWidget()
            if hasattr(current, 'refresh'):
                current.refresh()

    def _switch_page(self, page_key: str):
        """切换页面"""
        if page_key not in self._page_indices:
            return

        idx = self._page_indices[page_key]
        self.stack.setCurrentIndex(idx)

        for key, btn in self.nav_buttons.items():
            btn.setChecked(key == page_key)

        current = self.stack.currentWidget()
        if hasattr(current, 'refresh'):
            current.refresh()

    def _on_search(self):
        """搜索"""
        query = self.search_input.text().strip()
        if query:
            self._switch_page("word")
            self.word_page.search(query)

    def _setup_shortcuts(self):
        """设置快捷键"""
        QShortcut(QKeySequence("Ctrl+F"), self, lambda: self.search_input.setFocus())

        QShortcut(QKeySequence("Ctrl+N"), self, self._new_word)

        QShortcut(QKeySequence("Ctrl+R"), self, lambda: self._switch_page("review"))

        QShortcut(QKeySequence("Escape"), self, lambda: self._switch_page("word"))

    def _new_word(self):
        """新建单词"""
        self._switch_page("word")
        self.word_page.show_add_dialog()

    def show_message(self, message: str, is_error: bool = False):
        """显示状态消息"""
        self.status_bar.showMessage(message, 5000)
        if is_error:
            QMessageBox.warning(self, "错误", message)

    def _toggle_dark_mode(self):
        """切换深色模式"""
        self._dark_mode = not self._dark_mode

        if self._dark_mode:
            self.btn_dark_mode.setText("☀️")
            self.setStyleSheet("""
                QMainWindow, QWidget {
                    background-color: #1e1e1e;
                    color: #e0e0e0;
                }
                QTableWidget {
                    background-color: #2d2d2d;
                    color: #e0e0e0;
                    gridline-color: #3d3d3d;
                    selection-background-color: #3498db;
                }
                QTableWidget::item {
                    padding: 5px;
                }
                QHeaderView::section {
                    background-color: #3d3d3d;
                    color: #e0e0e0;
                    padding: 5px;
                    border: 1px solid #4d4d4d;
                }
                QLineEdit, QTextEdit {
                    background-color: #2d2d2d;
                    color: #e0e0e0;
                    border: 1px solid #3d3d3d;
                    padding: 5px;
                    border-radius: 3px;
                }
                QPushButton {
                    background-color: #3d3d3d;
                    color: #e0e0e0;
                    border: 1px solid #4d4d4d;
                    padding: 8px 15px;
                    border-radius: 5px;
                }
                QPushButton:hover {
                    background-color: #4d4d4d;
                }
                QPushButton:pressed {
                    background-color: #5d5d5d;
                }
                QGroupBox {
                    border: 1px solid #3d3d3d;
                    color: #e0e0e0;
                }
                QLabel {
                    color: #e0e0e0;
                }
                QListWidget {
                    background-color: #2d2d2d;
                    color: #e0e0e0;
                    border: 1px solid #3d3d3d;
                }
                QScrollBar:vertical {
                    background-color: #2d2d2d;
                    width: 12px;
                }
                QScrollBar::handle:vertical {
                    background-color: #4d4d4d;
                    border-radius: 6px;
                }
                QMessageBox {
                    background-color: #2d2d2d;
                }
                QFrame {
                    background-color: #2d2d2d;
                }
                QProgressBar {
                    border: none;
                    background-color: #3d3d3d;
                    height: 8px;
                    border-radius: 4px;
                }
                QProgressBar::chunk {
                    background-color: #3498db;
                    border-radius: 4px;
                }
                QSpinBox {
                    background-color: #2d2d2d;
                    color: #e0e0e0;
                    border: 1px solid #3d3d3d;
                    padding: 5px;
                }
                QRadioButton {
                    color: #e0e0e0;
                }
            """)
        else:
            self.btn_dark_mode.setText("🌙")
            self.setStyleSheet("")
