"""复习引擎"""
import random
from typing import Optional

from src.models.word import Word
from src.models.confusable_group import ConfusableGroup
from src.models.review import ReviewQuestion, ReviewSession, AnswerResult
from src.services.storage_service import StorageService
from src.services.confusable_linker import ConfusableLinker


class ReviewEngine:
    """复习引擎"""
    
    def __init__(self, storage: StorageService = None):
        self.storage = storage or StorageService()
        self.linker = ConfusableLinker(self.storage)
        self._current_session: Optional[ReviewSession] = None
        self._question_queue: list[tuple[ConfusableGroup, Word]] = []
        self._review_mode: str = "confusable"  # "confusable" 或 "all"
    
    def start_session(self, question_count: int = 10, mode: str = "confusable") -> ReviewSession:
        """
        开始复习会话
        
        Args:
            question_count: 题目数量
            mode: 复习模式 "confusable" (近形词) 或 "all" (所有单词)
        """
        # 创建会话记录
        sql = "INSERT INTO review_sessions (total_questions) VALUES (?);"
        self.storage.execute(sql, (question_count,))
        self.storage.commit()
        session_id = self.storage.get_last_insert_id()
        
        # 获取会话
        self._current_session = self._get_session(session_id)
        self._review_mode = mode
        
        # 准备题目队列
        if mode == "all":
            self._prepare_all_words_questions(question_count)
        else:
            self._prepare_questions(question_count)
        
        return self._current_session
    
    def _prepare_questions(self, count: int):
        """准备题目队列，优先选择易错词组"""
        self._question_queue = []
        
        # 获取所有近形词组
        groups = self.linker.get_all_groups(limit=1000)
        if not groups:
            return
        
        # 计算每个词组的错误率
        group_error_rates = []
        for group in groups:
            error_rate = self._get_group_error_rate(group.id)
            group_error_rates.append((group, error_rate))
        
        # 按错误率排序（高错误率优先）
        group_error_rates.sort(key=lambda x: x[1], reverse=True)
        
        # 选择题目
        selected = 0
        while selected < count and group_error_rates:
            # 优先选择高错误率的词组，但也保留一定随机性
            if random.random() < 0.7 and group_error_rates:
                # 70%概率选择错误率最高的
                group, _ = group_error_rates.pop(0)
            else:
                # 30%概率随机选择
                idx = random.randint(0, len(group_error_rates) - 1)
                group, _ = group_error_rates.pop(idx)
            
            # 获取词组中的单词
            words = self.linker.get_words_in_group(group.id)
            if len(words) >= 2:
                # 随机选择一个单词作为正确答案
                correct_word = random.choice(words)
                self._question_queue.append((group, correct_word))
                selected += 1
        
        # 打乱顺序
        random.shuffle(self._question_queue)
    
    def _get_group_error_rate(self, group_id: int) -> float:
        """获取词组的历史错误率"""
        sql = """
            SELECT COUNT(*) as total,
                   SUM(CASE WHEN is_correct = 0 THEN 1 ELSE 0 END) as errors
            FROM review_records
            WHERE group_id = ?
        """
        row = self.storage.fetch_one(sql, (group_id,))
        if row and row[0] > 0:
            return row[1] / row[0]
        return 0.5  # 没有记录时返回中等错误率
    
    def _prepare_all_words_questions(self, count: int):
        """准备所有单词的复习题目"""
        self._question_queue = []
        
        # 获取所有单词
        from src.services.word_manager import WordManager
        word_manager = WordManager(self.storage)
        all_words = word_manager.get_all_words(limit=1000)
        
        if not all_words:
            return
        
        # 计算每个单词的错误率
        word_error_rates = []
        for word in all_words:
            error_rate = self._get_word_error_rate(word.id)
            word_error_rates.append((word, error_rate))
        
        # 按错误率排序（高错误率优先）
        word_error_rates.sort(key=lambda x: x[1], reverse=True)
        
        # 选择题目
        selected = 0
        temp_words = word_error_rates.copy()
        
        while selected < count and temp_words:
            # 优先选择高错误率的单词，但也保留一定随机性
            if random.random() < 0.7 and temp_words:
                # 70%概率选择错误率最高的
                correct_word, _ = temp_words.pop(0)
            else:
                # 30%概率随机选择
                idx = random.randint(0, len(temp_words) - 1)
                correct_word, _ = temp_words.pop(idx)
            
            # 为这个单词准备选项（包括正确答案和干扰项）
            options = self._get_distractor_words(correct_word, all_words, 3)  # 3个干扰项
            random.shuffle(options)  # 随机排序选项
            
            # 为这个单词创建一个虚拟的group（因为题目结构需要group）
            # 这里我们使用None作为group，表示是单独的单词
            self._question_queue.append((None, correct_word, options))
            selected += 1
        
        # 打乱顺序
        random.shuffle(self._question_queue)
    
    def _get_distractor_words(self, correct_word: Word, all_words: list[Word], count: int) -> list[Word]:
        """获取干扰单词"""
        # 过滤掉正确单词
        other_words = [word for word in all_words if word.id != correct_word.id]
        
        if not other_words:
            return [correct_word]
        
        # 按与正确单词的相似度排序
        def get_similarity(word: Word) -> float:
            # 简单的相似度计算：长度差异和字符差异
            len_diff = abs(len(word.spelling) - len(correct_word.spelling))
            min_len = min(len(word.spelling), len(correct_word.spelling))
            char_diff = sum(1 for a, b in zip(word.spelling, correct_word.spelling) if a != b)
            return len_diff + (char_diff / min_len if min_len > 0 else 0)
        
        other_words.sort(key=get_similarity)
        
        # 选择前count个最相似的单词作为干扰项
        distractors = other_words[:count]
        
        # 确保返回的列表包含正确答案
        result = [correct_word] + distractors
        return result[:count + 1]  # 确保至少有一个选项
    
    def _get_word_error_rate(self, word_id: int) -> float:
        """获取单词的历史错误率"""
        sql = """
            SELECT COUNT(*) as total,
                   SUM(CASE WHEN is_correct = 0 THEN 1 ELSE 0 END) as errors
            FROM review_records
            WHERE word_id = ?
        """
        row = self.storage.fetch_one(sql, (word_id,))
        if row and row[0] > 0:
            return row[1] / row[0]
        return 0.5  # 没有记录时返回中等错误率
    
    def get_next_question(self) -> Optional[ReviewQuestion]:
        """获取下一道题目"""
        if not self._question_queue:
            return None
        
        if len(self._question_queue[0]) == 3:
            # 所有单词模式：包含 options
            group, correct_word, options = self._question_queue.pop(0)
        else:
            # 近形词模式：传统格式
            group, correct_word = self._question_queue.pop(0)
            if group:
                # 近形词模式：使用词组中的单词作为选项
                options = self.linker.get_words_in_group(group.id)
            else:
                # 所有单词模式：只使用当前单词作为选项
                options = [correct_word]
        
        return ReviewQuestion(
            definition=correct_word.definition,
            correct_word=correct_word,
            options=options,
            group=group
        )
    
    def submit_answer(
        self,
        question: ReviewQuestion,
        selected_word_id: int
    ) -> AnswerResult:
        """提交答案，返回判断结果"""
        is_correct = selected_word_id == question.correct_word.id
        
        # 找到选择的单词
        selected_word = None
        for word in question.options:
            if word.id == selected_word_id:
                selected_word = word
                break
        
        if selected_word is None:
            selected_word = question.correct_word  # 防御性处理
        
        # 记录答题结果
        if self._current_session:
            sql = """
                INSERT INTO review_records (session_id, word_id, group_id, is_correct)
                VALUES (?, ?, ?, ?)
            """
            group_id = question.group.id if question.group else None  # 所有单词模式使用 NULL 作为 group_id
            self.storage.execute(sql, (
                self._current_session.id,
                question.correct_word.id,
                group_id,
                is_correct
            ))
            
            # 更新会话统计
            if is_correct:
                sql = "UPDATE review_sessions SET correct_count = correct_count + 1 WHERE id = ?"
            else:
                self._current_session.wrong_word_ids.append(question.correct_word.id)
            self.storage.execute(
                "UPDATE review_sessions SET correct_count = correct_count + ? WHERE id = ?",
                (1 if is_correct else 0, self._current_session.id)
            )
            self.storage.commit()
        
        return AnswerResult(
            is_correct=is_correct,
            correct_word=question.correct_word,
            selected_word=selected_word,
            group=question.group
        )
    
    def end_session(self) -> Optional[ReviewSession]:
        """结束复习会话"""
        if not self._current_session:
            return None
        
        sql = "UPDATE review_sessions SET ended_at = CURRENT_TIMESTAMP WHERE id = ?"
        self.storage.execute(sql, (self._current_session.id,))
        self.storage.commit()
        
        session = self._get_session(self._current_session.id)
        self._current_session = None
        self._question_queue = []
        return session
    
    def _get_session(self, session_id: int) -> Optional[ReviewSession]:
        """获取会话详情"""
        sql = """
            SELECT id, started_at, ended_at, total_questions, correct_count
            FROM review_sessions WHERE id = ?
        """
        row = self.storage.fetch_one(sql, (session_id,))
        return ReviewSession.from_row(row) if row else None
    
    def get_remaining_count(self) -> int:
        """获取剩余题目数"""
        return len(self._question_queue)
    
    @property
    def current_session(self) -> Optional[ReviewSession]:
        """获取当前会话"""
        return self._current_session

    def get_history(self, limit: int = 20) -> list[ReviewSession]:
        """获取复习历史"""
        sql = """
            SELECT id, started_at, ended_at, total_questions, correct_count
            FROM review_sessions
            WHERE ended_at IS NOT NULL
            ORDER BY started_at DESC
            LIMIT ?
        """
        rows = self.storage.fetch_all(sql, (limit,))
        return [ReviewSession.from_row(row) for row in rows]
    
    def get_error_prone_words(self, limit: int = 10) -> list[tuple[Word, float]]:
        """
        获取易错单词列表
        返回 (单词, 错误率) 的列表
        """
        sql = """
            SELECT w.id, w.spelling, w.definition, w.phonetic, w.example,
                   w.created_at, w.updated_at,
                   COUNT(*) as total,
                   SUM(CASE WHEN rr.is_correct = 0 THEN 1 ELSE 0 END) as errors
            FROM words w
            JOIN review_records rr ON w.id = rr.word_id
            GROUP BY w.id
            HAVING total >= 2
            ORDER BY (errors * 1.0 / total) DESC
            LIMIT ?
        """
        rows = self.storage.fetch_all(sql, (limit,))
        
        result = []
        for row in rows:
            word = Word.from_row(row[:7])
            total = row[7]
            errors = row[8]
            error_rate = errors / total if total > 0 else 0
            result.append((word, error_rate))
        
        return result
    
    def get_session_details(self, session_id: int) -> dict:
        """获取会话详细信息，包括答题记录"""
        session = self._get_session(session_id)
        if not session:
            return None
        
        sql = """
            SELECT w.id, w.spelling, w.definition, w.phonetic, w.example,
                   w.created_at, w.updated_at, rr.is_correct
            FROM review_records rr
            JOIN words w ON rr.word_id = w.id
            WHERE rr.session_id = ?
            ORDER BY rr.answered_at
        """
        rows = self.storage.fetch_all(sql, (session_id,))
        
        records = []
        for row in rows:
            word = Word.from_row(row[:7])
            records.append({
                'word': word,
                'is_correct': bool(row[7])
            })
        
        return {
            'session': session,
            'records': records
        }
