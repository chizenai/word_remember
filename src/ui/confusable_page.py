"""近形词管理页面"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QListWidget, QListWidgetItem, QLabel, QTextEdit,
    QDialog, QFormLayout, QLineEdit, QMessageBox,
    QSplitter, QFrame, QScrollArea
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from src.services.storage_service import StorageService
from src.services.word_manager import WordManager
from src.services.confusable_linker import ConfusableLinker


class ConfusablePage(QWidget):
    """近形词管理页面"""
    
    def __init__(self, storage: StorageService):
        super().__init__()
        self.storage = storage
        self.word_manager = WordManager(storage)
        self.linker = ConfusableLinker(storage)
        self._setup_ui()
        self.refresh()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 左侧：词组列表
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # 工具栏
        toolbar = QHBoxLayout()
        self.btn_add = QPushButton("➕ 创建词组")
        self.btn_add.clicked.connect(self._create_group)
        toolbar.addWidget(self.btn_add)
        
        self.btn_delete = QPushButton("🗑️ 删除词组")
        self.btn_delete.clicked.connect(self._delete_group)
        toolbar.addWidget(self.btn_delete)
        toolbar.addStretch()
        left_layout.addLayout(toolbar)
        
        self.group_list = QListWidget()
        self.group_list.currentRowChanged.connect(self._on_group_selected)
        left_layout.addWidget(self.group_list)
        
        # 右侧：对比视图
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        self.label_title = QLabel("选择一个近形词组查看对比")
        self.label_title.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        right_layout.addWidget(self.label_title)
        
        # 对比区域
        self.comparison_area = QScrollArea()
        self.comparison_area.setWidgetResizable(True)
        self.comparison_widget = QWidget()
        self.comparison_layout = QVBoxLayout(self.comparison_widget)
        self.comparison_area.setWidget(self.comparison_widget)
        right_layout.addWidget(self.comparison_area)
        
        # 区分说明
        self.label_note = QLabel("区分说明:")
        right_layout.addWidget(self.label_note)
        
        self.note_edit = QTextEdit()
        self.note_edit.setMaximumHeight(100)
        self.note_edit.setPlaceholderText("输入区分说明，帮助记忆...")
        right_layout.addWidget(self.note_edit)
        
        self.btn_save_note = QPushButton("💾 保存说明")
        self.btn_save_note.clicked.connect(self._save_note)
        right_layout.addWidget(self.btn_save_note)
        
        # 分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([300, 600])
        layout.addWidget(splitter)
    
    def refresh(self):
        """刷新数据"""
        self.group_list.clear()
        groups = self.linker.get_all_groups()
        
        for group in groups:
            words = self.linker.get_words_in_group(group.id)
            word_names = ", ".join(w.spelling for w in words)
            item = QListWidgetItem(f"📚 {word_names}")
            item.setData(Qt.ItemDataRole.UserRole, group.id)
            self.group_list.addItem(item)
    
    def _on_group_selected(self, row: int):
        """选中词组"""
        if row < 0:
            return
        
        item = self.group_list.item(row)
        group_id = item.data(Qt.ItemDataRole.UserRole)
        self._show_comparison(group_id)
    
    def _show_comparison(self, group_id: int):
        """显示对比视图"""
        # 清空现有内容
        while self.comparison_layout.count():
            child = self.comparison_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        comparison = self.linker.get_comparison_view(group_id)
        
        self.label_title.setText(f"近形词对比 ({len(comparison.words)} 个单词)")
        self._current_group_id = group_id
        
        # 显示每个单词
        for word in comparison.words:
            card = self._create_word_card(word, comparison.diffs)
            self.comparison_layout.addWidget(card)
        
        self.comparison_layout.addStretch()
        
        # 显示区分说明
        self.note_edit.setText(comparison.group.distinction_note or "")
    
    def _create_word_card(self, word, diffs) -> QFrame:
        """创建单词卡片"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
                margin: 5px;
            }
        """)
        
        layout = QVBoxLayout(card)
        
        # 单词拼写（高亮差异）
        spelling_label = QLabel()
        highlighted = self._highlight_spelling(word.spelling, diffs)
        spelling_label.setText(highlighted)
        spelling_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(spelling_label)
        
        # 音标
        if word.phonetic:
            phonetic_label = QLabel(f"/{word.phonetic}/")
            phonetic_label.setStyleSheet("color: #6c757d; font-size: 14px;")
            layout.addWidget(phonetic_label)
        
        # 释义
        def_label = QLabel(word.definition)
        def_label.setWordWrap(True)
        def_label.setStyleSheet("font-size: 16px; margin-top: 10px;")
        layout.addWidget(def_label)
        
        # 例句
        if word.example:
            example_label = QLabel(f"例: {word.example}")
            example_label.setWordWrap(True)
            example_label.setStyleSheet("color: #6c757d; font-style: italic; margin-top: 5px;")
            layout.addWidget(example_label)
        
        return card
    
    def _highlight_spelling(self, spelling: str, diffs) -> str:
        """高亮拼写中的差异字母"""
        diff_positions = set()
        for diff in diffs:
            if diff.word1 == spelling:
                diff_positions.update(diff.diff_positions1)
            elif diff.word2 == spelling:
                diff_positions.update(diff.diff_positions2)
        
        result = ""
        for i, char in enumerate(spelling):
            if i in diff_positions:
                result += f'<span style="color: #e74c3c; font-weight: bold;">{char}</span>'
            else:
                result += char
        
        return result
    
    def _save_note(self):
        """保存区分说明"""
        if not hasattr(self, '_current_group_id'):
            return
        
        note = self.note_edit.toPlainText().strip()
        self.linker.update_distinction_note(self._current_group_id, note)
        QMessageBox.information(self, "成功", "区分说明已保存")
    
    def _create_group(self):
        """创建词组"""
        dialog = CreateGroupDialog(self, self.word_manager)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            word_ids = dialog.get_selected_word_ids()
            if len(word_ids) < 2:
                QMessageBox.warning(self, "错误", "请至少选择2个单词")
                return
            
            try:
                self.linker.create_group(word_ids)
                self.refresh()
                QMessageBox.information(self, "成功", "近形词组创建成功")
            except Exception as e:
                QMessageBox.warning(self, "错误", str(e))
    
    def _delete_group(self):
        """删除词组"""
        row = self.group_list.currentRow()
        if row < 0:
            QMessageBox.warning(self, "提示", "请先选择要删除的词组")
            return
        
        item = self.group_list.item(row)
        group_id = item.data(Qt.ItemDataRole.UserRole)
        
        reply = QMessageBox.question(
            self, "确认删除",
            "确定要删除这个近形词组吗？\n单词本身不会被删除。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.linker.delete_group(group_id)
            self.refresh()


class CreateGroupDialog(QDialog):
    """创建词组对话框"""
    
    def __init__(self, parent, word_manager: WordManager):
        super().__init__(parent)
        self.word_manager = word_manager
        self.setWindowTitle("创建近形词组")
        self.setMinimumSize(400, 500)
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # 搜索框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索单词...")
        self.search_input.textChanged.connect(self._search)
        layout.addWidget(self.search_input)
        
        # 单词列表
        layout.addWidget(QLabel("选择要关联的单词（至少2个）:"))
        self.word_list = QListWidget()
        self.word_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        layout.addWidget(self.word_list)
        
        # 按钮
        btn_layout = QHBoxLayout()
        btn_create = QPushButton("创建")
        btn_create.clicked.connect(self.accept)
        btn_cancel = QPushButton("取消")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_create)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        
        # 加载所有单词
        self._load_words()
    
    def _load_words(self):
        """加载单词列表"""
        self.word_list.clear()
        words = self.word_manager.get_all_words(limit=500)
        for word in words:
            item = QListWidgetItem(f"{word.spelling} - {word.definition[:30]}...")
            item.setData(Qt.ItemDataRole.UserRole, word.id)
            self.word_list.addItem(item)
    
    def _search(self, query: str):
        """搜索单词"""
        self.word_list.clear()
        if query:
            words = self.word_manager.search_words(query)
        else:
            words = self.word_manager.get_all_words(limit=500)
        
        for word in words:
            item = QListWidgetItem(f"{word.spelling} - {word.definition[:30]}...")
            item.setData(Qt.ItemDataRole.UserRole, word.id)
            self.word_list.addItem(item)
    
    def get_selected_word_ids(self) -> list[int]:
        """获取选中的单词ID"""
        return [item.data(Qt.ItemDataRole.UserRole) for item in self.word_list.selectedItems()]
