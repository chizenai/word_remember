"""单词管理器"""
import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from src.models.word import Word
from src.services.storage_service import StorageService
from src.utils.errors import WordExistsError, WordNotFoundError, InvalidCSVError


@dataclass
class ImportResult:
    """导入结果"""
    success_count: int = 0
    skip_count: int = 0
    error_count: int = 0
    errors: list[str] = field(default_factory=list)


class WordManager:
    """单词管理器"""
    
    def __init__(self, storage: StorageService = None):
        self.storage = storage or StorageService()
    
    def create_word(
        self,
        spelling: str,
        definition: str,
        phonetic: str = None,
        example: str = None
    ) -> Word:
        """
        创建单词
        如果单词已存在则抛出 WordExistsError
        """
        # 检查是否已存在
        existing = self.get_word_by_spelling(spelling)
        if existing:
            raise WordExistsError(spelling)
        
        sql = """
            INSERT INTO words (spelling, definition, phonetic, example)
            VALUES (?, ?, ?, ?)
        """
        self.storage.execute(sql, (spelling, definition, phonetic, example))
        self.storage.commit()
        
        word_id = self.storage.get_last_insert_id()
        return self.get_word(word_id)
    
    def update_word(
        self,
        word_id: int,
        spelling: str = None,
        definition: str = None,
        phonetic: str = None,
        example: str = None
    ) -> Word:
        """
        更新单词信息
        保留近形词关联关系
        """
        word = self.get_word(word_id)
        if not word:
            raise WordNotFoundError(word_id)
        
        # 如果更新拼写，检查是否与其他单词冲突
        if spelling and spelling != word.spelling:
            existing = self.get_word_by_spelling(spelling)
            if existing and existing.id != word_id:
                raise WordExistsError(spelling)
        
        # 构建更新字段
        updates = []
        params = []
        
        if spelling is not None:
            updates.append("spelling = ?")
            params.append(spelling)
        if definition is not None:
            updates.append("definition = ?")
            params.append(definition)
        if phonetic is not None:
            updates.append("phonetic = ?")
            params.append(phonetic)
        if example is not None:
            updates.append("example = ?")
            params.append(example)
        
        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            sql = f"UPDATE words SET {', '.join(updates)} WHERE id = ?"
            params.append(word_id)
            self.storage.execute(sql, tuple(params))
            self.storage.commit()
        
        return self.get_word(word_id)
    
    def delete_word(self, word_id: int) -> bool:
        """
        删除单词
        由于外键约束设置了 ON DELETE CASCADE，关联记录会自动删除
        """
        word = self.get_word(word_id)
        if not word:
            raise WordNotFoundError(word_id)
        
        sql = "DELETE FROM words WHERE id = ?"
        self.storage.execute(sql, (word_id,))
        self.storage.commit()
        return True
    
    def get_word(self, word_id: int) -> Optional[Word]:
        """获取单词详情"""
        sql = """
            SELECT id, spelling, definition, phonetic, example, created_at, updated_at
            FROM words WHERE id = ?
        """
        row = self.storage.fetch_one(sql, (word_id,))
        return Word.from_row(row) if row else None
    
    def get_word_by_spelling(self, spelling: str) -> Optional[Word]:
        """根据拼写获取单词"""
        sql = """
            SELECT id, spelling, definition, phonetic, example, created_at, updated_at
            FROM words WHERE spelling = ?
        """
        row = self.storage.fetch_one(sql, (spelling,))
        return Word.from_row(row) if row else None
    
    def search_words(self, query: str, limit: int = 50) -> list[Word]:
        """
        搜索单词
        支持拼写和释义的模糊匹配
        """
        sql = """
            SELECT id, spelling, definition, phonetic, example, created_at, updated_at
            FROM words
            WHERE spelling LIKE ? OR definition LIKE ?
            ORDER BY spelling
            LIMIT ?
        """
        pattern = f"%{query}%"
        rows = self.storage.fetch_all(sql, (pattern, pattern, limit))
        return [Word.from_row(row) for row in rows]
    
    def get_all_words(self, limit: int = 100, offset: int = 0) -> list[Word]:
        """获取所有单词（分页）"""
        sql = """
            SELECT id, spelling, definition, phonetic, example, created_at, updated_at
            FROM words
            ORDER BY spelling
            LIMIT ? OFFSET ?
        """
        rows = self.storage.fetch_all(sql, (limit, offset))
        return [Word.from_row(row) for row in rows]
    
    def get_words_grouped_by_date(self, limit: int = 1000) -> dict[str, list[Word]]:
        """获取单词按日期分组，最新的在前"""
        sql = """
            SELECT id, spelling, definition, phonetic, example, created_at, updated_at
            FROM words
            ORDER BY created_at DESC
            LIMIT ?
        """
        rows = self.storage.fetch_all(sql, (limit,))
        
        grouped = {}
        for row in rows:
            word = Word.from_row(row)
            if word.created_at:
                date_str = word.created_at.strftime("%Y-%m-%d")
            else:
                date_str = "未知日期"
            
            if date_str not in grouped:
                grouped[date_str] = []
            grouped[date_str].append(word)
        
        return grouped
    
    def get_word_count(self) -> int:
        """获取单词总数"""
        sql = "SELECT COUNT(*) FROM words"
        row = self.storage.fetch_one(sql)
        return row[0] if row else 0
    
    def word_exists(self, spelling: str) -> bool:
        """检查单词是否存在"""
        return self.get_word_by_spelling(spelling) is not None

    def import_from_csv(self, file_path: str, skip_duplicates: bool = True) -> ImportResult:
        """
        从CSV批量导入单词
        CSV格式: spelling,definition,phonetic,example
        第一行为表头（可选）
        
        Args:
            file_path: CSV文件路径
            skip_duplicates: 是否跳过重复单词（否则报错）
        
        Returns:
            ImportResult: 导入结果统计
        """
        result = ImportResult()
        path = Path(file_path)
        
        if not path.exists():
            raise InvalidCSVError(0, f"文件不存在: {file_path}")
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                # 尝试检测是否有表头
                sample = f.read(1024)
                f.seek(0)
                has_header = sample.lower().startswith('spelling') or sample.lower().startswith('单词')
                
                reader = csv.reader(f)
                
                if has_header:
                    next(reader)  # 跳过表头
                    line_offset = 2
                else:
                    line_offset = 1
                
                for line_num, row in enumerate(reader, start=line_offset):
                    if not row or all(cell.strip() == '' for cell in row):
                        continue  # 跳过空行
                    
                    # 验证列数
                    if len(row) < 2:
                        result.error_count += 1
                        result.errors.append(f"第 {line_num} 行: 至少需要拼写和释义两列")
                        continue
                    
                    spelling = row[0].strip()
                    definition = row[1].strip()
                    phonetic = row[2].strip() if len(row) > 2 else None
                    example = row[3].strip() if len(row) > 3 else None
                    
                    # 验证必填字段
                    if not spelling:
                        result.error_count += 1
                        result.errors.append(f"第 {line_num} 行: 单词拼写不能为空")
                        continue
                    
                    if not definition:
                        result.error_count += 1
                        result.errors.append(f"第 {line_num} 行: 单词释义不能为空")
                        continue
                    
                    # 尝试创建单词
                    try:
                        self.create_word(spelling, definition, phonetic, example)
                        result.success_count += 1
                    except WordExistsError:
                        if skip_duplicates:
                            result.skip_count += 1
                        else:
                            result.error_count += 1
                            result.errors.append(f"第 {line_num} 行: 单词 '{spelling}' 已存在")
        
        except UnicodeDecodeError:
            raise InvalidCSVError(0, "文件编码错误，请使用UTF-8编码")
        except csv.Error as e:
            raise InvalidCSVError(0, f"CSV解析错误: {str(e)}")
        
        return result
