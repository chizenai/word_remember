"""填空练习页面"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QMessageBox, QSpinBox,
    QStackedWidget, QProgressBar, QRadioButton, QGroupBox, QLineEdit
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut

from src.services.storage_service import StorageService
from src.services.practice_engine import PracticeEngine, PracticeQuestion


class FillBlankPage(QWidget):
    """填空练习页面"""

    def __init__(self, storage: StorageService):
        super().__init__()
        self.storage = storage
        self.practice_engine = PracticeEngine(storage)
        self._current_question: PracticeQuestion = None
        self._start_time = None
        self._timer = QTimer()
        self._timer.timeout.connect(self._update_timer)
        self._elapsed_ms = 0
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self.start_page = self._create_start_page()
        self.stack.addWidget(self.start_page)

        self.quiz_page = self._create_quiz_page()
        self.stack.addWidget(self.quiz_page)

        self.result_page = self._create_result_page()
        self.stack.addWidget(self.result_page)

        self._setup_shortcuts()

    def _setup_shortcuts(self):
        """设置快捷键"""
        QShortcut(QKeySequence("Return"), self, self._submit_answer)
        QShortcut(QKeySequence("Enter"), self, self._submit_answer)
        QShortcut(QKeySequence("Ctrl+H"), self, self._show_hint)

    def _create_start_page(self) -> QWidget:
        """创建开始页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("📝 填空练习")
        title.setStyleSheet("font-size: 28px; font-weight: bold; margin-bottom: 20px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        desc = QLabel("给出例句，填写缺失单词，提升应用能力")
        desc.setStyleSheet("font-size: 16px; color: #6c757d; margin-bottom: 30px;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc)

        hint_label = QLabel("快捷键: Enter提交答案 | Ctrl+H显示提示")
        hint_label.setStyleSheet("font-size: 14px; color: #6c757d; margin-bottom: 20px;")
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint_label)

        mode_group = QGroupBox("练习模式")
        mode_layout = QVBoxLayout(mode_group)

        self.radio_all = QRadioButton("所有单词")
        self.radio_all.setChecked(True)
        mode_layout.addWidget(self.radio_all)

        self.radio_error_prone = QRadioButton("易错单词优先")
        mode_layout.addWidget(self.radio_error_prone)

        mode_group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                margin: 20px 0;
                padding: 15px;
                border: 1px solid #dee2e6;
                border-radius: 8px;
            }
            QRadioButton {
                font-size: 14px;
                margin: 5px 0;
            }
        """)
        layout.addWidget(mode_group)

        count_layout = QHBoxLayout()
        count_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        count_label = QLabel("题目数量:")
        count_label.setStyleSheet("font-size: 16px;")
        count_layout.addWidget(count_label)

        self.count_spin = QSpinBox()
        self.count_spin.setRange(5, 50)
        self.count_spin.setValue(10)
        self.count_spin.setStyleSheet("font-size: 16px; padding: 5px;")
        count_layout.addWidget(self.count_spin)
        layout.addLayout(count_layout)

        self.btn_start = QPushButton("🚀 开始练习")
        self.btn_start.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-size: 18px;
                padding: 15px 40px;
                border-radius: 8px;
                border: none;
                margin-top: 20px;
            }
            QPushButton:hover {
                background-color: #219a52;
            }
        """)
        self.btn_start.clicked.connect(self._start_practice)
        layout.addWidget(self.btn_start, alignment=Qt.AlignmentFlag.AlignCenter)

        self.stats_label = QLabel()
        self.stats_label.setStyleSheet("font-size: 14px; color: #6c757d; margin-top: 30px;")
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.stats_label)

        return page

    def _create_quiz_page(self) -> QWidget:
        """创建练习页面"""
        page = QWidget()
        layout = QVBoxLayout(page)

        top_layout = QHBoxLayout()
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                background-color: #ecf0f1;
                height: 8px;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: #27ae60;
                border-radius: 4px;
            }
        """)
        top_layout.addWidget(self.progress_bar)

        self.timer_label = QLabel("⏱ 00:00")
        self.timer_label.setStyleSheet("font-size: 16px; margin-left: 20px;")
        top_layout.addWidget(self.timer_label)
        layout.addLayout(top_layout)

        self.question_frame = QFrame()
        self.question_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border-radius: 10px;
                padding: 30px;
            }
        """)
        q_layout = QVBoxLayout(self.question_frame)

        self.type_label = QLabel("填空练习")
        self.type_label.setStyleSheet("font-size: 14px; color: #6c757d; margin-bottom: 15px;")
        self.type_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        q_layout.addWidget(self.type_label)

        self.question_label = QLabel("例句")
        self.question_label.setStyleSheet("font-size: 22px; margin-bottom: 20px; font-family: 'Microsoft YaHei', 'SimHei', sans-serif;")
        self.question_label.setWordWrap(True)
        self.question_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.question_label.setMinimumWidth(400)
        self.question_label.setMinimumHeight(80)
        q_layout.addWidget(self.question_label)

        self.definition_label = QLabel("")
        self.definition_label.setStyleSheet("font-size: 16px; color: #6c757d; margin-bottom: 20px;")
        self.definition_label.setWordWrap(True)
        self.definition_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        q_layout.addWidget(self.definition_label)

        self.hint_label = QLabel("")
        self.hint_label.setStyleSheet("font-size: 14px; color: #e67e22; margin-bottom: 15px;")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setVisible(False)
        q_layout.addWidget(self.hint_label)

        input_layout = QHBoxLayout()
        input_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.answer_input = QLineEdit()
        self.answer_input.setStyleSheet("""
            QLineEdit {
                font-size: 20px;
                padding: 12px;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                min-width: 300px;
            }
            QLineEdit:focus {
                border-color: #27ae60;
            }
        """)
        self.answer_input.setPlaceholderText("请填写缺失的单词...")
        input_layout.addWidget(self.answer_input)

        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_hint = QPushButton("💡 提示 (Ctrl+H)")
        self.btn_hint.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                font-size: 14px;
                padding: 10px 20px;
                border-radius: 8px;
                border: none;
                margin-right: 10px;
            }
            QPushButton:hover {
                background-color: #e67e22;
            }
        """)
        self.btn_hint.clicked.connect(self._show_hint)
        btn_layout.addWidget(self.btn_hint)

        self.btn_submit = QPushButton("提交 (Enter)")
        self.btn_submit.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-size: 16px;
                padding: 10px 25px;
                border-radius: 8px;
                border: none;
            }
            QPushButton:hover {
                background-color: #219a52;
            }
        """)
        self.btn_submit.clicked.connect(self._submit_answer)
        btn_layout.addWidget(self.btn_submit)

        q_layout.addLayout(input_layout)
        q_layout.addLayout(btn_layout)

        layout.addWidget(self.question_frame)

        self.feedback_frame = QFrame()
        self.feedback_frame.setVisible(False)
        f_layout = QVBoxLayout(self.feedback_frame)

        self.feedback_label = QLabel()
        self.feedback_label.setStyleSheet("font-size: 18px; margin: 10px 0;")
        self.feedback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f_layout.addWidget(self.feedback_label)

        self.complete_sentence_label = QLabel()
        self.complete_sentence_label.setStyleSheet("font-size: 16px; color: #2c3e50; margin-top: 10px;")
        self.complete_sentence_label.setWordWrap(True)
        self.complete_sentence_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f_layout.addWidget(self.complete_sentence_label)

        self.phonetic_label = QLabel()
        self.phonetic_label.setStyleSheet("font-size: 14px; color: #6c757d; margin-top: 10px;")
        self.phonetic_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f_layout.addWidget(self.phonetic_label)

        self.btn_next = QPushButton("下一题 →")
        self.btn_next.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-size: 16px;
                padding: 10px 30px;
                border-radius: 5px;
                border: none;
                margin-top: 15px;
            }
        """)
        self.btn_next.clicked.connect(self._next_question)
        f_layout.addWidget(self.btn_next, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self.feedback_frame)
        layout.addStretch()

        return page

    def _create_result_page(self) -> QWidget:
        """创建结果页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.result_title = QLabel("🎉 练习完成！")
        self.result_title.setStyleSheet("font-size: 28px; font-weight: bold; margin-bottom: 20px;")
        self.result_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.result_title)

        self.result_stats = QLabel()
        self.result_stats.setStyleSheet("font-size: 18px; margin-bottom: 30px;")
        self.result_stats.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.result_stats)

        btn_again = QPushButton("再来一轮")
        btn_again.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-size: 16px;
                padding: 12px 30px;
                border-radius: 5px;
                border: none;
            }
        """)
        btn_again.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        layout.addWidget(btn_again, alignment=Qt.AlignmentFlag.AlignCenter)

        return page

    def refresh(self):
        """刷新页面"""
        from src.services.word_manager import WordManager
        word_manager = WordManager(self.storage)
        word_count = word_manager.get_word_count()
        history = self.practice_engine.get_history("fill_blank", limit=5)

        if word_count == 0:
            self.stats_label.setText("暂无单词，请先添加一些单词")
            self.btn_start.setEnabled(False)
        else:
            total_reviews = len(history)
            avg_accuracy = sum(s.accuracy for s in history) / len(history) * 100 if history else 0
            self.stats_label.setText(f"共 {word_count} 个单词 | 最近 {total_reviews} 次练习平均正确率: {avg_accuracy:.0f}%")
            self.btn_start.setEnabled(True)

    def _start_practice(self):
        """开始练习"""
        count = self.count_spin.value()
        mode = "all" if self.radio_all.isChecked() else "error_prone"

        try:
            session = self.practice_engine.start_session("fill_blank", count, mode)
        except ValueError as e:
            QMessageBox.warning(self, "提示", str(e))
            return

        if self.practice_engine.get_remaining_count() == 0:
            QMessageBox.warning(self, "提示", "没有可练习的单词")
            return

        self.progress_bar.setMaximum(count)
        self.progress_bar.setValue(0)
        self._answered_count = 0
        self._elapsed_ms = 0
        self._hint_used = 0

        self.stack.setCurrentIndex(1)
        self._show_question()

    def _show_question(self):
        """显示题目"""
        self._current_question = self.practice_engine.get_next_question()

        if not self._current_question:
            self._show_result()
            return

        self.feedback_frame.setVisible(False)
        self.hint_label.setVisible(False)
        self.answer_input.clear()
        self.answer_input.setEnabled(True)
        self.answer_input.setFocus()
        self.btn_submit.setEnabled(True)
        self._hint_used = 0

        self.question_label.setText(self._current_question.question_text)
        self.definition_label.setText(f"单词释义: {self._current_question.word.definition}")

        self._start_time = self._timer.start(1000)
        self._elapsed_ms = 0

    def _show_hint(self):
        """显示提示"""
        if not self._current_question or not self.answer_input.isEnabled():
            return

        self._hint_used += 1
        correct_answer = self._current_question.correct_answer

        if self._hint_used == 1:
            hint_text = f"提示: 首字母是 '{correct_answer[0].upper()}'"
        elif self._hint_used == 2:
            hint_text = f"提示: 共 {len(correct_answer)} 个字母"
        elif self._hint_used == 3:
            hint_text = f"提示: {correct_answer[:2]}{'_' * (len(correct_answer) - 2)}"
        else:
            hint_text = f"提示: {correct_answer[:-2]}{'__'}" if len(correct_answer) > 2 else f"提示: {correct_answer}"

        self.hint_label.setText(hint_text)
        self.hint_label.setVisible(True)

    def _submit_answer(self):
        """提交答案"""
        if not self._current_question or not self.answer_input.isEnabled():
            return

        user_answer = self.answer_input.text().strip()
        if not user_answer:
            QMessageBox.information(self, "提示", "请填写答案")
            return

        self._timer.stop()
        time_spent = self._elapsed_ms

        result = self.practice_engine.submit_answer(
            self._current_question,
            user_answer,
            time_spent
        )

        self._answered_count += 1
        self.progress_bar.setValue(self._answered_count)

        self.answer_input.setEnabled(False)
        self.btn_submit.setEnabled(False)

        if result.is_correct:
            self.feedback_label.setText("✅ 正确！")
            self.feedback_label.setStyleSheet("font-size: 18px; color: #28a745; margin: 10px 0;")
        else:
            self.feedback_label.setText(f"❌ 错误！正确答案: {result.correct_answer}")
            self.feedback_label.setStyleSheet("font-size: 18px; color: #dc3545; margin: 10px 0;")

        if self._current_question.word.example:
            import re
            example = self._current_question.word.example
            word_lower = self._current_question.correct_answer.lower()
            pattern = re.compile(r'\b' + re.escape(self._current_question.correct_answer) + r'\b', re.IGNORECASE)

            def highlight_word(match):
                return f'<span style="color: #27ae60; font-weight: bold;">{match.group()}</span>'

            highlighted = pattern.sub(highlight_word, example)
            self.complete_sentence_label.setText(f"完整句子: {highlighted}")
            self.complete_sentence_label.setTextFormat(Qt.TextFormat.RichText)
        else:
            self.complete_sentence_label.setText("")

        if self._current_question.word.phonetic:
            self.phonetic_label.setText(f"音标: {self._current_question.word.phonetic}")
        else:
            self.phonetic_label.setText("")

        self.feedback_frame.setVisible(True)

    def _update_timer(self):
        """更新计时器"""
        self._elapsed_ms += 1000
        seconds = self._elapsed_ms // 1000
        minutes = seconds // 60
        seconds = seconds % 60
        self.timer_label.setText(f"⏱ {minutes:02d}:{seconds:02d}")

    def _next_question(self):
        """下一题"""
        self._show_question()

    def _show_result(self):
        """显示结果"""
        self._timer.stop()
        session = self.practice_engine.end_session()

        if session:
            accuracy = session.accuracy * 100
            self.result_stats.setText(
                f"答对 {session.correct_count} / {session.total_questions} 题\n"
                f"正确率: {accuracy:.0f}%"
            )

        self.stack.setCurrentIndex(2)
