"""闪卡模式页面"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QMessageBox, QSpinBox,
    QStackedWidget, QProgressBar, QRadioButton, QGroupBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut

from src.services.storage_service import StorageService
from src.services.practice_engine import PracticeEngine, PracticeQuestion


class FlashcardPage(QWidget):
    """闪卡模式页面"""

    def __init__(self, storage: StorageService):
        super().__init__()
        self.storage = storage
        self.practice_engine = PracticeEngine(storage)
        self._current_question: PracticeQuestion = None
        self._is_flipped = False
        self._setup_ui()
        self._setup_shortcuts()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self.start_page = self._create_start_page()
        self.stack.addWidget(self.start_page)

        self.quiz_page = self._create_quiz_page()
        self.stack.addWidget(self.quiz_page)

        self.result_page = self._create_result_page()
        self.stack.addWidget(self.result_page)

    def _setup_shortcuts(self):
        """设置快捷键"""
        QShortcut(QKeySequence("Space"), self, self._flip_card)
        QShortcut(QKeySequence("Right"), self, self._mark_known)
        QShortcut(QKeySequence("Left"), self, self._mark_unknown)

    def _create_start_page(self) -> QWidget:
        """创建开始页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        title = QLabel("🃏 闪卡模式")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        desc = QLabel("正面显示单词，点击显示释义，快速复习、自测")
        desc.setStyleSheet("font-size: 14px; color: #666666;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc)

        hint_label = QLabel("快捷键: 空格键翻卡 | → 认识 | ← 不认识")
        hint_label.setStyleSheet("font-size: 13px; color: #999999;")
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint_label)

        mode_group = QGroupBox("练习模式")
        mode_group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                border: 1px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px;
            }
            QRadioButton {
                font-size: 13px;
            }
        """)
        mode_layout = QVBoxLayout(mode_group)
        mode_layout.setSpacing(5)

        self.radio_all = QRadioButton("所有单词")
        self.radio_all.setChecked(True)
        mode_layout.addWidget(self.radio_all)

        self.radio_error_prone = QRadioButton("易错单词优先")
        mode_layout.addWidget(self.radio_error_prone)

        layout.addWidget(mode_group)

        count_container = QWidget()
        count_layout = QHBoxLayout(count_container)
        count_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        count_layout.setContentsMargins(0, 0, 0, 0)

        count_label = QLabel("卡片数量:")
        count_label.setStyleSheet("font-size: 14px;")
        count_layout.addWidget(count_label)

        self.count_spin = QSpinBox()
        self.count_spin.setRange(5, 100)
        self.count_spin.setValue(20)
        self.count_spin.setStyleSheet("font-size: 14px; padding: 5px;")
        count_layout.addWidget(self.count_spin)

        layout.addWidget(count_container)

        self.btn_start = QPushButton("🚀 开始复习")
        self.btn_start.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                font-size: 16px;
                padding: 12px 30px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        """)
        self.btn_start.clicked.connect(self._start_practice)
        layout.addWidget(self.btn_start, alignment=Qt.AlignmentFlag.AlignCenter)

        self.stats_label = QLabel("")
        self.stats_label.setStyleSheet("font-size: 13px; color: #666666;")
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.stats_label)

        layout.addStretch()

        return page

    def _create_quiz_page(self) -> QWidget:
        """创建练习页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        top_container = QWidget()
        top_layout = QHBoxLayout(top_container)
        top_layout.setContentsMargins(0, 0, 0, 0)

        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                background-color: #ecf0f1;
                height: 8px;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: #9b59b6;
                border-radius: 4px;
            }
        """)
        top_layout.addWidget(self.progress_bar, 1)

        self.progress_label = QLabel("0 / 0")
        self.progress_label.setStyleSheet("font-size: 14px; margin-left: 15px; color: #666666;")
        top_layout.addWidget(self.progress_label)

        layout.addWidget(top_container)

        card_container = QFrame()
        card_container.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border-radius: 15px;
                padding: 20px;
            }
        """)
        card_container.setCursor(Qt.CursorShape.PointingHandCursor)
        card_container.mousePressEvent = self._on_card_click

        card_layout = QVBoxLayout(card_container)
        card_layout.setSpacing(15)
        card_layout.setContentsMargins(30, 30, 30, 30)

        self.card_type_label = QLabel("闪卡模式")
        self.card_type_label.setStyleSheet("font-size: 13px; color: #666666;")
        self.card_type_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.card_type_label)

        self.card_content_label = QLabel("单词")
        self.card_content_label.setStyleSheet("font-size: 32px; font-weight: bold; font-family: 'Microsoft YaHei', 'SimHei', sans-serif;")
        self.card_content_label.setWordWrap(True)
        self.card_content_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.card_content_label.setMinimumHeight(100)
        self.card_content_label.setMinimumWidth(400)
        card_layout.addWidget(self.card_content_label)

        self.phonetic_label = QLabel("")
        self.phonetic_label.setStyleSheet("font-size: 16px; color: #666666;")
        self.phonetic_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.phonetic_label)

        self.hint_label = QLabel("点击卡片或按空格键查看释义")
        self.hint_label.setStyleSheet("font-size: 13px; color: #999999;")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.hint_label)

        layout.addWidget(card_container, stretch=1)

        self.definition_container = QFrame()
        self.definition_container.setVisible(False)
        self.definition_container.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 10px;
                padding: 20px;
            }
        """)
        def_layout = QVBoxLayout(self.definition_container)
        def_layout.setSpacing(10)

        self.definition_label = QLabel("释义")
        self.definition_label.setStyleSheet("font-size: 18px;")
        self.definition_label.setWordWrap(True)
        self.definition_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        def_layout.addWidget(self.definition_label)

        self.example_label = QLabel("")
        self.example_label.setStyleSheet("font-size: 13px; color: #666666;")
        self.example_label.setWordWrap(True)
        self.example_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        def_layout.addWidget(self.example_label)

        layout.addWidget(self.definition_container)

        btn_container = QWidget()
        btn_layout = QHBoxLayout(btn_container)
        btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.setSpacing(20)

        self.btn_unknown = QPushButton("❌ 不认识")
        self.btn_unknown.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                font-size: 14px;
                padding: 12px 25px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        self.btn_unknown.clicked.connect(self._mark_unknown)
        self.btn_unknown.setEnabled(False)
        btn_layout.addWidget(self.btn_unknown)

        self.btn_known = QPushButton("✅ 认识")
        self.btn_known.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-size: 14px;
                padding: 12px 25px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.btn_known.clicked.connect(self._mark_known)
        self.btn_known.setEnabled(False)
        btn_layout.addWidget(self.btn_known)

        layout.addWidget(btn_container)
        layout.addSpacing(20)
        layout.addStretch()

        return page

    def _create_result_page(self) -> QWidget:
        """创建结果页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        self.result_title = QLabel("🎉 复习完成！")
        self.result_title.setStyleSheet("font-size: 24px; font-weight: bold;")
        self.result_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.result_title)

        self.result_stats = QLabel("")
        self.result_stats.setStyleSheet("font-size: 16px;")
        self.result_stats.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.result_stats)

        btn_again = QPushButton("再来一轮")
        btn_again.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                font-size: 14px;
                padding: 12px 30px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        """)
        btn_again.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        layout.addWidget(btn_again, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addStretch()

        return page

    def refresh(self):
        """刷新页面"""
        from src.services.word_manager import WordManager
        word_manager = WordManager(self.storage)
        word_count = word_manager.get_word_count()
        history = self.practice_engine.get_history("flashcard", limit=5)

        if word_count == 0:
            self.stats_label.setText("暂无单词，请先添加一些单词")
            self.btn_start.setEnabled(False)
        else:
            total_reviews = len(history)
            avg_accuracy = sum(s.accuracy for s in history) / len(history) * 100 if history else 0
            self.stats_label.setText(f"共 {word_count} 个单词 | 最近 {total_reviews} 次复习平均掌握率: {avg_accuracy:.0f}%")
            self.btn_start.setEnabled(True)

    def _start_practice(self):
        """开始练习"""
        count = self.count_spin.value()
        mode = "all" if self.radio_all.isChecked() else "error_prone"

        try:
            session = self.practice_engine.start_session("flashcard", count, mode)
        except ValueError as e:
            QMessageBox.warning(self, "提示", str(e))
            return

        if self.practice_engine.get_remaining_count() == 0:
            QMessageBox.warning(self, "提示", "没有可复习的单词")
            return

        self.progress_bar.setMaximum(count)
        self.progress_bar.setValue(0)
        self._answered_count = 0
        self._total_count = count

        self.stack.setCurrentIndex(1)
        self._show_question()

    def _show_question(self):
        """显示卡片"""
        self._current_question = self.practice_engine.get_next_question()

        if not self._current_question:
            self._show_result()
            return

        self._is_flipped = False
        self.definition_container.setVisible(False)
        self.btn_known.setEnabled(False)
        self.btn_unknown.setEnabled(False)
        self.hint_label.setVisible(True)

        self.card_content_label.setText(self._current_question.question_text)
        self.card_content_label.setStyleSheet("font-size: 32px; font-weight: bold;")

        if self._current_question.word.phonetic:
            self.phonetic_label.setText(self._current_question.word.phonetic)
            self.phonetic_label.setVisible(True)
        else:
            self.phonetic_label.setVisible(False)

        self.definition_label.setText(self._current_question.correct_answer)

        if self._current_question.word.example:
            self.example_label.setText(f"例句: {self._current_question.word.example}")
        else:
            self.example_label.setText("")

        self.progress_label.setText(f"{self._answered_count + 1} / {self._total_count}")

    def _on_card_click(self, event):
        """卡片点击事件"""
        self._flip_card()

    def _flip_card(self):
        """翻转卡片"""
        if not self._current_question:
            return

        self._is_flipped = not self._is_flipped

        if self._is_flipped:
            self.card_content_label.setStyleSheet("font-size: 22px; font-weight: bold; color: #9b59b6;")
            self.definition_container.setVisible(True)
            self.hint_label.setVisible(False)
            self.btn_known.setEnabled(True)
            self.btn_unknown.setEnabled(True)
        else:
            self.card_content_label.setStyleSheet("font-size: 32px; font-weight: bold;")
            self.definition_container.setVisible(False)
            self.hint_label.setVisible(True)
            self.btn_known.setEnabled(False)
            self.btn_unknown.setEnabled(False)

    def _mark_known(self):
        """标记为认识"""
        if not self._current_question or not self._is_flipped:
            return

        result = self.practice_engine.submit_answer(
            self._current_question,
            "known",
            0
        )

        self._answered_count += 1
        self.progress_bar.setValue(self._answered_count)
        self._show_question()

    def _mark_unknown(self):
        """标记为不认识"""
        if not self._current_question or not self._is_flipped:
            return

        result = self.practice_engine.submit_answer(
            self._current_question,
            "unknown",
            0
        )

        self._answered_count += 1
        self.progress_bar.setValue(self._answered_count)
        self._show_question()

    def _show_result(self):
        """显示结果"""
        session = self.practice_engine.end_session()

        if session:
            accuracy = session.accuracy * 100
            unknown_count = session.total_questions - session.correct_count
            self.result_stats.setText(
                f"认识: {session.correct_count} 个 | 不认识: {unknown_count} 个\n"
                f"掌握率: {accuracy:.0f}%"
            )

        self.stack.setCurrentIndex(2)
