"""存储服务 - SQLite数据库管理"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Optional

from src.utils.errors import DatabaseError


class StorageService:
    """存储服务 - 单例模式"""
    
    _instance: Optional['StorageService'] = None
    _initialized: bool = False
    
    def __new__(cls, db_path: str = "vocabulary.db"):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, db_path: str = "vocabulary.db"):
        if StorageService._initialized:
            return
        self.db_path = db_path
        self._connection: Optional[sqlite3.Connection] = None
        StorageService._initialized = True
    
    @classmethod
    def reset(cls):
        """重置单例（仅用于测试）"""
        if cls._instance and cls._instance._connection:
            cls._instance._connection.close()
        cls._instance = None
        cls._initialized = False
    
    @property
    def connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        if self._connection is None:
            self._connection = sqlite3.connect(self.db_path)
            self._connection.row_factory = sqlite3.Row
            # 启用外键约束
            self._connection.execute("PRAGMA foreign_keys = ON")
        return self._connection
    
    def close(self):
        """关闭数据库连接"""
        if self._connection:
            self._connection.close()
            self._connection = None
    
    def initialize_schema(self) -> bool:
        """初始化数据库表结构"""
        schema_sql = """
        -- 单词表
        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            spelling TEXT NOT NULL UNIQUE,
            definition TEXT NOT NULL,
            phonetic TEXT,
            example TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- 近形词组表
        CREATE TABLE IF NOT EXISTS confusable_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            distinction_note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- 近形词组-单词关联表（多对多）
        CREATE TABLE IF NOT EXISTS group_words (
            group_id INTEGER NOT NULL,
            word_id INTEGER NOT NULL,
            PRIMARY KEY (group_id, word_id),
            FOREIGN KEY (group_id) REFERENCES confusable_groups(id) ON DELETE CASCADE,
            FOREIGN KEY (word_id) REFERENCES words(id) ON DELETE CASCADE
        );

        -- 复习会话表
        CREATE TABLE IF NOT EXISTS review_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ended_at TIMESTAMP,
            total_questions INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0
        );

        -- 复习记录表
        CREATE TABLE IF NOT EXISTS review_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            word_id INTEGER NOT NULL,
            group_id INTEGER,
            is_correct BOOLEAN NOT NULL,
            answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES review_sessions(id) ON DELETE CASCADE,
            FOREIGN KEY (word_id) REFERENCES words(id) ON DELETE CASCADE,
            FOREIGN KEY (group_id) REFERENCES confusable_groups(id) ON DELETE CASCADE
        );

        -- 索引优化
        CREATE INDEX IF NOT EXISTS idx_words_spelling ON words(spelling);
        CREATE INDEX IF NOT EXISTS idx_review_records_word ON review_records(word_id);
        CREATE INDEX IF NOT EXISTS idx_review_records_session ON review_records(session_id);
        
        -- 拼写练习进度表
        CREATE TABLE IF NOT EXISTS spelling_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_group TEXT NOT NULL,
            word_id INTEGER NOT NULL,
            is_correct BOOLEAN DEFAULT 0,
            user_input TEXT,
            practiced_at TIMESTAMP,
            UNIQUE(date_group, word_id),
            FOREIGN KEY (word_id) REFERENCES words(id) ON DELETE CASCADE
        );
        
        CREATE INDEX IF NOT EXISTS idx_spelling_progress_date ON spelling_progress(date_group);
        
        -- 学习统计表
        CREATE TABLE IF NOT EXISTS learning_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL UNIQUE,
            words_added INTEGER DEFAULT 0,
            words_reviewed INTEGER DEFAULT 0,
            spelling_practiced INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0
        );
        
        -- 用户设置表
        CREATE TABLE IF NOT EXISTS user_settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        
        -- 练习会话表（支持多种练习模式）
        CREATE TABLE IF NOT EXISTS practice_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            practice_type TEXT NOT NULL,  -- spelling, flashcard, listening, fill_blank
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ended_at TIMESTAMP,
            total_questions INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0
        );
        
        -- 练习记录表
        CREATE TABLE IF NOT EXISTS practice_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            word_id INTEGER NOT NULL,
            practice_type TEXT NOT NULL,
            is_correct BOOLEAN NOT NULL,
            user_input TEXT,
            time_spent INTEGER,  -- 毫秒
            answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES practice_sessions(id) ON DELETE CASCADE,
            FOREIGN KEY (word_id) REFERENCES words(id) ON DELETE CASCADE
        );
        
        CREATE INDEX IF NOT EXISTS idx_practice_sessions_type ON practice_sessions(practice_type);
        CREATE INDEX IF NOT EXISTS idx_practice_records_word ON practice_records(word_id);
        CREATE INDEX IF NOT EXISTS idx_practice_records_session ON practice_records(session_id);
        """
        try:
            cursor = self.connection.cursor()
            cursor.executescript(schema_sql)
            self.connection.commit()
            return True
        except sqlite3.Error as e:
            raise DatabaseError("initialize_schema", str(e))
    
    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        """执行SQL语句"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(sql, params)
            return cursor
        except sqlite3.Error as e:
            raise DatabaseError("execute", str(e))
    
    def execute_many(self, sql: str, params_list: list[tuple]) -> sqlite3.Cursor:
        """批量执行SQL语句"""
        try:
            cursor = self.connection.cursor()
            cursor.executemany(sql, params_list)
            return cursor
        except sqlite3.Error as e:
            raise DatabaseError("execute_many", str(e))
    
    def fetch_one(self, sql: str, params: tuple = ()) -> Optional[tuple]:
        """查询单条记录"""
        cursor = self.execute(sql, params)
        row = cursor.fetchone()
        return tuple(row) if row else None
    
    def fetch_all(self, sql: str, params: tuple = ()) -> list[tuple]:
        """查询多条记录"""
        cursor = self.execute(sql, params)
        return [tuple(row) for row in cursor.fetchall()]
    
    def commit(self):
        """提交事务"""
        self.connection.commit()
    
    def rollback(self):
        """回滚事务"""
        self.connection.rollback()
    
    @contextmanager
    def transaction(self):
        """事务上下文管理器"""
        try:
            yield self
            self.commit()
        except Exception as e:
            self.rollback()
            raise
    
    def get_last_insert_id(self) -> int:
        """获取最后插入的ID"""
        cursor = self.execute("SELECT last_insert_rowid()")
        return cursor.fetchone()[0]
