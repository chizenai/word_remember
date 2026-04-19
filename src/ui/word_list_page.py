"""单词管理页面"""
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QDialog, QFormLayout, QLineEdit, QTextEdit,
    QMessageBox, QFileDialog, QLabel, QScrollArea,
    QFrame, QListWidget, QListWidgetItem, QProgressBar,
    QDialogButtonBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

from src.services.storage_service import StorageService
from src.services.word_manager import WordManager
from src.services.spelling_service import SpellingService
from src.utils.errors import WordExistsError


class SpellingLineEdit(QLineEdit):
    """拼写练习输入框，实时判断正确性"""
    
    def __init__(self, correct_spelling: str, word_id: int, on_change_callback=None, parent=None):
        super().__init__(parent)
        self.correct_spelling = correct_spelling.lower()
        self.word_id = word_id
        self.on_change_callback = on_change_callback
        self.setPlaceholderText("输入拼写...")
        self.textChanged.connect(self._check_spelling)
        self._update_style("")
    
    def _check_spelling(self, text: str):
        self._update_style(text)
        # 回调保存进度
        if self.on_change_callback:
            self.on_change_callback(self.word_id, text, self.is_correct())
    
    def _update_style(self, text: str):
        text = text.strip().lower()
        if not text:
            # 空白状态
            self.setStyleSheet("QLineEdit { background-color: #fff3cd; border: 1px solid #ffc107; padding: 2px; }")
        elif text == self.correct_spelling:
            # 完全正确 - 绿色
            self.setStyleSheet("QLineEdit { background-color: #d4edda; border: 2px solid #28a745; padding: 2px; color: #155724; }")
        elif self.correct_spelling.startswith(text):
            # 部分正确（正在输入中）- 蓝色
            self.setStyleSheet("QLineEdit { background-color: #cce5ff; border: 1px solid #007bff; padding: 2px; }")
        else:
            # 错误 - 红色
            self.setStyleSheet("QLineEdit { background-color: #f8d7da; border: 2px solid #dc3545; padding: 2px; color: #721c24; }")
    
    def is_correct(self) -> bool:
        return self.text().strip().lower() == self.correct_spelling
    
    def set_initial_text(self, text: str):
        """设置初始文本（恢复进度时使用）"""
        self.blockSignals(True)
        self.setText(text)
        self._update_style(text)
        self.blockSignals(False)


class SpellingTaskDialog(QDialog):
    """拼写练习任务选择对话框"""
    
    def __init__(self, spelling_service: SpellingService, parent=None):
        super().__init__(parent)
        self.spelling_service = spelling_service
        self.selected_date = None
        self.continue_mode = False
        self.setWindowTitle("选择拼写练习任务")
        self.setMinimumWidth(400)
        self.setMinimumHeight(350)
        self._setup_ui()
        self._load_data()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # 说明
        label = QLabel("选择要练习的日期（按添加日期分组）：")
        layout.addWidget(label)
        
        # 日期列表
        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.list_widget)
        
        # 按钮
        btn_layout = QHBoxLayout()
        
        self.btn_continue = QPushButton("📖 继续上次")
        self.btn_continue.clicked.connect(self._continue_practice)
        self.btn_continue.setEnabled(False)
        btn_layout.addWidget(self.btn_continue)
        
        self.btn_restart = QPushButton("🔄 重新开始")
        self.btn_restart.clicked.connect(self._restart_practice)
        btn_layout.addWidget(self.btn_restart)
        
        btn_cancel = QPushButton("取消")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        
        layout.addLayout(btn_layout)
    
    def _load_data(self):
        """加载日期分组数据"""
        self.list_widget.clear()
        date_groups = self.spelling_service.get_date_groups()
        
        today = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now().replace(hour=0, minute=0, second=0) 
                    - __import__('datetime').timedelta(days=1)).strftime("%Y-%m-%d")
        
        for stats in date_groups:
            # 格式化日期显示
            if stats.date_group == today:
                date_label = f"今天 ({stats.date_group})"
            elif stats.date_group == yesterday:
                date_label = f"昨天 ({stats.date_group})"
            else:
                date_label = stats.date_group
            
            # 进度信息
            if stats.practiced_count > 0:
                progress_text = f"进度: {stats.practiced_count}/{stats.total_words} ({stats.progress_percent}%)"
                if stats.is_completed:
                    progress_text += " ✅"
            else:
                progress_text = f"共 {stats.total_words} 个单词，未开始"
            
            item_text = f"📅 {date_label}\n   {progress_text}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, stats)
            self.list_widget.addItem(item)
        
        self.list_widget.currentItemChanged.connect(self._on_selection_changed)
    
    def _on_selection_changed(self, current, previous):
        """选择变化时更新按钮状态"""
        if current:
            stats = current.data(Qt.ItemDataRole.UserRole)
            # 如果有进度，启用继续按钮
            self.btn_continue.setEnabled(stats.practiced_count > 0 and not stats.is_completed)
    
    def _on_item_double_clicked(self, item):
        """双击直接开始"""
        stats = item.data(Qt.ItemDataRole.UserRole)
        if stats.practiced_count > 0 and not stats.is_completed:
            self._continue_practice()
        else:
            self._restart_practice()
    
    def _continue_practice(self):
        """继续上次练习"""
        item = self.list_widget.currentItem()
        if item:
            stats = item.data(Qt.ItemDataRole.UserRole)
            self.selected_date = stats.date_group
            self.continue_mode = True
            self.accept()
    
    def _restart_practice(self):
        """重新开始练习"""
        item = self.list_widget.currentItem()
        if item:
            stats = item.data(Qt.ItemDataRole.UserRole)
            self.selected_date = stats.date_group
            self.continue_mode = False
            # 重置进度
            self.spelling_service.reset_date_progress(stats.date_group)
            self.accept()


