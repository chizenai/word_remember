"""近形词关联器"""
from dataclasses import dataclass, field
from typing import Optional

from src.models.word import Word
from src.models.confusable_group import ConfusableGroup, DiffResult
from src.services.storage_service import StorageService
from src.utils.errors import GroupNotFoundError, WordNotFoundError


@dataclass
class ComparisonData:
    """对比视图数据"""
    group: ConfusableGroup
    words: list[Word] = field(default_factory=list)
    diffs: list[DiffResult] = field(default_factory=list)


class ConfusableLinker:
    """近形词关联器"""
    
    def __init__(self, storage: StorageService = None):
        self.storage = storage or StorageService()
    
    def create_group(
        self,
        word_ids: list[int],
        distinction_note: str = None
    ) -> ConfusableGroup:
        """
        创建近形词组
        至少需要2个单词
        """
        if len(word_ids) < 2:
            raise ValueError("近形词组至少需要2个单词")
        
        # 验证所有单词存在
        for word_id in word_ids:
            if not self._word_exists(word_id):
                raise WordNotFoundError(word_id)
        
        # 创建词组
        sql = "INSERT INTO confusable_groups (distinction_note) VALUES (?)"
        self.storage.execute(sql, (distinction_note,))
        group_id = self.storage.get_last_insert_id()
        
        # 添加关联
        sql = "INSERT INTO group_words (group_id, word_id) VALUES (?, ?)"
        for word_id in word_ids:
            self.storage.execute(sql, (group_id, word_id))
        
        self.storage.commit()
        return self.get_group(group_id)
    
    def add_to_group(self, group_id: int, word_id: int) -> ConfusableGroup:
        """向词组添加单词"""
        if not self._group_exists(group_id):
            raise GroupNotFoundError(group_id)
        if not self._word_exists(word_id):
            raise WordNotFoundError(word_id)
        
        # 检查是否已在词组中
        sql = "SELECT 1 FROM group_words WHERE group_id = ? AND word_id = ?"
        if self.storage.fetch_one(sql, (group_id, word_id)):
            return self.get_group(group_id)  # 已存在，直接返回
        
        sql = "INSERT INTO group_words (group_id, word_id) VALUES (?, ?)"
        self.storage.execute(sql, (group_id, word_id))
        self.storage.commit()
        return self.get_group(group_id)
    
    def remove_from_group(self, group_id: int, word_id: int) -> bool:
        """从词组移除单词（保留单词本身）"""
        if not self._group_exists(group_id):
            raise GroupNotFoundError(group_id)
        
        sql = "DELETE FROM group_words WHERE group_id = ? AND word_id = ?"
        self.storage.execute(sql, (group_id, word_id))
        self.storage.commit()
        
        # 如果词组只剩1个或0个单词，删除整个词组
        sql = "SELECT COUNT(*) FROM group_words WHERE group_id = ?"
        row = self.storage.fetch_one(sql, (group_id,))
        if row and row[0] < 2:
            self.delete_group(group_id)
        
        return True
    
    def delete_group(self, group_id: int) -> bool:
        """删除整个词组（保留单词）"""
        if not self._group_exists(group_id):
            raise GroupNotFoundError(group_id)
        
        # 外键约束会自动删除 group_words 中的关联
        sql = "DELETE FROM confusable_groups WHERE id = ?"
        self.storage.execute(sql, (group_id,))
        self.storage.commit()
        return True
    
    def update_distinction_note(self, group_id: int, note: str) -> ConfusableGroup:
        """更新区分说明"""
        if not self._group_exists(group_id):
            raise GroupNotFoundError(group_id)
        
        sql = "UPDATE confusable_groups SET distinction_note = ? WHERE id = ?"
        self.storage.execute(sql, (note, group_id))
        self.storage.commit()
        return self.get_group(group_id)
    
    def get_group(self, group_id: int) -> Optional[ConfusableGroup]:
        """获取词组详情"""
        sql = "SELECT id, distinction_note, created_at FROM confusable_groups WHERE id = ?"
        row = self.storage.fetch_one(sql, (group_id,))
        if not row:
            return None
        
        # 获取关联的单词ID
        word_ids = self._get_group_word_ids(group_id)
        return ConfusableGroup.from_row(row, word_ids)
    
    def get_confusables_for_word(self, word_id: int) -> list[ConfusableGroup]:
        """获取单词的所有近形词组"""
        sql = """
            SELECT DISTINCT g.id, g.distinction_note, g.created_at
            FROM confusable_groups g
            JOIN group_words gw ON g.id = gw.group_id
            WHERE gw.word_id = ?
        """
        rows = self.storage.fetch_all(sql, (word_id,))
        
        groups = []
        for row in rows:
            word_ids = self._get_group_word_ids(row[0])
            groups.append(ConfusableGroup.from_row(row, word_ids))
        return groups
    
    def get_all_groups(self, limit: int = 100, offset: int = 0) -> list[ConfusableGroup]:
        """获取所有近形词组"""
        sql = """
            SELECT id, distinction_note, created_at
            FROM confusable_groups
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        rows = self.storage.fetch_all(sql, (limit, offset))
        
        groups = []
        for row in rows:
            word_ids = self._get_group_word_ids(row[0])
            groups.append(ConfusableGroup.from_row(row, word_ids))
        return groups
    
    def get_group_count(self) -> int:
        """获取词组总数"""
        sql = "SELECT COUNT(*) FROM confusable_groups"
        row = self.storage.fetch_one(sql)
        return row[0] if row else 0
    
    def get_words_in_group(self, group_id: int) -> list[Word]:
        """获取词组中的所有单词"""
        sql = """
            SELECT w.id, w.spelling, w.definition, w.phonetic, w.example, 
                   w.created_at, w.updated_at
            FROM words w
            JOIN group_words gw ON w.id = gw.word_id
            WHERE gw.group_id = ?
            ORDER BY w.spelling
        """
        rows = self.storage.fetch_all(sql, (group_id,))
        return [Word.from_row(row) for row in rows]
    
    def _get_group_word_ids(self, group_id: int) -> list[int]:
        """获取词组中的单词ID列表"""
        sql = "SELECT word_id FROM group_words WHERE group_id = ?"
        rows = self.storage.fetch_all(sql, (group_id,))
        return [row[0] for row in rows]
    
    def _word_exists(self, word_id: int) -> bool:
        """检查单词是否存在"""
        sql = "SELECT 1 FROM words WHERE id = ?"
        return self.storage.fetch_one(sql, (word_id,)) is not None
    
    def _group_exists(self, group_id: int) -> bool:
        """检查词组是否存在"""
        sql = "SELECT 1 FROM confusable_groups WHERE id = ?"
        return self.storage.fetch_one(sql, (group_id,)) is not None

    def compute_diff(self, word1: str, word2: str) -> DiffResult:
        """
        计算两个单词的拼写差异
        使用逐字符比较，标记不同位置
        """
        diff_positions1 = []
        diff_positions2 = []
        
        max_len = max(len(word1), len(word2))
        
        for i in range(max_len):
            char1 = word1[i] if i < len(word1) else None
            char2 = word2[i] if i < len(word2) else None
            
            if char1 != char2:
                if i < len(word1):
                    diff_positions1.append(i)
                if i < len(word2):
                    diff_positions2.append(i)
        
        return DiffResult(
            word1=word1,
            word2=word2,
            diff_positions1=diff_positions1,
            diff_positions2=diff_positions2
        )
    
    def get_comparison_view(self, group_id: int) -> ComparisonData:
        """
        获取近形词对比视图数据
        包含词组信息、所有单词、两两之间的差异
        """
        group = self.get_group(group_id)
        if not group:
            raise GroupNotFoundError(group_id)
        
        words = self.get_words_in_group(group_id)
        
        # 计算两两之间的差异
        diffs = []
        for i in range(len(words)):
            for j in range(i + 1, len(words)):
                diff = self.compute_diff(words[i].spelling, words[j].spelling)
                diffs.append(diff)
        
        return ComparisonData(group=group, words=words, diffs=diffs)
