"""近形词组数据模型"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ConfusableGroup:
    """近形词组数据模型"""
    id: int
    word_ids: list[int] = field(default_factory=list)
    distinction_note: Optional[str] = None
    created_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: tuple, word_ids: list[int] = None) -> 'ConfusableGroup':
        """从数据库行创建ConfusableGroup对象"""
        return cls(
            id=row[0],
            distinction_note=row[1],
            created_at=datetime.fromisoformat(row[2]) if row[2] else None,
            word_ids=word_ids or [],
        )


@dataclass
class DiffResult:
    """差异对比结果"""
    word1: str
    word2: str
    diff_positions1: list[int] = field(default_factory=list)  # word1中的差异位置
    diff_positions2: list[int] = field(default_factory=list)  # word2中的差异位置