class WordListPage(QWidget):
    """单词列表页面"""
    
    def __init__(self, storage: StorageService):
        super().__init__()
        self.storage = storage
        self.word_manager = WordManager(storage)
        self.spelling_service = SpellingService(storage)
        self._setup_ui()
        self._hide_definition = False  # 是否隐藏释义
        self._spelling_mode = False  # 拼写练习模式
        self._spelling_date = None  # 当前练习的日期
        self._spelling_inputs = {}  # 存储拼写输入框 {row: (input, word_id, spelling)}
        self.refresh()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 工具栏
        toolbar = QHBoxLayout()
        
        self.btn_add = QPushButton("➕ 添加单词")
        self.btn_add.clicked.connect(self.show_add_dialog)
        toolbar.addWidget(self.btn_add)
        
        self.btn_import = QPushButton("📄 导入CSV")
        self.btn_import.clicked.connect(self._import_csv)
        toolbar.addWidget(self.btn_import)
        
        self.btn_delete = QPushButton("🗑️ 删除选中")
        self.btn_delete.clicked.connect(self._delete_selected)
        toolbar.addWidget(self.btn_delete)
        
        # 遮挡/显示释义按钮
        self.btn_toggle_def = QPushButton("👁️ 隐藏释义")
        self.btn_toggle_def.setCheckable(True)
        self.btn_toggle_def.clicked.connect(self._toggle_definition)
        toolbar.addWidget(self.btn_toggle_def)
        
        # 拼写练习按钮
        self.btn_spelling = QPushButton("✏️ 拼写练习")
        self.btn_spelling.setCheckable(True)
        self.btn_spelling.clicked.connect(self._toggle_spelling_mode)
        toolbar.addWidget(self.btn_spelling)
        
        # 刷新按钮
        self.btn_refresh = QPushButton("🔄 刷新")
        self.btn_refresh.clicked.connect(self._force_refresh)
        toolbar.addWidget(self.btn_refresh)
        
        # 发音按钮
        self.btn_speak = QPushButton("🔊 发音")
        self.btn_speak.clicked.connect(self._speak_selected)
        toolbar.addWidget(self.btn_speak)
        
        toolbar.addStretch()
        
        self.label_count = QLabel("共 0 个单词")
        toolbar.addWidget(self.label_count)
        
        layout.addLayout(toolbar)
        
        # 单词表格
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "单词", "释义", "音标", "例句"])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(self._edit_word)
        self.table.setColumnHidden(0, True)  # 隐藏ID列
        
        layout.addWidget(self.table)
    
    def _toggle_definition(self):
        """切换释义显示/隐藏"""
        self._hide_definition = self.btn_toggle_def.isChecked()
        if self._hide_definition:
            self.btn_toggle_def.setText("👁️ 显示释义")
        else:
            self.btn_toggle_def.setText("👁️ 隐藏释义")
        self.refresh()
    
    def _toggle_spelling_mode(self):
        """切换拼写练习模式"""
        if not self._spelling_mode:
            # 进入拼写模式 - 显示任务选择对话框
            dialog = SpellingTaskDialog(self.spelling_service, self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self._spelling_mode = True
                self._spelling_date = dialog.selected_date
                self.btn_spelling.setText("✏️ 退出练习")
                self.btn_spelling.setChecked(True)
                # 禁用其他按钮
                self.btn_toggle_def.setEnabled(False)
                self.btn_add.setEnabled(False)
                self.btn_import.setEnabled(False)
                self.btn_delete.setEnabled(False)
                self._hide_definition = False
                self.btn_toggle_def.setChecked(False)
                self.btn_toggle_def.setText("👁️ 隐藏释义")
                # 加载练习数据
                self._load_spelling_practice(dialog.continue_mode)
            else:
                self.btn_spelling.setChecked(False)
        else:
            # 退出拼写模式
            self._exit_spelling_mode()
    
    def _load_spelling_practice(self, continue_mode: bool):
        """加载拼写练习数据"""
        self._spelling_inputs.clear()
        
        # 获取该日期的单词
        words = self.spelling_service.get_words_for_date(
            self._spelling_date, 
            only_unpracticed=continue_mode
        )
        
        if not words:
            QMessageBox.information(self, "提示", "该日期没有需要练习的单词了！")
            self._exit_spelling_mode()
            return
        
        self.table.setRowCount(len(words))
        
        # 显示练习标题
        today = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now().replace(hour=0, minute=0, second=0) 
                    - __import__('datetime').timedelta(days=1)).strftime("%Y-%m-%d")
        
        if self._spelling_date == today:
            date_label = "今天"
        elif self._spelling_date == yesterday:
            date_label = "昨天"
        else:
            date_label = self._spelling_date
        
        mode_text = "继续练习" if continue_mode else "重新开始"
        self.label_count.setText(f"📝 拼写练习: {date_label} ({mode_text}) - 共 {len(words)} 个单词")
        
        for row, progress in enumerate(words):
            self.table.setItem(row, 0, QTableWidgetItem(str(progress.word_id)))
            
            # 创建拼写输入框
            spelling_input = SpellingLineEdit(
                progress.spelling, 
                progress.word_id,
                self._on_spelling_change
            )
            
            # 如果有之前的输入，恢复
            if progress.user_input:
                spelling_input.set_initial_text(progress.user_input)
            
            self.table.setCellWidget(row, 1, spelling_input)
            self._spelling_inputs[row] = (spelling_input, progress.word_id, progress.spelling)
            
            # 显示释义
            self.table.setItem(row, 2, QTableWidgetItem(progress.definition))
            self.table.setItem(row, 3, QTableWidgetItem(""))
            self.table.setItem(row, 4, QTableWidgetItem(""))
    
    def _on_spelling_change(self, word_id: int, user_input: str, is_correct: bool):
        """拼写输入变化时保存进度"""
        if self._spelling_date and user_input.strip():
            self.spelling_service.save_progress(
                self._spelling_date, word_id, user_input, is_correct
            )
    
    def _exit_spelling_mode(self):
        """退出拼写练习模式"""
        # 显示结果
        if self._spelling_date and self._spelling_inputs:
            total, practiced, correct = self.spelling_service.get_date_result(self._spelling_date)
            
            QMessageBox.information(
                self, "拼写练习结果",
                f"📊 练习统计\n\n"
                f"日期: {self._spelling_date}\n"
                f"总单词数: {total}\n"
                f"已练习: {practiced}\n"
                f"正确数: {correct}\n"
                f"正确率: {correct*100//practiced if practiced > 0 else 0}%\n\n"
                f"进度已自动保存，下次可以继续！"
            )
        
        self._spelling_mode = False
        self._spelling_date = None
        self._spelling_inputs.clear()
        self.btn_spelling.setText("✏️ 拼写练习")
        self.btn_spelling.setChecked(False)
        # 恢复其他按钮
        self.btn_toggle_def.setEnabled(True)
        self.btn_add.setEnabled(True)
        self.btn_import.setEnabled(True)
        self.btn_delete.setEnabled(True)
        self.refresh()
    
    def _format_date(self, date_str: str) -> str:
        """格式化日期显示"""
        today = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now().replace(hour=0, minute=0, second=0) 
                    - __import__('datetime').timedelta(days=1)).strftime("%Y-%m-%d")
        
        if date_str == today:
            return f"📅 今天 ({date_str})"
        elif date_str == yesterday:
            return f"📅 昨天 ({date_str})"
        else:
            return f"📅 {date_str}"
    
    def refresh(self):
        """刷新数据 - 按日期分组显示"""
        # 如果在拼写模式，不刷新
        if self._spelling_mode:
            return
        
        # 清除之前的拼写输入框
        self._spelling_inputs.clear()
        
        # 清除所有合并单元格
        self.table.clearSpans()
        
        grouped = self.word_manager.get_words_grouped_by_date()
        
        # 计算总行数（包括日期分隔行）
        total_rows = sum(len(words) + 1 for words in grouped.values())
        self.table.setRowCount(0)  # 先清空
        self.table.setRowCount(total_rows)
        
        row = 0
        total_words = 0
        
        for date_str, words in grouped.items():
            # 添加日期分隔行
            date_label = self._format_date(date_str)
            date_item = QTableWidgetItem(f"  {date_label} - {len(words)}个单词")
            date_item.setBackground(QColor("#e9ecef"))
            font = QFont()
            font.setBold(True)
            date_item.setFont(font)
            date_item.setFlags(Qt.ItemFlag.NoItemFlags)  # 不可选择
            
            self.table.setItem(row, 0, QTableWidgetItem(""))
            self.table.setItem(row, 1, date_item)
            self.table.setItem(row, 2, QTableWidgetItem(""))
            self.table.setItem(row, 3, QTableWidgetItem(""))
            self.table.setItem(row, 4, QTableWidgetItem(""))
            self.table.setSpan(row, 1, 1, 4)  # 合并单元格
            row += 1
            
            # 添加该日期的单词
            for word in words:
                self.table.setItem(row, 0, QTableWidgetItem(str(word.id)))
                self.table.removeCellWidget(row, 1)
                self.table.setItem(row, 1, QTableWidgetItem(word.spelling))
                
                # 根据隐藏状态显示释义或遮挡
                definition_text = "●●●●●●" if self._hide_definition else word.definition
                self.table.setItem(row, 2, QTableWidgetItem(definition_text))
                self.table.setItem(row, 3, QTableWidgetItem(word.phonetic or ""))
                self.table.setItem(row, 4, QTableWidgetItem(word.example or ""))
                row += 1
                total_words += 1
        
        self.label_count.setText(f"共 {total_words} 个单词")
        
        # 滚动到顶部
        self.table.scrollToTop()
    
    def _force_refresh(self):
        """强制刷新界面"""
        self.table.clearSpans()
        self.table.setRowCount(0)
        self.refresh()
        # 滚动到最后一行（显示最新添加的单词）
        if self.table.rowCount() > 0:
            self.table.scrollToBottom()
    
    def search(self, query: str):
        """搜索单词"""
        # 如果在拼写模式，不搜索
        if self._spelling_mode:
            return
        
        # 清除之前的拼写输入框
        self._spelling_inputs.clear()
        
        words = self.word_manager.search_words(query)
        self.table.setRowCount(len(words))
        
        for row, word in enumerate(words):
            self.table.setItem(row, 0, QTableWidgetItem(str(word.id)))
            self.table.removeCellWidget(row, 1)
            self.table.setItem(row, 1, QTableWidgetItem(word.spelling))
            
            # 根据隐藏状态显示释义或遮挡
            definition_text = "●●●●●●" if self._hide_definition else word.definition
            self.table.setItem(row, 2, QTableWidgetItem(definition_text))
            self.table.setItem(row, 3, QTableWidgetItem(word.phonetic or ""))
            self.table.setItem(row, 4, QTableWidgetItem(word.example or ""))
        
        self.label_count.setText(f"搜索结果: {len(words)} 个单词")
    
    def show_add_dialog(self):
        """显示添加对话框"""
        dialog = WordDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            try:
                self.word_manager.create_word(**data)
                self.refresh()
                QMessageBox.information(self, "成功", f"单词 '{data['spelling']}' 添加成功")
            except WordExistsError:
                QMessageBox.warning(self, "错误", f"单词 '{data['spelling']}' 已存在")
    
    def _edit_word(self):
        """编辑单词"""
        row = self.table.currentRow()
        if row < 0:
            return
        
        word_id = int(self.table.item(row, 0).text())
        word = self.word_manager.get_word(word_id)
        if not word:
            return
        
        dialog = WordDialog(self, word)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            try:
                self.word_manager.update_word(word_id, **data)
                self.refresh()
                QMessageBox.information(self, "成功", "单词更新成功")
            except WordExistsError:
                QMessageBox.warning(self, "错误", f"单词 '{data['spelling']}' 已存在")
    
    def _delete_selected(self):
        """删除选中的单词"""
        rows = set(item.row() for item in self.table.selectedItems())
        if not rows:
            QMessageBox.warning(self, "提示", "请先选择要删除的单词")
            return
        
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除选中的 {len(rows)} 个单词吗？\n相关的近形词关联也会被删除。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            for row in sorted(rows, reverse=True):
                word_id = int(self.table.item(row, 0).text())
                self.word_manager.delete_word(word_id)
            self.refresh()
    
    def _import_csv(self):
        """导入CSV"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择CSV文件", "",
            "CSV文件 (*.csv);;所有文件 (*.*)"
        )
        if file_path:
            try:
                result = self.word_manager.import_from_csv(file_path)
                msg = f"导入完成！\n成功: {result.success_count}\n跳过: {result.skip_count}\n错误: {result.error_count}"
                if result.errors:
                    msg += f"\n\n错误详情:\n" + "\n".join(result.errors[:5])
                QMessageBox.information(self, "导入结果", msg)
                self.refresh()
            except Exception as e:
                QMessageBox.warning(self, "导入失败", str(e))
    
    def _speak_selected(self):
        """朗读选中的单词"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "提示", "请先选择一个单词")
            return
        
        # 获取单词（可能是输入框或文本）
        widget = self.table.cellWidget(row, 1)
        if widget:
            # 拼写模式下，从输入框获取正确答案
            if hasattr(widget, 'correct_spelling'):
                word = widget.correct_spelling
            else:
                return
        else:
            item = self.table.item(row, 1)
            if not item or not item.text():
                return
            word = item.text()
        
        # 播放发音
        try:
            from src.services.tts_service import get_tts_service
            tts = get_tts_service()
            tts.speak(word)
        except Exception as e:
            QMessageBox.warning(self, "发音失败", str(e))


