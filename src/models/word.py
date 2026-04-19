"""单词数据模型"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Word:
    """单词数据模型"""
    id: int
    spelling: str
    definition: str
    phonetic: Optional[str] = None
    example: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: tuple) -> 'Word':
        """从数据库行创建Word对象"""
        return cls(
            id=row[0],
            spelling=row[1],
            definition=row[2],
            phonetic=row[3],
            example=row[4],
            created_at=datetime.fromisoformat(row[5]) if row[5] else None,
            updated_at=datetime.fromisoformat(row[6]) if row[6] else None,
        )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'spelling': self.spelling,
            'definition': self.definition,
            'phonetic': self.phonetic,
            'example': self.example,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
