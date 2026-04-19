"""练习中心页面 - 展示所有练习模式"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QMessageBox, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from src.services.storage_service import StorageService
from src.services.practice_engine import PracticeEngine


class PracticeCenterPage(QWidget):
    """练习中心页面"""

    def __init__(self, storage: StorageService, parent_navigator=None):
        super().__init__()
        self.storage = storage
        self.practice_engine = PracticeEngine(storage)
        self.parent_navigator = parent_navigator
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)

        title = QLabel("🎯 练习中心")
        title_font = QFont()
        title_font.setPointSize(24)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        desc = QLabel("选择一种练习模式，开始你的单词学习之旅")
        desc_font = QFont()
        desc_font.setPointSize(14)
        desc.setFont(desc_font)
        desc.setStyleSheet("color: #666666;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc)

        cards_container = QWidget()
        cards_layout = QVBoxLayout(cards_container)
        cards_layout.setSpacing(30)
        cards_layout.setContentsMargins(0, 0, 0, 0)

        row1 = QWidget()
        row1_layout = QHBoxLayout(row1)
        row1_layout.setSpacing(30)
        row1_layout.setContentsMargins(0, 0, 0, 0)

        spelling_card = self._create_practice_card(
            "✍️ 拼写练习",
            "给出释义，输入英文单词，提升拼写能力",
            "#3498db",
            lambda: self._navigate_to("spelling")
        )
        row1_layout.addWidget(spelling_card, 1)

        flashcard_card = self._create_practice_card(
            "🃏 闪卡模式",
            "正面显示单词，点击显示释义，快速复习",
            "#9b59b6",
            lambda: self._navigate_to("flashcard")
        )
        row1_layout.addWidget(flashcard_card, 1)

        cards_layout.addWidget(row1)

        row2 = QWidget()
        row2_layout = QHBoxLayout(row2)
        row2_layout.setSpacing(30)
        row2_layout.setContentsMargins(0, 0, 0, 0)

        listening_card = self._create_practice_card(
            "🎧 听力练习",
            "播放发音，选择或输入单词，提升听力",
            "#e67e22",
            lambda: self._navigate_to("listening")
        )
        row2_layout.addWidget(listening_card, 1)

        fill_blank_card = self._create_practice_card(
            "📝 填空练习",
            "给出例句，填写缺失单词，提升应用能力",
            "#27ae60",
            lambda: self._navigate_to("fill_blank")
        )
        row2_layout.addWidget(fill_blank_card, 1)

        cards_layout.addWidget(row2)

        layout.addWidget(cards_container)
        layout.addStretch()

        stats_container = QWidget()
        stats_layout = QHBoxLayout(stats_container)
        stats_layout.setContentsMargins(0, 0, 0, 0)
        stats_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.stats_label = QLabel("")
        stats_font = QFont()
        stats_font.setPointSize(12)
        self.stats_label.setFont(stats_font)
        self.stats_label.setStyleSheet("color: #666666;")
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stats_layout.addWidget(self.stats_label)

        layout.addWidget(stats_container)

    def _create_practice_card(self, title: str, description: str, color: str, callback) -> QFrame:
        """创建练习卡片"""
        card = QFrame()
        card.setMinimumSize(300, 180)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: white;
                border: 3px solid {color};
                border-radius: 15px;
                padding: 10px;
            }}
            QFrame:hover {{
                background-color: #f8f9fa;
                border: 4px solid {color};
            }}
        """)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.mousePressEvent = lambda event: callback()

        layout = QVBoxLayout(card)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(20)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet(f"color: {color}; background-color: transparent; border: none;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        desc_label = QLabel(description)
        desc_font = QFont()
        desc_font.setPointSize(12)
        desc_label.setFont(desc_font)
        desc_label.setStyleSheet("color: #555555; background-color: transparent; border: none;")
        desc_label.setWordWrap(True)
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc_label)

        return card

    def _navigate_to(self, practice_type: str):
        """导航到指定的练习页面"""
        if self.parent_navigator:
            self.parent_navigator.navigate_to_practice(practice_type)

    def refresh(self):
        """刷新页面"""
        from src.services.word_manager import WordManager
        word_manager = WordManager(self.storage)
        word_count = word_manager.get_word_count()

        if word_count == 0:
            self.stats_label.setText("暂无单词，请先添加一些单词")
        else:
            history = self.practice_engine.get_history(limit=5)
            total_sessions = len(history)
            if total_sessions > 0:
                avg_accuracy = sum(s.accuracy for s in history) / total_sessions * 100
                self.stats_label.setText(f"共 {word_count} 个单词 | 最近 {total_sessions} 次练习平均正确率: {avg_accuracy:.0f}%")
            else:
                self.stats_label.setText(f"共 {word_count} 个单词 | 开始你的第一次练习吧！")
