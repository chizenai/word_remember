"""复习相关数据模型"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from .word import Word
from .confusable_group import ConfusableGroup


@dataclass
class ReviewQuestion:
    """复习题目"""
    definition: str
    correct_word: Word
    options: list[Word] = field(default_factory=list)
    group: Optional[ConfusableGroup] = None


@dataclass
class ReviewSession:
    """复习会话"""
    id: int
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    total_questions: int = 0
    correct_count: int = 0
    wrong_word_ids: list[int] = field(default_factory=list)

    @classmethod
    def from_row(cls, row: tuple) -> 'ReviewSession':
        """从数据库行创建ReviewSession对象"""
        return cls(
            id=row[0],
            started_at=datetime.fromisoformat(row[1]) if row[1] else None,
            ended_at=datetime.fromisoformat(row[2]) if row[2] else None,
            total_questions=row[3] or 0,
            correct_count=row[4] or 0,
        )

    @property
    def accuracy(self) -> float:
        """计算正确率"""
        if self.total_questions == 0:
            return 0.0
        return self.correct_count / self.total_questions


@dataclass
class AnswerResult:
    """答案结果"""
    is_correct: bool
    correct_word: Word
    selected_word: Word
    group: ConfusableGroup
