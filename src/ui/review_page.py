"""复习页面"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QMessageBox, QSpinBox,
    QStackedWidget, QProgressBar
)
from PyQt6.QtCore import Qt

from src.services.storage_service import StorageService
from src.services.review_engine import ReviewEngine
from src.services.confusable_linker import ConfusableLinker
from src.models.review import ReviewQuestion


class ReviewPage(QWidget):
    """复习页面"""
    
    def __init__(self, storage: StorageService):
        super().__init__()
        self.storage = storage
        self.review_engine = ReviewEngine(storage)
        self.linker = ConfusableLinker(storage)
        self._current_question: ReviewQuestion = None
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        
        # 页面堆栈
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)
        
        # 开始页面
        self.start_page = self._create_start_page()
        self.stack.addWidget(self.start_page)
        self._review_mode = "confusable"  # 默认近形词模式
        
        # 复习页面
        self.quiz_page = self._create_quiz_page()
        self.stack.addWidget(self.quiz_page)
        
        # 结果页面
        self.result_page = self._create_result_page()
        self.stack.addWidget(self.result_page)
    
    def _create_start_page(self) -> QWidget:
        """创建开始页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        title = QLabel("📝 单词复习")
        title.setStyleSheet("font-size: 28px; font-weight: bold; margin-bottom: 20px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        desc = QLabel("通过选择题形式，强化单词记忆")
        desc.setStyleSheet("font-size: 16px; color: #6c757d; margin-bottom: 30px;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc)
        
        # 复习模式选择
        from PyQt6.QtWidgets import QGroupBox, QRadioButton
        mode_group = QGroupBox("复习模式")
        mode_layout = QVBoxLayout(mode_group)
        
        self.radio_confusable = QRadioButton("近形词专项（易混淆单词）")
        self.radio_confusable.setChecked(True)
        self.radio_confusable.toggled.connect(self._on_mode_changed)
        mode_layout.addWidget(self.radio_confusable)
        
        self.radio_all = QRadioButton("所有单词（全面复习）")
        self.radio_all.toggled.connect(self._on_mode_changed)
        mode_layout.addWidget(self.radio_all)
        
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
        
        # 题目数量选择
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
        
        # 开始按钮
        self.btn_start = QPushButton("🚀 开始复习")
        self.btn_start.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                font-size: 18px;
                padding: 15px 40px;
                border-radius: 8px;
                border: none;
                margin-top: 20px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.btn_start.clicked.connect(self._start_review)
        layout.addWidget(self.btn_start, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # 统计信息
        self.stats_label = QLabel()
        self.stats_label.setStyleSheet("font-size: 14px; color: #6c757d; margin-top: 30px;")
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.stats_label)
        
        return page
    
    def _create_quiz_page(self) -> QWidget:
        """创建复习页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                background-color: #ecf0f1;
                height: 8px;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: #3498db;
                border-radius: 4px;
            }
        """)
        layout.addWidget(self.progress_bar)
        
        # 题目区域
        self.question_frame = QFrame()
        self.question_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border-radius: 10px;
                padding: 30px;
            }
        """)
        q_layout = QVBoxLayout(self.question_frame)
        
        self.question_label = QLabel("题目")
        self.question_label.setStyleSheet("font-size: 20px; margin-bottom: 20px; font-family: 'Microsoft YaHei', 'SimHei', sans-serif; min-height: 80px;")
        self.question_label.setWordWrap(True)
        self.question_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.question_label.setMinimumWidth(400)
        q_layout.addWidget(self.question_label)
        
        # 选项按钮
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
                    text-align: left;
                    margin: 5px 0;
                }
                QPushButton:hover {
                    border-color: #3498db;
                    background-color: #f0f7ff;
                }
            """)
            btn.clicked.connect(lambda checked, idx=i: self._select_option(idx))
            q_layout.addWidget(btn)
            self.option_buttons.append(btn)
        
        layout.addWidget(self.question_frame)
        
        # 反馈区域
        self.feedback_frame = QFrame()
        self.feedback_frame.setVisible(False)
        f_layout = QVBoxLayout(self.feedback_frame)
        
        self.feedback_label = QLabel()
        self.feedback_label.setStyleSheet("font-size: 18px; margin: 10px 0;")
        self.feedback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f_layout.addWidget(self.feedback_label)
        
        self.btn_next = QPushButton("下一题 →")
        self.btn_next.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                font-size: 16px;
                padding: 10px 30px;
                border-radius: 5px;
                border: none;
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
        
        self.result_title = QLabel("🎉 复习完成！")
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
                background-color: #3498db;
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
    
    def _on_mode_changed(self):
        """复习模式改变时的处理"""
        if self.radio_confusable.isChecked():
            self._review_mode = "confusable"
        else:
            self._review_mode = "all"
        self.refresh()
    
    def refresh(self):
        """刷新页面"""
        if self._review_mode == "confusable":
            # 近形词模式：显示近形词组数量
            group_count = self.linker.get_group_count()
            history = self.review_engine.get_history(limit=5)
            
            if group_count == 0:
                self.stats_label.setText("暂无近形词组，请先创建一些近形词组")
                self.btn_start.setEnabled(False)
            else:
                total_reviews = len(history)
                avg_accuracy = sum(s.accuracy for s in history) / len(history) * 100 if history else 0
                self.stats_label.setText(f"共 {group_count} 个近形词组 | 最近 {total_reviews} 次复习平均正确率: {avg_accuracy:.0f}%")
                self.btn_start.setEnabled(True)
        else:
            # 所有单词模式：显示单词总数
            from src.services.word_manager import WordManager
            word_manager = WordManager(self.storage)
            word_count = word_manager.get_word_count()
            history = self.review_engine.get_history(limit=5)
            
            if word_count == 0:
                self.stats_label.setText("暂无单词，请先添加一些单词")
                self.btn_start.setEnabled(False)
            else:
                total_reviews = len(history)
                avg_accuracy = sum(s.accuracy for s in history) / len(history) * 100 if history else 0
                self.stats_label.setText(f"共 {word_count} 个单词 | 最近 {total_reviews} 次复习平均正确率: {avg_accuracy:.0f}%")
                self.btn_start.setEnabled(True)
    
    def _start_review(self):
        """开始复习"""
        count = self.count_spin.value()
        session = self.review_engine.start_session(count, self._review_mode)
        
        if self.review_engine.get_remaining_count() == 0:
            if self._review_mode == "confusable":
                QMessageBox.warning(self, "提示", "没有可复习的近形词组")
            else:
                QMessageBox.warning(self, "提示", "没有可复习的单词")
            return
        
        self.progress_bar.setMaximum(count)
        self.progress_bar.setValue(0)
        self._answered_count = 0
        
        self.stack.setCurrentIndex(1)
        self._show_question()
    
    def _show_question(self):
        """显示题目"""
        self._current_question = self.review_engine.get_next_question()
        
        if not self._current_question:
            self._show_result()
            return
        
        self.feedback_frame.setVisible(False)
        
        # 显示题目
        self.question_label.setText(f"请选择释义对应的单词:\n\n「{self._current_question.definition}」")
        
        # 显示选项
        options = self._current_question.options
        for i, btn in enumerate(self.option_buttons):
            if i < len(options):
                btn.setText(options[i].spelling)
                btn.setVisible(True)
                btn.setEnabled(True)
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: white;
                        border: 2px solid #dee2e6;
                        border-radius: 8px;
                        padding: 15px;
                        font-size: 18px;
                        text-align: left;
                        margin: 5px 0;
                    }
                    QPushButton:hover {
                        border-color: #3498db;
                        background-color: #f0f7ff;
                    }
                """)
            else:
                btn.setVisible(False)
    
    def _select_option(self, idx: int):
        """选择选项"""
        if not self._current_question:
            return
        
        selected_word = self._current_question.options[idx]
        result = self.review_engine.submit_answer(self._current_question, selected_word.id)
        
        self._answered_count += 1
        self.progress_bar.setValue(self._answered_count)
        
        # 禁用所有按钮
        for btn in self.option_buttons:
            btn.setEnabled(False)
        
        # 高亮正确/错误答案
        for i, btn in enumerate(self.option_buttons):
            if i >= len(self._current_question.options):
                continue
            
            word = self._current_question.options[i]
            if word.id == result.correct_word.id:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #d4edda;
                        border: 2px solid #28a745;
                        border-radius: 8px;
                        padding: 15px;
                        font-size: 18px;
                        text-align: left;
                        margin: 5px 0;
                    }
                """)
            elif word.id == selected_word.id and not result.is_correct:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #f8d7da;
                        border: 2px solid #dc3545;
                        border-radius: 8px;
                        padding: 15px;
                        font-size: 18px;
                        text-align: left;
                        margin: 5px 0;
                    }
                """)
        
        # 显示反馈
        if result.is_correct:
            self.feedback_label.setText("✅ 正确！")
            self.feedback_label.setStyleSheet("font-size: 18px; color: #28a745; margin: 10px 0;")
        else:
            self.feedback_label.setText(f"❌ 错误！正确答案是: {result.correct_word.spelling}")
            self.feedback_label.setStyleSheet("font-size: 18px; color: #dc3545; margin: 10px 0;")
        
        self.feedback_frame.setVisible(True)
    
    def _next_question(self):
        """下一题"""
        self._show_question()
    
    def _show_result(self):
        """显示结果"""
        session = self.review_engine.end_session()
        
        if session:
            accuracy = session.accuracy * 100
            self.result_stats.setText(
                f"答对 {session.correct_count} / {session.total_questions} 题\n"
                f"正确率: {accuracy:.0f}%"
            )
        
        self.stack.setCurrentIndex(2)
