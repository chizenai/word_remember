"""练习中心页面 - 展示所有练习模式"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QMessageBox
)
from PyQt6.QtCore import Qt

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
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("🎯 练习中心")
        title.setStyleSheet("font-size: 32px; font-weight: bold; margin-bottom: 10px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        desc = QLabel("选择一种练习模式，开始你的单词学习之旅")
        desc.setStyleSheet("font-size: 16px; color: #6c757d; margin-bottom: 40px;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc)

        cards_layout = QVBoxLayout()
        cards_layout.setSpacing(20)

        row1_layout = QHBoxLayout()
        row1_layout.setSpacing(20)
        row1_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        spelling_card = self._create_practice_card(
            "✍️ 拼写练习",
            "给出释义，输入英文单词，提升拼写能力",
            "#3498db",
            lambda: self._navigate_to("spelling")
        )
        row1_layout.addWidget(spelling_card)

        flashcard_card = self._create_practice_card(
            "🃏 闪卡模式",
            "正面显示单词，点击显示释义，快速复习",
            "#9b59b6",
            lambda: self._navigate_to("flashcard")
        )
        row1_layout.addWidget(flashcard_card)

        cards_layout.addLayout(row1_layout)

        row2_layout = QHBoxLayout()
        row2_layout.setSpacing(20)
        row2_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        listening_card = self._create_practice_card(
            "🎧 听力练习",
            "播放发音，选择或输入单词，提升听力",
            "#e67e22",
            lambda: self._navigate_to("listening")
        )
        row2_layout.addWidget(listening_card)

        fill_blank_card = self._create_practice_card(
            "📝 填空练习",
            "给出例句，填写缺失单词，提升应用能力",
            "#27ae60",
            lambda: self._navigate_to("fill_blank")
        )
        row2_layout.addWidget(fill_blank_card)

        cards_layout.addLayout(row2_layout)

        layout.addLayout(cards_layout)
        layout.addStretch()

        stats_layout = QHBoxLayout()
        stats_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.stats_label = QLabel("")
        self.stats_label.setStyleSheet("font-size: 14px; color: #6c757d;")
        stats_layout.addWidget(self.stats_label)

        layout.addLayout(stats_layout)

    def _create_practice_card(self, title: str, description: str, color: str, callback) -> QFrame:
        """创建练习卡片"""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: white;
                border: 2px solid {color};
                border-radius: 15px;
                padding: 20px;
                min-width: 280px;
                min-height: 160px;
            }}
            QFrame:hover {{
                background-color: {color}10;
                border-width: 3px;
            }}
        """)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.mousePressEvent = lambda event: callback()

        layout = QVBoxLayout(card)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {color}; margin-bottom: 10px;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        desc_label = QLabel(description)
        desc_label.setStyleSheet("font-size: 14px; color: #6c757d;")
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
