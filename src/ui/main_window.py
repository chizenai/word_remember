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
        
        self.setWindowTitle("近形词背单词助手")
        self.setMinimumSize(1000, 700)
        
        self._setup_ui()
        self._setup_shortcuts()
    
    def _setup_ui(self):
        """设置UI"""
        # 中央部件
        central = QWidget()
        self.setCentralWidget(central)
        
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 顶部导航栏
        nav_bar = self._create_nav_bar()
        layout.addWidget(nav_bar)
        
        # 页面堆栈
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)
        
        # 创建各页面（延迟导入避免循环依赖）
        from src.ui.word_list_page import WordListPage
        from src.ui.confusable_page import ConfusablePage
        from src.ui.review_page import ReviewPage
        from src.ui.import_page import ImportPage
        from src.ui.stats_page import StatsPage
        
        self.word_page = WordListPage(self.storage)
        self.confusable_page = ConfusablePage(self.storage)
        self.review_page = ReviewPage(self.storage)
        self.import_page = ImportPage(self.storage)
        self.stats_page = StatsPage(self.storage)
        
        self.stack.addWidget(self.word_page)
        self.stack.addWidget(self.confusable_page)
        self.stack.addWidget(self.review_page)
        self.stack.addWidget(self.import_page)
        self.stack.addWidget(self.stats_page)
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 | 快捷键: Ctrl+F 搜索, Ctrl+N 新建单词, Ctrl+R 复习")
    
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
        
        # 导航按钮
        self.btn_words = QPushButton("📚 单词管理")
        self.btn_words.setCheckable(True)
        self.btn_words.setChecked(True)
        self.btn_words.clicked.connect(lambda: self._switch_page(0))
        
        self.btn_confusable = QPushButton("🔗 近形词")
        self.btn_confusable.setCheckable(True)
        self.btn_confusable.clicked.connect(lambda: self._switch_page(1))
        
        self.btn_review = QPushButton("📝 复习")
        self.btn_review.setCheckable(True)
        self.btn_review.clicked.connect(lambda: self._switch_page(2))
        
        self.btn_import = QPushButton("📥 导入导出")
        self.btn_import.setCheckable(True)
        self.btn_import.clicked.connect(lambda: self._switch_page(3))
        
        self.btn_stats = QPushButton("📊 统计")
        self.btn_stats.setCheckable(True)
        self.btn_stats.clicked.connect(lambda: self._switch_page(4))
        
        self.nav_buttons = [self.btn_words, self.btn_confusable, self.btn_review, self.btn_import, self.btn_stats]
        
        layout.addWidget(self.btn_words)
        layout.addWidget(self.btn_confusable)
        layout.addWidget(self.btn_review)
        layout.addWidget(self.btn_import)
        layout.addWidget(self.btn_stats)
        
        layout.addStretch()
        
        # 深色模式切换
        self.btn_dark_mode = QPushButton("🌙")
        self.btn_dark_mode.setToolTip("切换深色模式")
        self.btn_dark_mode.setFixedWidth(40)
        self.btn_dark_mode.clicked.connect(self._toggle_dark_mode)
        layout.addWidget(self.btn_dark_mode)
        
        # 搜索框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 搜索单词... (Ctrl+F)")
        self.search_input.setFixedWidth(200)
        self.search_input.returnPressed.connect(self._on_search)
        layout.addWidget(self.search_input)
        
        return nav
    
    def _switch_page(self, index: int):
        """切换页面"""
        self.stack.setCurrentIndex(index)
        
        # 更新按钮状态
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)
        
        # 刷新页面数据
        current = self.stack.currentWidget()
        if hasattr(current, 'refresh'):
            current.refresh()
    
    def _on_search(self):
        """搜索"""
        query = self.search_input.text().strip()
        if query:
            self._switch_page(0)  # 切换到单词页面
            self.word_page.search(query)
    
    def _setup_shortcuts(self):
        """设置快捷键"""
        # Ctrl+F: 搜索
        QShortcut(QKeySequence("Ctrl+F"), self, lambda: self.search_input.setFocus())
        
        # Ctrl+N: 新建单词
        QShortcut(QKeySequence("Ctrl+N"), self, self._new_word)
        
        # Ctrl+R: 开始复习
        QShortcut(QKeySequence("Ctrl+R"), self, lambda: self._switch_page(2))
        
        # Esc: 返回主页
        QShortcut(QKeySequence("Escape"), self, lambda: self._switch_page(0))
    
    def _new_word(self):
        """新建单词"""
        self._switch_page(0)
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
            """)
        else:
            self.btn_dark_mode.setText("🌙")
            self.setStyleSheet("")
