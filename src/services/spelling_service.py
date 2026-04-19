"""拼写练习服务 - 管理拼写练习进度"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from src.services.storage_service import StorageService


@dataclass
class SpellingProgress:
    """拼写进度"""
    date_group: str
    word_id: int
    spelling: str
    definition: str
    is_correct: bool = False
    user_input: Optional[str] = None
    practiced_at: Optional[datetime] = None


@dataclass
class DateGroupStats:
    """日期分组统计"""
    date_group: str
    total_words: int
    practiced_count: int
    correct_count: int
    
    @property
    def progress_percent(self) -> int:
        return (self.practiced_count * 100 // self.total_words) if self.total_words > 0 else 0
    
    @property
    def is_completed(self) -> bool:
        return self.practiced_count >= self.total_words


class SpellingService:
    """拼写练习服务"""
    
    def __init__(self, storage: StorageService):
        self.storage = storage
    
    def get_date_groups(self) -> list[DateGroupStats]:
        """获取所有日期分组及其统计信息"""
        # 获取所有单词按日期分组
        sql = """
        SELECT DATE(created_at) as date_group, COUNT(*) as total
        FROM words
        GROUP BY DATE(created_at)
        ORDER BY date_group DESC
        """
        date_totals = self.storage.fetch_all(sql)
        
        result = []
        for date_group, total in date_totals:
            # 获取该日期的练习统计
            stats_sql = """
            SELECT 
                COUNT(*) as practiced,
                SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
            FROM spelling_progress
            WHERE date_group = ? AND practiced_at IS NOT NULL
            """
            stats = self.storage.fetch_one(stats_sql, (date_group,))
            practiced = stats[0] if stats and stats[0] else 0
            correct = stats[1] if stats and stats[1] else 0
            
            result.append(DateGroupStats(
                date_group=date_group,
                total_words=total,
                practiced_count=practiced,
                correct_count=correct
            ))
        
        return result
    
    def get_words_for_date(self, date_group: str, only_unpracticed: bool = False) -> list[SpellingProgress]:
        """获取指定日期的单词列表"""
        if only_unpracticed:
            sql = """
            SELECT w.id, w.spelling, w.definition, 
                   COALESCE(sp.is_correct, 0) as is_correct,
                   sp.user_input, sp.practiced_at
            FROM words w
            LEFT JOIN spelling_progress sp ON w.id = sp.word_id AND sp.date_group = ?
            WHERE DATE(w.created_at) = ? AND (sp.practiced_at IS NULL OR sp.is_correct = 0)
            ORDER BY w.id
            """
        else:
            sql = """
            SELECT w.id, w.spelling, w.definition,
                   COALESCE(sp.is_correct, 0) as is_correct,
                   sp.user_input, sp.practiced_at
            FROM words w
            LEFT JOIN spelling_progress sp ON w.id = sp.word_id AND sp.date_group = ?
            WHERE DATE(w.created_at) = ?
            ORDER BY w.id
            """
        
        rows = self.storage.fetch_all(sql, (date_group, date_group))
        
        return [
            SpellingProgress(
                date_group=date_group,
                word_id=row[0],
                spelling=row[1],
                definition=row[2],
                is_correct=bool(row[3]),
                user_input=row[4],
                practiced_at=datetime.fromisoformat(row[5]) if row[5] else None
            )
            for row in rows
        ]
    
    def save_progress(self, date_group: str, word_id: int, user_input: str, is_correct: bool):
        """保存拼写进度"""
        sql = """
        INSERT INTO spelling_progress (date_group, word_id, user_input, is_correct, practiced_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(date_group, word_id) DO UPDATE SET
            user_input = excluded.user_input,
            is_correct = excluded.is_correct,
            practiced_at = CURRENT_TIMESTAMP
        """
        self.storage.execute(sql, (date_group, word_id, user_input, is_correct))
        self.storage.commit()
    
    def reset_date_progress(self, date_group: str):
        """重置指定日期的练习进度"""
        sql = "DELETE FROM spelling_progress WHERE date_group = ?"
        self.storage.execute(sql, (date_group,))
        self.storage.commit()
    
    def get_date_result(self, date_group: str) -> tuple[int, int, int]:
        """获取指定日期的练习结果 (total, practiced, correct)"""
        # 总数
        total_sql = "SELECT COUNT(*) FROM words WHERE DATE(created_at) = ?"
        total = self.storage.fetch_one(total_sql, (date_group,))[0]
        
        # 已练习和正确数
        stats_sql = """
        SELECT COUNT(*), SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END)
        FROM spelling_progress
        WHERE date_group = ? AND practiced_at IS NOT NULL
        """
        stats = self.storage.fetch_one(stats_sql, (date_group,))
        practiced = stats[0] if stats[0] else 0
        correct = stats[1] if stats[1] else 0
        
        return total, practiced, correct