class WordDialog(QDialog):
    """单词编辑对话框"""
    
    def __init__(self, parent, word=None):
        super().__init__(parent)
        self.word = word
        self.setWindowTitle("编辑单词" if word else "添加单词")
        self.setMinimumWidth(450)
        self._setup_ui()
        
        # 词典服务
        from src.services.dictionary_service import DictionaryService
        self.dictionary = DictionaryService()
    
    def _setup_ui(self):
        layout = QFormLayout(self)
        
        # 单词输入 + 查询按钮
        spelling_layout = QHBoxLayout()
        self.input_spelling = QLineEdit()
        self.input_spelling.setPlaceholderText("输入英文单词或中文，按回车查询")
        self.input_spelling.returnPressed.connect(self._smart_lookup)
        spelling_layout.addWidget(self.input_spelling)
        
        self.btn_lookup = QPushButton("🔍 英译中")
        self.btn_lookup.setFixedWidth(80)
        self.btn_lookup.clicked.connect(self._lookup_word)
        spelling_layout.addWidget(self.btn_lookup)
        
        self.btn_cn_lookup = QPushButton("🔄 中译英")
        self.btn_cn_lookup.setFixedWidth(80)
        self.btn_cn_lookup.clicked.connect(self._lookup_chinese)
        spelling_layout.addWidget(self.btn_cn_lookup)
        
        self.btn_speak = QPushButton("🔊")
        self.btn_speak.setFixedWidth(40)
        self.btn_speak.setToolTip("播放发音")
        self.btn_speak.clicked.connect(self._speak_word)
        spelling_layout.addWidget(self.btn_speak)
        layout.addRow("单词:", spelling_layout)
        
        # 查询状态
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #6c757d; font-size: 12px;")
        layout.addRow("", self.status_label)
        
        self.input_definition = QTextEdit()
        self.input_definition.setPlaceholderText("输入释义（或自动查询）")
        self.input_definition.setMaximumHeight(80)
        layout.addRow("释义:", self.input_definition)
        
        self.input_phonetic = QLineEdit()
        self.input_phonetic.setPlaceholderText("输入音标（可选，可自动查询）")
        layout.addRow("音标:", self.input_phonetic)
        
        self.input_example = QTextEdit()
        self.input_example.setPlaceholderText("输入例句（可选，可自动查询）")
        self.input_example.setMaximumHeight(60)
        layout.addRow("例句:", self.input_example)
        
        # 按钮
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("保存")
        btn_save.clicked.connect(self._save)
        btn_cancel = QPushButton("取消")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addRow(btn_layout)
        
        # 填充数据
        if self.word:
            self.input_spelling.setText(self.word.spelling)
            self.input_definition.setText(self.word.definition)
            self.input_phonetic.setText(self.word.phonetic or "")
            self.input_example.setText(self.word.example or "")
    
    def _lookup_word(self):
        """查询单词释义（英译中）"""
        word = self.input_spelling.text().strip()
        if not word:
            return
        
        self.status_label.setText("正在查询...")
        self.btn_lookup.setEnabled(False)
        self.btn_cn_lookup.setEnabled(False)
        
        # 使用 QApplication.processEvents() 更新UI
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()
        
        result = self.dictionary.lookup(word)
        
        self.btn_lookup.setEnabled(True)
        self.btn_cn_lookup.setEnabled(True)
        
        if result.found:
            self.status_label.setText("✅ 查询成功")
            self.status_label.setStyleSheet("color: #28a745; font-size: 12px;")
            
            # 填充数据（只填充空白字段）
            if not self.input_definition.toPlainText().strip():
                self.input_definition.setText(result.definition)
            if not self.input_phonetic.text().strip() and result.phonetic:
                self.input_phonetic.setText(result.phonetic)
            if not self.input_example.toPlainText().strip() and result.example:
                self.input_example.setText(result.example)
        else:
            self.status_label.setText(f"❌ {result.error}")
            self.status_label.setStyleSheet("color: #dc3545; font-size: 12px;")
    
    def _lookup_chinese(self):
        """中文查英文"""
        chinese = self.input_spelling.text().strip()
        if not chinese:
            return
        
        self.status_label.setText("正在查询...")
        self.btn_lookup.setEnabled(False)
        self.btn_cn_lookup.setEnabled(False)
        
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()
        
        results = self.dictionary.lookup_chinese(chinese)
        
        self.btn_lookup.setEnabled(True)
        self.btn_cn_lookup.setEnabled(True)
        
        if results:
            if len(results) == 1:
                # 只有一个结果，直接填充
                result = results[0]
                self.input_spelling.setText(result.spelling)
                self.input_definition.setText(result.definition)
                if result.phonetic:
                    self.input_phonetic.setText(result.phonetic)
                self.status_label.setText(f"✅ 找到: {result.spelling}")
                self.status_label.setStyleSheet("color: #28a745; font-size: 12px;")
            else:
                # 多个结果，让用户选择
                from PyQt6.QtWidgets import QInputDialog
                items = [f"{r.spelling} - {r.definition[:30]}..." for r in results]
                item, ok = QInputDialog.getItem(
                    self, "选择单词", 
                    f"找到 {len(results)} 个相关单词，请选择:",
                    items, 0, False
                )
                if ok and item:
                    idx = items.index(item)
                    result = results[idx]
                    self.input_spelling.setText(result.spelling)
                    self.input_definition.setText(result.definition)
                    if result.phonetic:
                        self.input_phonetic.setText(result.phonetic)
                    self.status_label.setText(f"✅ 已选择: {result.spelling}")
                    self.status_label.setStyleSheet("color: #28a745; font-size: 12px;")
        else:
            self.status_label.setText("❌ 未找到相关英文单词")
            self.status_label.setStyleSheet("color: #dc3545; font-size: 12px;")
    
    def _smart_lookup(self):
        """智能查询：自动判断中英文"""
        text = self.input_spelling.text().strip()
        if not text:
            return
        
        # 判断是否包含中文
        has_chinese = any('\u4e00' <= c <= '\u9fff' for c in text)
        
        if has_chinese:
            self._lookup_chinese()
        else:
            self._lookup_word()
    
    def _speak_word(self):
        """播放单词发音"""
        word = self.input_spelling.text().strip()
        if not word:
            return
        
        try:
            from src.services.tts_service import get_tts_service
            tts = get_tts_service()
            tts.speak(word)
        except Exception as e:
            print(f"发音失败: {e}")
    
    def _save(self):
        spelling = self.input_spelling.text().strip()
        definition = self.input_definition.toPlainText().strip()
        
        if not spelling:
            QMessageBox.warning(self, "错误", "请输入单词")
            return
        if not definition:
            QMessageBox.warning(self, "错误", "请输入释义")
            return
        
        self.accept()
    
    def get_data(self) -> dict:
        return {
            'spelling': self.input_spelling.text().strip(),
            'definition': self.input_definition.toPlainText().strip(),
            'phonetic': self.input_phonetic.text().strip() or None,
            'example': self.input_example.toPlainText().strip() or None
        }
