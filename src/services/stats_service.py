"""学习统计服务"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from src.services.storage_service import StorageService


@dataclass
class DailyStats:
    """每日统计"""
    date: str
    words_added: int = 0
    words_reviewed: int = 0
    spelling_practiced: int = 0
    correct_count: int = 0
    
    @property
    def accuracy(self) -> int:
        total = self.words_reviewed + self.spelling_practiced
        if total == 0:
            return 0
        return self.correct_count * 100 // total


@dataclass
class OverallStats:
    """总体统计"""
    total_words: int = 0
    total_groups: int = 0
    total_reviews: int = 0
    streak_days: int = 0
    today_stats: Optional[DailyStats] = None
    weekly_stats: list = None


class StatsService:
    """学习统计服务"""
    
    def __init__(self, storage: StorageService):
        self.storage = storage
    
    def get_today_stats(self) -> DailyStats:
        """获取今日统计"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        sql = "SELECT * FROM learning_stats WHERE date = ?"
        row = self.storage.fetch_one(sql, (today,))
        
        if row:
            return DailyStats(
                date=row[1],
                words_added=row[2],
                words_reviewed=row[3],
                spelling_practiced=row[4],
                correct_count=row[5]
            )
        return DailyStats(date=today)
    
    def get_overall_stats(self) -> OverallStats:
        """获取总体统计"""
        # 总单词数
        total_words = self.storage.fetch_one("SELECT COUNT(*) FROM words")[0]
        
        # 总近形词组数
        total_groups = self.storage.fetch_one("SELECT COUNT(*) FROM confusable_groups")[0]
        
        # 总复习次数
        total_reviews = self.storage.fetch_one("SELECT COUNT(*) FROM review_records")[0]
        
        # 连续学习天数
        streak_days = self._calculate_streak()
        
        # 今日统计
        today_stats = self.get_today_stats()
        
        # 最近7天统计
        weekly_stats = self._get_weekly_stats()
        
        return OverallStats(
            total_words=total_words,
            total_groups=total_groups,
            total_reviews=total_reviews,
            streak_days=streak_days,
            today_stats=today_stats,
            weekly_stats=weekly_stats
        )
    
    def _calculate_streak(self) -> int:
        """计算连续学习天数"""
        sql = """
        SELECT DISTINCT date FROM learning_stats 
        WHERE words_added > 0 OR words_reviewed > 0 OR spelling_practiced > 0
        ORDER BY date DESC
        """
        rows = self.storage.fetch_all(sql)
        
        if not rows:
            return 0
        
        streak = 0
        today = datetime.now().date()
        
        for row in rows:
            date = datetime.strptime(row[0], "%Y-%m-%d").date()
            expected = today - timedelta(days=streak)
            
            if date == expected:
                streak += 1
            elif date == expected - timedelta(days=1) and streak == 0:
                # 今天还没学习，但昨天学了
                streak = 1
                today = date + timedelta(days=1)
            else:
                break
        
        return streak
    
    def _get_weekly_stats(self) -> list[DailyStats]:
        """获取最近7天统计"""
        today = datetime.now()
        stats = []
        
        for i in range(7):
            date = (today - timedelta(days=i)).strftime("%Y-%m-%d")
            sql = "SELECT * FROM learning_stats WHERE date = ?"
            row = self.storage.fetch_one(sql, (date,))
            
            if row:
                stats.append(DailyStats(
                    date=row[1],
                    words_added=row[2],
                    words_reviewed=row[3],
                    spelling_practiced=row[4],
                    correct_count=row[5]
                ))
            else:
                stats.append(DailyStats(date=date))
        
        return stats
    
    def record_word_added(self, count: int = 1):
        """记录添加单词"""
        self._update_today_stats("words_added", count)
    
    def record_review(self, correct: bool):
        """记录复习"""
        self._update_today_stats("words_reviewed", 1)
        if correct:
            self._update_today_stats("correct_count", 1)
    
    def record_spelling(self, correct: bool):
        """记录拼写练习"""
        self._update_today_stats("spelling_practiced", 1)
        if correct:
            self._update_today_stats("correct_count", 1)
    
    def _update_today_stats(self, field: str, increment: int):
        """更新今日统计"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        # 尝试插入或更新
        sql = f"""
        INSERT INTO learning_stats (date, {field})
        VALUES (?, ?)
        ON CONFLICT(date) DO UPDATE SET {field} = {field} + ?
        """
        self.storage.execute(sql, (today, increment, increment))
        self.storage.commit()
    
    def get_setting(self, key: str, default: str = "") -> str:
        """获取设置"""
        sql = "SELECT value FROM user_settings WHERE key = ?"
        row = self.storage.fetch_one(sql, (key,))
        return row[0] if row else default
    
    def set_setting(self, key: str, value: str):
        """保存设置"""
        sql = """
        INSERT INTO user_settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = ?
        """
        self.storage.execute(sql, (key, value, value))
        self.storage.commit()
