"""学习统计页面"""
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QGridLayout, QProgressBar, QGroupBox,
    QSpinBox, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from src.services.storage_service import StorageService
from src.services.stats_service import StatsService


class StatCard(QFrame):
    """统计卡片"""
    
    def __init__(self, title: str, value: str, icon: str = "", color: str = "#3498db"):
        super().__init__()
        self.setStyleSheet(f"""
            QFrame {{
                background-color: white;
                border-radius: 10px;
                border: 1px solid #e0e0e0;
            }}
        """)
        self.setMinimumHeight(100)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # 图标和标题
        header = QHBoxLayout()
        if icon:
            icon_label = QLabel(icon)
            icon_label.setStyleSheet(f"font-size: 24px; color: {color};")
            header.addWidget(icon_label)
        
        title_label = QLabel(title)
        title_label.setStyleSheet("color: #666; font-size: 14px;")
        header.addWidget(title_label)
        header.addStretch()
        layout.addLayout(header)
        
        # 数值
        self.value_label = QLabel(value)
        self.value_label.setStyleSheet(f"color: {color}; font-size: 28px; font-weight: bold;")
        layout.addWidget(self.value_label)
    
    def set_value(self, value: str):
        self.value_label.setText(value)


class StatsPage(QWidget):
    """学习统计页面"""
    
    def __init__(self, storage: StorageService):
        super().__init__()
        self.storage = storage
        self.stats_service = StatsService(storage)
        self._setup_ui()
        self.refresh()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # 标题
        title = QLabel("📊 学习统计")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #2c3e50;")
        layout.addWidget(title)
        
        # 今日概览
        today_group = QGroupBox("📅 今日概览")
        today_group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
        """)
        today_layout = QHBoxLayout(today_group)
        today_layout.setSpacing(15)
        
        self.card_added = StatCard("新增单词", "0", "📝", "#27ae60")
        self.card_reviewed = StatCard("复习单词", "0", "📖", "#3498db")
        self.card_spelling = StatCard("拼写练习", "0", "✏️", "#9b59b6")
        self.card_accuracy = StatCard("正确率", "0%", "🎯", "#e74c3c")
        
        today_layout.addWidget(self.card_added)
        today_layout.addWidget(self.card_reviewed)
        today_layout.addWidget(self.card_spelling)
        today_layout.addWidget(self.card_accuracy)
        
        layout.addWidget(today_group)
        
        # 总体统计
        overall_group = QGroupBox("📈 总体统计")
        overall_group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
        """)
        overall_layout = QHBoxLayout(overall_group)
        overall_layout.setSpacing(15)
        
        self.card_total_words = StatCard("总单词数", "0", "📚", "#2c3e50")
        self.card_total_groups = StatCard("近形词组", "0", "🔗", "#16a085")
        self.card_total_reviews = StatCard("总复习次数", "0", "🔄", "#f39c12")
        self.card_streak = StatCard("连续学习", "0天", "🔥", "#e74c3c")
        
        overall_layout.addWidget(self.card_total_words)
        overall_layout.addWidget(self.card_total_groups)
        overall_layout.addWidget(self.card_total_reviews)
        overall_layout.addWidget(self.card_streak)
        
        layout.addWidget(overall_group)
        
        # 每日目标
        goal_group = QGroupBox("🎯 每日目标")
        goal_group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
        """)
        goal_layout = QVBoxLayout(goal_group)
        
        # 目标设置
        setting_layout = QHBoxLayout()
        setting_layout.addWidget(QLabel("每日新增单词目标:"))
        self.spin_goal = QSpinBox()
        self.spin_goal.setRange(1, 100)
        self.spin_goal.setValue(10)
        setting_layout.addWidget(self.spin_goal)
        
        btn_save = QPushButton("保存目标")
        btn_save.clicked.connect(self._save_goal)
        setting_layout.addWidget(btn_save)
        setting_layout.addStretch()
        goal_layout.addLayout(setting_layout)
        
        # 进度条
        progress_layout = QHBoxLayout()
        progress_layout.addWidget(QLabel("今日进度:"))
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #e0e0e0;
                border-radius: 5px;
                text-align: center;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #27ae60;
                border-radius: 3px;
            }
        """)
        progress_layout.addWidget(self.progress_bar)
        self.label_progress = QLabel("0/10")
        progress_layout.addWidget(self.label_progress)
        goal_layout.addLayout(progress_layout)
        
        layout.addWidget(goal_group)
        
        # 最近7天趋势
        trend_group = QGroupBox("📆 最近7天")
        trend_group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
        """)
        trend_layout = QHBoxLayout(trend_group)
        
        self.day_labels = []
        for i in range(7):
            day_widget = QWidget()
            day_layout = QVBoxLayout(day_widget)
            day_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            date = datetime.now() - timedelta(days=6-i)
            day_name = ["一", "二", "三", "四", "五", "六", "日"][date.weekday()]
            
            name_label = QLabel(f"周{day_name}")
            name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_label.setStyleSheet("color: #666;")
            day_layout.addWidget(name_label)
            
            count_label = QLabel("0")
            count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            count_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #3498db;")
            day_layout.addWidget(count_label)
            
            self.day_labels.append(count_label)
            trend_layout.addWidget(day_widget)
        
        layout.addWidget(trend_group)
        
        layout.addStretch()
    
    def refresh(self):
        """刷新统计数据"""
        stats = self.stats_service.get_overall_stats()
        
        # 今日统计
        today = stats.today_stats
        self.card_added.set_value(str(today.words_added))
        self.card_reviewed.set_value(str(today.words_reviewed))
        self.card_spelling.set_value(str(today.spelling_practiced))
        self.card_accuracy.set_value(f"{today.accuracy}%")
        
        # 总体统计
        self.card_total_words.set_value(str(stats.total_words))
        self.card_total_groups.set_value(str(stats.total_groups))
        self.card_total_reviews.set_value(str(stats.total_reviews))
        self.card_streak.set_value(f"{stats.streak_days}天")
        
        # 每日目标
        goal = int(self.stats_service.get_setting("daily_goal", "10"))
        self.spin_goal.setValue(goal)
        
        progress = min(today.words_added * 100 // goal, 100) if goal > 0 else 0
        self.progress_bar.setValue(progress)
        self.label_progress.setText(f"{today.words_added}/{goal}")
        
        # 最近7天
        if stats.weekly_stats:
            for i, day_stats in enumerate(reversed(stats.weekly_stats)):
                total = day_stats.words_added + day_stats.words_reviewed + day_stats.spelling_practiced
                self.day_labels[i].setText(str(total))
    
    def _save_goal(self):
        """保存每日目标"""
        goal = self.spin_goal.value()
        self.stats_service.set_setting("daily_goal", str(goal))
        self.refresh()
        QMessageBox.information(self, "成功", f"每日目标已设置为 {goal} 个单词")
