"""数据导入导出页面"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QMessageBox, QFileDialog,
    QComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QGroupBox
)
from PyQt6.QtCore import Qt

from src.services.storage_service import StorageService
from src.services.data_importer import DataImporter, DuplicateStrategy


class ImportPage(QWidget):
    """数据导入导出页面"""
    
    def __init__(self, storage: StorageService):
        super().__init__()
        self.storage = storage
        self.importer = DataImporter(storage)
        self._preview = None
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        # 不背单词导入
        import_group = QGroupBox("📥 导入不背单词数据")
        import_layout = QVBoxLayout(import_group)
        
        desc = QLabel("支持不背单词APP导出的JSON或文本格式文件")
        desc.setStyleSheet("color: #6c757d;")
        import_layout.addWidget(desc)
        
        btn_layout = QHBoxLayout()
        self.btn_select = QPushButton("选择文件...")
        self.btn_select.clicked.connect(self._select_file)
        btn_layout.addWidget(self.btn_select)
        
        self.file_label = QLabel("未选择文件")
        self.file_label.setStyleSheet("color: #6c757d;")
        btn_layout.addWidget(self.file_label)
        btn_layout.addStretch()
        import_layout.addLayout(btn_layout)
        
        # 预览表格
        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(2)
        self.preview_table.setHorizontalHeaderLabels(["单词", "释义"])
        self.preview_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.preview_table.setMaximumHeight(200)
        self.preview_table.setVisible(False)
        import_layout.addWidget(self.preview_table)
        
        # 重复处理策略
        strategy_layout = QHBoxLayout()
        strategy_layout.addWidget(QLabel("重复单词处理:"))
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItem("跳过", DuplicateStrategy.SKIP)
        self.strategy_combo.addItem("覆盖", DuplicateStrategy.OVERWRITE)
        self.strategy_combo.addItem("合并释义", DuplicateStrategy.MERGE)
        strategy_layout.addWidget(self.strategy_combo)
        strategy_layout.addStretch()
        
        self.btn_import = QPushButton("开始导入")
        self.btn_import.setEnabled(False)
        self.btn_import.clicked.connect(self._do_import)
        strategy_layout.addWidget(self.btn_import)
        import_layout.addLayout(strategy_layout)
        
        # 预览统计
        self.preview_stats = QLabel()
        self.preview_stats.setStyleSheet("color: #6c757d;")
        import_layout.addWidget(self.preview_stats)
        
        layout.addWidget(import_group)
        
        # 备份恢复
        backup_group = QGroupBox("💾 备份与恢复")
        backup_layout = QVBoxLayout(backup_group)
        
        backup_desc = QLabel("导出所有数据（单词、近形词组、复习记录）为JSON备份文件")
        backup_desc.setStyleSheet("color: #6c757d;")
        backup_layout.addWidget(backup_desc)
        
        backup_btn_layout = QHBoxLayout()
        
        self.btn_export = QPushButton("📤 导出备份")
        self.btn_export.clicked.connect(self._export_backup)
        backup_btn_layout.addWidget(self.btn_export)
        
        self.btn_restore = QPushButton("📥 恢复备份")
        self.btn_restore.clicked.connect(self._restore_backup)
        backup_btn_layout.addWidget(self.btn_restore)
        
        backup_btn_layout.addStretch()
        backup_layout.addLayout(backup_btn_layout)
        
        layout.addWidget(backup_group)
        
        # CSV导入说明
        csv_group = QGroupBox("📄 CSV格式说明")
        csv_layout = QVBoxLayout(csv_group)
        
        csv_desc = QLabel(
            "CSV文件格式: 单词,释义,音标(可选),例句(可选)\n"
            "示例:\n"
            "apple,苹果,/ˈæpl/,I like apples.\n"
            "banana,香蕉,,\n\n"
            "提示: 可在「单词管理」页面使用CSV导入功能"
        )
        csv_desc.setStyleSheet("color: #6c757d; font-family: monospace;")
        csv_layout.addWidget(csv_desc)
        
        layout.addWidget(csv_group)
        
        layout.addStretch()
    
    def refresh(self):
        """刷新页面"""
        pass
    
    def _select_file(self):
        """选择文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择不背单词导出文件", "",
            "所有支持格式 (*.json *.txt);;JSON文件 (*.json);;文本文件 (*.txt);;所有文件 (*.*)"
        )
        
        if file_path:
            try:
                self._preview = self.importer.parse_bubei_file(file_path)
                self.file_label.setText(file_path.split('/')[-1])
                self._show_preview()
            except Exception as e:
                QMessageBox.warning(self, "解析失败", str(e))
    
    def _show_preview(self):
        """显示预览"""
        if not self._preview:
            return
        
        self.preview_table.setVisible(True)
        self.preview_table.setRowCount(min(len(self._preview.words), 10))
        
        for i, word in enumerate(self._preview.words[:10]):
            self.preview_table.setItem(i, 0, QTableWidgetItem(word['spelling']))
            self.preview_table.setItem(i, 1, QTableWidgetItem(word['definition'][:50]))
        
        self.preview_stats.setText(
            f"共 {len(self._preview.words)} 个单词 | "
            f"新单词: {self._preview.new_count} | "
            f"重复: {self._preview.duplicate_count}"
        )
        
        self.btn_import.setEnabled(True)
    
    def _do_import(self):
        """执行导入"""
        if not self._preview:
            return
        
        strategy = self.strategy_combo.currentData()
        
        try:
            result = self.importer.import_words(self._preview, strategy)
            
            msg = f"导入完成！\n\n"
            msg += f"成功导入: {result.success_count}\n"
            if result.skip_count:
                msg += f"跳过重复: {result.skip_count}\n"
            if result.overwrite_count:
                msg += f"覆盖更新: {result.overwrite_count}\n"
            if result.merge_count:
                msg += f"合并释义: {result.merge_count}\n"
            if result.error_count:
                msg += f"错误: {result.error_count}\n"
                if result.errors:
                    msg += "\n错误详情:\n" + "\n".join(result.errors[:5])
            
            QMessageBox.information(self, "导入结果", msg)
            
            # 重置状态
            self._preview = None
            self.preview_table.setVisible(False)
            self.preview_stats.setText("")
            self.file_label.setText("未选择文件")
            self.btn_import.setEnabled(False)
            
        except Exception as e:
            QMessageBox.warning(self, "导入失败", str(e))
    
    def _export_backup(self):
        """导出备份"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存备份文件", "vocabulary_backup.json",
            "JSON文件 (*.json)"
        )
        
        if file_path:
            try:
                self.importer.export_backup(file_path)
                QMessageBox.information(self, "成功", f"备份已保存到:\n{file_path}")
            except Exception as e:
                QMessageBox.warning(self, "导出失败", str(e))
    
    def _restore_backup(self):
        """恢复备份"""
        reply = QMessageBox.warning(
            self, "警告",
            "恢复备份将清空现有所有数据！\n确定要继续吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择备份文件", "",
            "JSON文件 (*.json)"
        )
        
        if file_path:
            try:
                result = self.importer.import_backup(file_path)
                QMessageBox.information(
                    self, "成功",
                    f"备份恢复完成！\n恢复了 {result.success_count} 个单词"
                )
            except Exception as e:
                QMessageBox.warning(self, "恢复失败", str(e))
