"""听力练习页面"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QMessageBox, QSpinBox,
    QStackedWidget, QProgressBar, QRadioButton, QGroupBox, QLineEdit, QButtonGroup
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut

from src.services.storage_service import StorageService
from src.services.practice_engine import PracticeEngine, PracticeQuestion
from src.services.tts_service import TTSService, get_tts_service


class ListeningPage(QWidget):
    """听力练习页面"""

    def __init__(self, storage: StorageService):
        super().__init__()
        self.storage = storage
        self.practice_engine = PracticeEngine(storage)
        self.tts_service: TTSService = get_tts_service()
        self._current_question: PracticeQuestion = None
        self._timer = QTimer()
        self._timer.timeout.connect(self._update_timer)
        self._elapsed_ms = 0
        self._input_mode = "choice"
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
        QShortcut(QKeySequence("Space"), self, self._play_pronunciation)
        QShortcut(QKeySequence("Return"), self, self._submit_answer)
        QShortcut(QKeySequence("Enter"), self, self._submit_answer)
        QShortcut(QKeySequence("1"), self, lambda: self._select_option(0))
        QShortcut(QKeySequence("2"), self, lambda: self._select_option(1))
        QShortcut(QKeySequence("3"), self, lambda: self._select_option(2))
        QShortcut(QKeySequence("4"), self, lambda: self._select_option(3))

    def _create_start_page(self) -> QWidget:
        """创建开始页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        title = QLabel("🎧 听力练习")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        desc = QLabel("播放发音，选择或输入单词，提升听力和发音")
        desc.setStyleSheet("font-size: 14px; color: #666666;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc)

        hint_label = QLabel("快捷键: 空格键播放发音 | 数字键1-4选择选项 | Enter提交")
        hint_label.setStyleSheet("font-size: 13px; color: #999999;")
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint_label)

        input_mode_group = QGroupBox("答题模式")
        input_mode_group.setStyleSheet("""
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
        input_mode_layout = QVBoxLayout(input_mode_group)
        input_mode_layout.setSpacing(5)

        self.radio_choice = QRadioButton("选择题模式")
        self.radio_choice.setChecked(True)
        self.radio_choice.toggled.connect(self._on_input_mode_changed)
        input_mode_layout.addWidget(self.radio_choice)

        self.radio_input = QRadioButton("输入拼写模式")
        self.radio_input.toggled.connect(self._on_input_mode_changed)
        input_mode_layout.addWidget(self.radio_input)

        layout.addWidget(input_mode_group)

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

        count_label = QLabel("题目数量:")
        count_label.setStyleSheet("font-size: 14px;")
        count_layout.addWidget(count_label)

        self.count_spin = QSpinBox()
        self.count_spin.setRange(5, 50)
        self.count_spin.setValue(10)
        self.count_spin.setStyleSheet("font-size: 14px; padding: 5px;")
        count_layout.addWidget(self.count_spin)

        layout.addWidget(count_container)

        self.btn_start = QPushButton("🚀 开始练习")
        self.btn_start.setStyleSheet("""
            QPushButton {
                background-color: #e67e22;
                color: white;
                font-size: 16px;
                padding: 12px 30px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover {
                background-color: #d35400;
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

    def _on_input_mode_changed(self):
        """输入模式改变"""
        if self.radio_choice.isChecked():
            self._input_mode = "choice"
        else:
            self._input_mode = "input"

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
                background-color: #e67e22;
                border-radius: 4px;
            }
        """)
        top_layout.addWidget(self.progress_bar, 1)

        self.timer_label = QLabel("⏱ 00:00")
        self.timer_label.setStyleSheet("font-size: 14px; margin-left: 15px;")
        top_layout.addWidget(self.timer_label)

        layout.addWidget(top_container)

        question_container = QFrame()
        question_container.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border-radius: 10px;
                padding: 20px;
            }
        """)
        q_layout = QVBoxLayout(question_container)
        q_layout.setSpacing(15)
        q_layout.setContentsMargins(30, 30, 30, 30)

        self.type_label = QLabel("听力练习")
        self.type_label.setStyleSheet("font-size: 13px; color: #666666;")
        self.type_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        q_layout.addWidget(self.type_label)

        self.play_btn = QPushButton("🔊 播放发音 (空格键)")
        self.play_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                font-size: 16px;
                padding: 15px 30px;
                border-radius: 10px;
                border: none;
                margin-bottom: 10px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.play_btn.clicked.connect(self._play_pronunciation)
        q_layout.addWidget(self.play_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.question_label = QLabel("请听发音并选择正确的单词")
        self.question_label.setStyleSheet("font-size: 14px; color: #666666;")
        self.question_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        q_layout.addWidget(self.question_label)

        self.options_container = QWidget()
        options_layout = QVBoxLayout(self.options_container)
        options_layout.setSpacing(10)
        options_layout.setContentsMargins(0, 0, 0, 0)

        self.option_buttons = []
        for i in range(4):
            btn = QPushButton()
            btn.setStyleSheet("""
                QPushButton {
                    background-color: white;
                    border: 2px solid #dee2e6;
                    border-radius: 8px;
                    padding: 15px;
                    font-size: 18px;
                    color: #333333;
                    text-align: left;
                    margin: 5px 0;
                }
                QPushButton:hover {
                    border-color: #e67e22;
                    background-color: #fff5eb;
                }
            """)
            btn.clicked.connect(lambda checked, idx=i: self._select_option(idx))
            options_layout.addWidget(btn)
            self.option_buttons.append(btn)

        q_layout.addWidget(self.options_container)

        self.input_container = QWidget()
        input_layout = QHBoxLayout(self.input_container)
        input_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        input_layout.setContentsMargins(0, 0, 0, 0)

        self.answer_input = QLineEdit()
        self.answer_input.setStyleSheet("""
            QLineEdit {
                font-size: 18px;
                padding: 10px;
                border: 2px solid #cccccc;
                border-radius: 5px;
                min-width: 250px;
            }
            QLineEdit:focus {
                border-color: #e67e22;
            }
        """)
        self.answer_input.setPlaceholderText("请输入单词...")
        input_layout.addWidget(self.answer_input)

        q_layout.addWidget(self.input_container)

        self.btn_submit = QPushButton("提交答案 (Enter)")
        self.btn_submit.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-size: 14px;
                padding: 10px 25px;
                border-radius: 5px;
                border: none;
                margin-top: 10px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.btn_submit.clicked.connect(self._submit_answer)
        q_layout.addWidget(self.btn_submit, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(question_container)

        self.feedback_container = QFrame()
        self.feedback_container.setVisible(False)
        self.feedback_container.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 10px;
                padding: 20px;
            }
        """)
        f_layout = QVBoxLayout(self.feedback_container)
        f_layout.setSpacing(10)

        self.feedback_label = QLabel("")
        self.feedback_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.feedback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f_layout.addWidget(self.feedback_label)

        self.word_info_label = QLabel("")
        self.word_info_label.setStyleSheet("font-size: 13px; color: #666666;")
        self.word_info_label.setWordWrap(True)
        self.word_info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f_layout.addWidget(self.word_info_label)

        self.btn_next = QPushButton("下一题 →")
        self.btn_next.setStyleSheet("""
            QPushButton {
                background-color: #e67e22;
                color: white;
                font-size: 14px;
                padding: 10px 25px;
                border-radius: 5px;
                border: none;
                margin-top: 10px;
            }
            QPushButton:hover {
                background-color: #d35400;
            }
        """)
        self.btn_next.clicked.connect(self._next_question)
        f_layout.addWidget(self.btn_next, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self.feedback_container)
        layout.addStretch()

        return page

    def _create_result_page(self) -> QWidget:
        """创建结果页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        self.result_title = QLabel("🎉 练习完成！")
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
                background-color: #e67e22;
                color: white;
                font-size: 14px;
                padding: 12px 30px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover {
                background-color: #d35400;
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
        history = self.practice_engine.get_history("listening", limit=5)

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
            session = self.practice_engine.start_session("listening", count, mode)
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
        self._selected_option = None

        self.stack.setCurrentIndex(1)
        self._show_question()

    def _show_question(self):
        """显示题目"""
        self._current_question = self.practice_engine.get_next_question()

        if not self._current_question:
            self._show_result()
            return

        self.feedback_container.setVisible(False)
        self._selected_option = None

        self.answer_input.clear()
        self.answer_input.setEnabled(True)
        self.btn_submit.setEnabled(True)

        if self._input_mode == "choice":
            self.options_container.setVisible(True)
            self.input_container.setVisible(False)
            
            options = []
            if self._current_question and hasattr(self._current_question, 'options'):
                raw_options = self._current_question.options
                if raw_options:
                    options = [
                        opt for opt in raw_options 
                        if opt and hasattr(opt, 'spelling') and opt.spelling and opt.spelling.strip()
                    ]
            
            if not options and self._current_question and hasattr(self._current_question, 'word'):
                word = self._current_question.word
                if word and hasattr(word, 'spelling') and word.spelling and word.spelling.strip():
                    options = [word]
            
            for i, btn in enumerate(self.option_buttons):
                if i < len(options):
                    word = options[i]
                    display_text = word.spelling.strip() if hasattr(word, 'spelling') else f"选项 {i+1}"
                    btn.setText(display_text)
                    btn.setVisible(True)
                    btn.setEnabled(True)
                    btn.setStyleSheet("""
                        QPushButton {
                            background-color: white;
                            border: 2px solid #dee2e6;
                            border-radius: 8px;
                            padding: 15px;
                            font-size: 18px;
                            color: #333333;
                            text-align: left;
                            margin: 5px 0;
                        }
                        QPushButton:hover {
                            border-color: #e67e22;
                            background-color: #fff5eb;
                        }
                    """)
                else:
                    btn.setVisible(False)
        else:
            self.options_container.setVisible(False)
            self.input_container.setVisible(True)
            self.answer_input.setFocus()

        self._timer.start(1000)
        self._elapsed_ms = 0

        QTimer.singleShot(100, self._play_pronunciation)

    def _play_pronunciation(self):
        """播放发音"""
        if not self._current_question:
            return
        
        if not hasattr(self._current_question, 'word') or not self._current_question.word:
            return
        
        word = self._current_question.word
        if hasattr(word, 'spelling') and word.spelling and word.spelling.strip():
            self.tts_service.speak(word.spelling.strip(), "en")

    def _select_option(self, idx: int):
        """选择选项"""
        if self._input_mode != "choice":
            return
        if not self._current_question or not self.option_buttons[idx].isEnabled():
            return
        
        options = []
        if hasattr(self._current_question, 'options') and self._current_question.options:
            options = [
                opt for opt in self._current_question.options 
                if opt and hasattr(opt, 'spelling') and opt.spelling and opt.spelling.strip()
            ]
        
        if not options:
            if hasattr(self._current_question, 'word') and self._current_question.word:
                word = self._current_question.word
                if hasattr(word, 'spelling') and word.spelling and word.spelling.strip():
                    options = [word]
        
        if not options or idx >= len(options):
            return
        
        selected_word = options[idx]
        self._selected_option = idx
        
        self._timer.stop()
        time_spent = self._elapsed_ms
        
        selected_spelling = selected_word.spelling.strip() if hasattr(selected_word, 'spelling') else ""
        
        result = self.practice_engine.submit_answer(
            self._current_question,
            selected_spelling,
            time_spent
        )
        
        self._answered_count += 1
        self.progress_bar.setValue(self._answered_count)
        
        for btn in self.option_buttons:
            btn.setEnabled(False)
        
        correct_word = None
        if hasattr(self._current_question, 'word') and self._current_question.word:
            correct_word = self._current_question.word
        
        for i, btn in enumerate(self.option_buttons):
            if i >= len(options):
                continue
            
            word = options[i]
            if correct_word and hasattr(word, 'id') and hasattr(correct_word, 'id') and word.id == correct_word.id:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #d4edda;
                        border: 2px solid #28a745;
                        border-radius: 8px;
                        padding: 15px;
                        font-size: 18px;
                        color: #333333;
                        text-align: left;
                        margin: 5px 0;
                    }
                """)
            elif i == self._selected_option and not result.is_correct:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #f8d7da;
                        border: 2px solid #dc3545;
                        border-radius: 8px;
                        padding: 15px;
                        font-size: 18px;
                        color: #333333;
                        text-align: left;
                        margin: 5px 0;
                    }
                """)
        
        self.btn_submit.setEnabled(False)
        
        if result.is_correct:
            self.feedback_label.setText("✅ 正确！")
            self.feedback_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #28a745;")
        else:
            self.feedback_label.setText(f"❌ 错误！正确答案: {result.correct_answer}")
            self.feedback_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #dc3545;")
        
        word_info = f"释义: {self._current_question.word.definition}"
        if self._current_question.word.phonetic:
            word_info += f" | 音标: {self._current_question.word.phonetic}"
        self.word_info_label.setText(word_info)
        
        self.feedback_container.setVisible(True)

    def _submit_answer(self):
        """提交答案（仅用于输入模式）"""
        if not self._current_question:
            return
        
        if self._input_mode != "input":
            return
        
        user_answer = self.answer_input.text().strip()
        if not user_answer:
            QMessageBox.information(self, "提示", "请输入单词")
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
            self.feedback_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #28a745;")
        else:
            self.feedback_label.setText(f"❌ 错误！正确答案: {result.correct_answer}")
            self.feedback_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #dc3545;")
        
        word_info = f"释义: {self._current_question.word.definition}"
        if self._current_question.word.phonetic:
            word_info += f" | 音标: {self._current_question.word.phonetic}"
        self.word_info_label.setText(word_info)
        
        self.feedback_container.setVisible(True)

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
