"""数据导入器"""
import json
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

from src.models.word import Word
from src.services.storage_service import StorageService
from src.services.word_manager import WordManager
from src.utils.errors import ImportFileError, WordExistsError


class DuplicateStrategy(Enum):
    """重复处理策略"""
    SKIP = "skip"           # 跳过重复
    OVERWRITE = "overwrite" # 覆盖
    MERGE = "merge"         # 合并（保留两者释义）


@dataclass
class ImportPreview:
    """导入预览"""
    words: list[dict] = field(default_factory=list)
    duplicate_count: int = 0
    new_count: int = 0
    duplicates: list[str] = field(default_factory=list)


@dataclass
class ImportResult:
    """导入结果"""
    success_count: int = 0
    skip_count: int = 0
    overwrite_count: int = 0
    merge_count: int = 0
    error_count: int = 0
    errors: list[str] = field(default_factory=list)


class DataImporter:
    """数据导入器"""
    
    def __init__(self, storage: StorageService = None):
        self.storage = storage or StorageService()
        self.word_manager = WordManager(self.storage)
    
    def parse_bubei_file(self, file_path: str) -> ImportPreview:
        """
        解析不背单词导出文件
        支持多种可能的导出格式
        """
        path = Path(file_path)
        if not path.exists():
            raise ImportFileError(f"文件不存在: {file_path}")
        
        preview = ImportPreview()
        
        try:
            content = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            try:
                content = path.read_text(encoding='gbk')
            except:
                raise ImportFileError("无法识别文件编码，请使用UTF-8或GBK编码")
        
        # 尝试解析为JSON格式
        if content.strip().startswith('{') or content.strip().startswith('['):
            return self._parse_json_format(content, preview)
        
        # 尝试解析为文本格式（每行一个单词）
        return self._parse_text_format(content, preview)
    
    def _parse_json_format(self, content: str, preview: ImportPreview) -> ImportPreview:
        """解析JSON格式"""
        try:
            data = json.loads(content)
            
            # 处理数组格式
            if isinstance(data, list):
                words_data = data
            # 处理对象格式（可能有words字段）
            elif isinstance(data, dict):
                words_data = data.get('words', data.get('data', [data]))
            else:
                raise ImportFileError("无法识别的JSON结构")
            
            for item in words_data:
                if isinstance(item, dict):
                    word_info = {
                        'spelling': item.get('word', item.get('spelling', '')),
                        'definition': item.get('trans', item.get('definition', item.get('meaning', ''))),
                        'phonetic': item.get('phonetic', item.get('pronunciation', '')),
                        'example': item.get('example', item.get('sentence', ''))
                    }
                elif isinstance(item, str):
                    word_info = {'spelling': item, 'definition': ''}
                else:
                    continue
                
                if word_info['spelling']:
                    self._add_to_preview(word_info, preview)
            
        except json.JSONDecodeError as e:
            raise ImportFileError(f"JSON解析错误: {str(e)}")
        
        return preview
    
    def _parse_text_format(self, content: str, preview: ImportPreview) -> ImportPreview:
        """解析文本格式"""
        lines = content.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # 尝试多种分隔符
            parts = None
            for sep in ['\t', '|', '/', ' - ', '  ']:
                if sep in line:
                    parts = [p.strip() for p in line.split(sep, 1)]
                    break
            
            if parts and len(parts) >= 1:
                word_info = {
                    'spelling': parts[0],
                    'definition': parts[1] if len(parts) > 1 else '',
                    'phonetic': '',
                    'example': ''
                }
            else:
                # 只有单词，没有释义
                word_info = {
                    'spelling': line,
                    'definition': '',
                    'phonetic': '',
                    'example': ''
                }
            
            if word_info['spelling']:
                self._add_to_preview(word_info, preview)
        
        return preview
    
    def _add_to_preview(self, word_info: dict, preview: ImportPreview):
        """添加单词到预览"""
        spelling = word_info['spelling']
        
        # 检查是否重复
        if self.word_manager.word_exists(spelling):
            preview.duplicate_count += 1
            preview.duplicates.append(spelling)
        else:
            preview.new_count += 1
        
        preview.words.append(word_info)
    
    def import_words(
        self,
        preview: ImportPreview,
        strategy: DuplicateStrategy = DuplicateStrategy.SKIP
    ) -> ImportResult:
        """执行导入"""
        result = ImportResult()
        
        for word_info in preview.words:
            spelling = word_info['spelling']
            definition = word_info['definition'] or '暂无释义'
            phonetic = word_info.get('phonetic') or None
            example = word_info.get('example') or None
            
            existing = self.word_manager.get_word_by_spelling(spelling)
            
            if existing:
                if strategy == DuplicateStrategy.SKIP:
                    result.skip_count += 1
                elif strategy == DuplicateStrategy.OVERWRITE:
                    try:
                        self.word_manager.update_word(
                            existing.id,
                            definition=definition,
                            phonetic=phonetic,
                            example=example
                        )
                        result.overwrite_count += 1
                    except Exception as e:
                        result.error_count += 1
                        result.errors.append(f"覆盖 '{spelling}' 失败: {str(e)}")
                elif strategy == DuplicateStrategy.MERGE:
                    try:
                        # 合并释义
                        merged_def = existing.definition
                        if definition and definition not in merged_def:
                            merged_def = f"{merged_def}; {definition}"
                        self.word_manager.update_word(
                            existing.id,
                            definition=merged_def
                        )
                        result.merge_count += 1
                    except Exception as e:
                        result.error_count += 1
                        result.errors.append(f"合并 '{spelling}' 失败: {str(e)}")
            else:
                try:
                    self.word_manager.create_word(spelling, definition, phonetic, example)
                    result.success_count += 1
                except Exception as e:
                    result.error_count += 1
                    result.errors.append(f"创建 '{spelling}' 失败: {str(e)}")
        
        return result

    def export_backup(self, file_path: str) -> bool:
        """
        导出备份文件（JSON格式）
        包含所有单词、近形词组和复习记录
        """
        backup_data = {
            'version': '1.0',
            'words': [],
            'confusable_groups': [],
            'review_sessions': [],
            'review_records': []
        }
        
        # 导出单词
        sql = "SELECT id, spelling, definition, phonetic, example, created_at, updated_at FROM words"
        rows = self.storage.fetch_all(sql)
        for row in rows:
            backup_data['words'].append({
                'id': row[0],
                'spelling': row[1],
                'definition': row[2],
                'phonetic': row[3],
                'example': row[4],
                'created_at': row[5],
                'updated_at': row[6]
            })
        
        # 导出近形词组
        sql = "SELECT id, distinction_note, created_at FROM confusable_groups"
        rows = self.storage.fetch_all(sql)
        for row in rows:
            group_id = row[0]
            # 获取词组中的单词ID
            word_sql = "SELECT word_id FROM group_words WHERE group_id = ?"
            word_rows = self.storage.fetch_all(word_sql, (group_id,))
            word_ids = [r[0] for r in word_rows]
            
            backup_data['confusable_groups'].append({
                'id': group_id,
                'distinction_note': row[1],
                'created_at': row[2],
                'word_ids': word_ids
            })
        
        # 导出复习会话
        sql = "SELECT id, started_at, ended_at, total_questions, correct_count FROM review_sessions"
        rows = self.storage.fetch_all(sql)
        for row in rows:
            backup_data['review_sessions'].append({
                'id': row[0],
                'started_at': row[1],
                'ended_at': row[2],
                'total_questions': row[3],
                'correct_count': row[4]
            })
        
        # 导出复习记录
        sql = "SELECT id, session_id, word_id, group_id, is_correct, answered_at FROM review_records"
        rows = self.storage.fetch_all(sql)
        for row in rows:
            backup_data['review_records'].append({
                'id': row[0],
                'session_id': row[1],
                'word_id': row[2],
                'group_id': row[3],
                'is_correct': bool(row[4]),
                'answered_at': row[5]
            })
        
        # 写入文件
        path = Path(file_path)
        path.write_text(json.dumps(backup_data, ensure_ascii=False, indent=2), encoding='utf-8')
        return True
    
    def import_backup(self, file_path: str) -> ImportResult:
        """
        导入备份文件
        会清空现有数据
        """
        path = Path(file_path)
        if not path.exists():
            raise ImportFileError(f"备份文件不存在: {file_path}")
        
        result = ImportResult()
        
        try:
            content = path.read_text(encoding='utf-8')
            backup_data = json.loads(content)
        except json.JSONDecodeError as e:
            raise ImportFileError(f"备份文件格式错误: {str(e)}")
        
        # 验证版本
        version = backup_data.get('version', '1.0')
        
        with self.storage.transaction():
            # 清空现有数据（按依赖顺序）
            self.storage.execute("DELETE FROM review_records")
            self.storage.execute("DELETE FROM review_sessions")
            self.storage.execute("DELETE FROM group_words")
            self.storage.execute("DELETE FROM confusable_groups")
            self.storage.execute("DELETE FROM words")
            
            # 导入单词
            for word in backup_data.get('words', []):
                sql = """
                    INSERT INTO words (id, spelling, definition, phonetic, example, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """
                self.storage.execute(sql, (
                    word['id'], word['spelling'], word['definition'],
                    word.get('phonetic'), word.get('example'),
                    word.get('created_at'), word.get('updated_at')
                ))
                result.success_count += 1
            
            # 导入近形词组
            for group in backup_data.get('confusable_groups', []):
                sql = "INSERT INTO confusable_groups (id, distinction_note, created_at) VALUES (?, ?, ?)"
                self.storage.execute(sql, (
                    group['id'], group.get('distinction_note'), group.get('created_at')
                ))
                
                # 导入词组关联
                for word_id in group.get('word_ids', []):
                    sql = "INSERT INTO group_words (group_id, word_id) VALUES (?, ?)"
                    self.storage.execute(sql, (group['id'], word_id))
            
            # 导入复习会话
            for session in backup_data.get('review_sessions', []):
                sql = """
                    INSERT INTO review_sessions (id, started_at, ended_at, total_questions, correct_count)
                    VALUES (?, ?, ?, ?, ?)
                """
                self.storage.execute(sql, (
                    session['id'], session.get('started_at'), session.get('ended_at'),
                    session.get('total_questions', 0), session.get('correct_count', 0)
                ))
            
            # 导入复习记录
            for record in backup_data.get('review_records', []):
                sql = """
                    INSERT INTO review_records (id, session_id, word_id, group_id, is_correct, answered_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """
                self.storage.execute(sql, (
                    record['id'], record['session_id'], record['word_id'],
                    record['group_id'], record['is_correct'], record.get('answered_at')
                ))
        
        return result
