"""近形词背单词辅助软件 - 主入口"""
import sys
from PyQt6.QtWidgets import QApplication

from src.services.storage_service import StorageService
from src.ui.main_window import MainWindow


def main():
    """应用程序入口"""
    # 初始化数据库
    storage = StorageService()
    storage.initialize_schema()
    
    # 启动GUI应用
    app = QApplication(sys.argv)
    app.setApplicationName("近形词背单词助手")
    app.setStyle("Fusion")
    
    # 创建主窗口
    window = MainWindow(storage)
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
