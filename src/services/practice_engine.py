"""练习引擎 - 支持多种练习模式"""
import random
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from src.models.word import Word
from src.services.storage_service import StorageService
from src.services.word_manager import WordManager


@dataclass
class PracticeQuestion:
    """练习题目"""
    practice_type: str  # spelling, flashcard, listening, fill_blank
    word: Word
    options: list[Word] = field(default_factory=list)
    question_text: str = ""
    correct_answer: str = ""
    example: Optional[str] = None
    missing_word: Optional[str] = None


@dataclass
class PracticeSession:
    """练习会话"""
    id: int
    practice_type: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    total_questions: int = 0
    correct_count: int = 0
    wrong_word_ids: list[int] = field(default_factory=list)

    @classmethod
    def from_row(cls, row: tuple) -> 'PracticeSession':
        """从数据库行创建PracticeSession对象"""
        return cls(
            id=row[0],
            practice_type=row[1],
            started_at=datetime.fromisoformat(row[2]) if row[2] else None,
            ended_at=datetime.fromisoformat(row[3]) if row[3] else None,
            total_questions=row[4] or 0,
            correct_count=row[5] or 0,
        )

    @property
    def accuracy(self) -> float:
        """计算正确率"""
        if self.total_questions == 0:
            return 0.0
        return self.correct_count / self.total_questions


@dataclass
class PracticeResult:
    """练习结果"""
    is_correct: bool
    correct_answer: str
    user_input: str
    word: Word


class PracticeEngine:
    """练习引擎"""

    PRACTICE_TYPES = {
        "spelling": "拼写练习",
        "flashcard": "闪卡模式",
        "listening": "听力练习",
        "fill_blank": "填空练习"
    }

    def __init__(self, storage: StorageService = None):
        self.storage = storage or StorageService()
        self.word_manager = WordManager(self.storage)
        self._current_session: Optional[PracticeSession] = None
        self._question_queue: list[PracticeQuestion] = []
        self._current_question_index: int = 0

    def start_session(
        self,
        practice_type: str,
        question_count: int = 10,
        mode: str = "all"
    ) -> PracticeSession:
        """
        开始练习会话
        
        Args:
            practice_type: 练习类型
            question_count: 题目数量
            mode: 复习模式 "all" (所有单词) 或 "error_prone" (易错单词)
        """
        if practice_type not in self.PRACTICE_TYPES:
            raise ValueError(f"不支持的练习类型: {practice_type}")

        sql = """
            INSERT INTO practice_sessions (practice_type, total_questions)
            VALUES (?, ?);
        """
        self.storage.execute(sql, (practice_type, question_count))
        self.storage.commit()
        session_id = self.storage.get_last_insert_id()

        self._current_session = self._get_session(session_id)
        self._prepare_questions(practice_type, question_count, mode)
        self._current_question_index = 0

        return self._current_session

    def _prepare_questions(
        self,
        practice_type: str,
        count: int,
        mode: str
    ):
        """准备题目队列"""
        self._question_queue = []

        all_words = self.word_manager.get_all_words(limit=1000)
        if not all_words:
            return

        if mode == "error_prone":
            words = self._get_error_prone_words(all_words, practice_type)
        else:
            words = all_words.copy()

        selected_words = []
        temp_words = words.copy()

        while len(selected_words) < count and temp_words:
            if random.random() < 0.7 and temp_words:
                word = temp_words.pop(0)
            else:
                idx = random.randint(0, len(temp_words) - 1)
                word = temp_words.pop(idx)
            selected_words.append(word)

        for word in selected_words:
            question = self._create_question(practice_type, word, all_words)
            if question:
                self._question_queue.append(question)

        random.shuffle(self._question_queue)

    def _get_error_prone_words(
        self,
        all_words: list[Word],
        practice_type: str
    ) -> list[Word]:
        """获取易错单词列表"""
        sql = """
            SELECT w.id, w.spelling, w.definition, w.phonetic, w.example,
                   w.created_at, w.updated_at,
                   COUNT(*) as total,
                   SUM(CASE WHEN pr.is_correct = 0 THEN 1 ELSE 0 END) as errors
            FROM words w
            LEFT JOIN practice_records pr ON w.id = pr.word_id AND pr.practice_type = ?
            GROUP BY w.id
            ORDER BY (CASE WHEN total > 0 THEN errors * 1.0 / total ELSE 0.5 END) DESC
        """
        rows = self.storage.fetch_all(sql, (practice_type,))

        error_prone_words = []
        for row in rows:
            word = Word.from_row(row[:7])
            error_prone_words.append(word)

        if not error_prone_words:
            return all_words

        return error_prone_words

    def _create_question(
        self,
        practice_type: str,
        word: Word,
        all_words: list[Word]
    ) -> Optional[PracticeQuestion]:
        """创建单个题目"""
        if practice_type == "spelling":
            return PracticeQuestion(
                practice_type="spelling",
                word=word,
                options=[],
                question_text=word.definition,
                correct_answer=word.spelling,
                example=word.example
            )

        elif practice_type == "flashcard":
            return PracticeQuestion(
                practice_type="flashcard",
                word=word,
                options=[],
                question_text=word.spelling,
                correct_answer=word.definition,
                example=word.example
            )

        elif practice_type == "listening":
            distractors = self._get_distractors(word, all_words, 3)
            options = [word] + distractors
            random.shuffle(options)
            return PracticeQuestion(
                practice_type="listening",
                word=word,
                options=options,
                question_text="请听发音并选择正确的单词",
                correct_answer=word.spelling,
                example=word.example
            )

        elif practice_type == "fill_blank":
            if word.example:
                example_with_blank = self._create_fill_blank_example(word.spelling, word.example)
                return PracticeQuestion(
                    practice_type="fill_blank",
                    word=word,
                    options=[],
                    question_text=example_with_blank,
                    correct_answer=word.spelling,
                    missing_word=word.spelling,
                    example=word.example
                )
            else:
                return PracticeQuestion(
                    practice_type="fill_blank",
                    word=word,
                    options=[],
                    question_text=f"释义: {word.definition}\n请填写对应的单词",
                    correct_answer=word.spelling,
                    missing_word=word.spelling,
                    example=word.definition
                )

        return None

    def _get_distractors(
        self,
        correct_word: Word,
        all_words: list[Word],
        count: int
    ) -> list[Word]:
        """获取干扰单词"""
        other_words = [
            w for w in all_words 
            if w.id != correct_word.id and w.spelling and w.spelling.strip()
        ]

        if not other_words:
            return []

        def get_similarity(word: Word) -> float:
            len_diff = abs(len(word.spelling) - len(correct_word.spelling))
            min_len = min(len(word.spelling), len(correct_word.spelling))
            char_diff = sum(1 for a, b in zip(word.spelling, correct_word.spelling) if a != b)
            return len_diff + (char_diff / min_len if min_len > 0 else 0)

        other_words.sort(key=get_similarity)
        return other_words[:min(count, len(other_words))]

    def _create_fill_blank_example(self, word: str, example: str) -> str:
        """创建填空例句"""
        import re

        word_lower = word.lower()
        pattern = re.compile(r'\b' + re.escape(word) + r'\b', re.IGNORECASE)

        matches = list(pattern.finditer(example))
        if matches:
            match = matches[0]
            original_word = example[match.start():match.end()]
            blank = '_' * len(original_word)
            result = example[:match.start()] + blank + example[match.end():]
            return result
        else:
            return f"请填写单词: {word[:1]}{'_' * (len(word) - 1)}"

    def get_next_question(self) -> Optional[PracticeQuestion]:
        """获取下一道题目"""
        if not self._question_queue or self._current_question_index >= len(self._question_queue):
            return None

        question = self._question_queue[self._current_question_index]
        self._current_question_index += 1
        return question

    def submit_answer(
        self,
        question: PracticeQuestion,
        user_answer: str,
        time_spent: int = 0
    ) -> PracticeResult:
        """提交答案"""
        is_correct = False
        normalized_user = user_answer.strip().lower()
        normalized_correct = question.correct_answer.strip().lower()

        if question.practice_type == "listening":
            is_correct = normalized_user == normalized_correct
        else:
            is_correct = normalized_user == normalized_correct

        if self._current_session:
            sql = """
                INSERT INTO practice_records 
                (session_id, word_id, practice_type, is_correct, user_input, time_spent)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            self.storage.execute(sql, (
                self._current_session.id,
                question.word.id,
                question.practice_type,
                is_correct,
                user_answer,
                time_spent
            ))

            if is_correct:
                sql = "UPDATE practice_sessions SET correct_count = correct_count + 1 WHERE id = ?"
                self.storage.execute(sql, (self._current_session.id,))
            else:
                self._current_session.wrong_word_ids.append(question.word.id)

            self.storage.commit()

        return PracticeResult(
            is_correct=is_correct,
            correct_answer=question.correct_answer,
            user_input=user_answer,
            word=question.word
        )

    def end_session(self) -> Optional[PracticeSession]:
        """结束练习会话"""
        if not self._current_session:
            return None

        sql = "UPDATE practice_sessions SET ended_at = CURRENT_TIMESTAMP WHERE id = ?"
        self.storage.execute(sql, (self._current_session.id,))
        self.storage.commit()

        session = self._get_session(self._current_session.id)
        self._current_session = None
        self._question_queue = []
        self._current_question_index = 0
        return session

    def _get_session(self, session_id: int) -> Optional[PracticeSession]:
        """获取会话详情"""
        sql = """
            SELECT id, practice_type, started_at, ended_at, total_questions, correct_count
            FROM practice_sessions WHERE id = ?
        """
        row = self.storage.fetch_one(sql, (session_id,))
        return PracticeSession.from_row(row) if row else None

    def get_remaining_count(self) -> int:
        """获取剩余题目数"""
        if not self._question_queue:
            return 0
        return len(self._question_queue) - self._current_question_index

    @property
    def current_session(self) -> Optional[PracticeSession]:
        """获取当前会话"""
        return self._current_session

    def get_history(self, practice_type: str = None, limit: int = 20) -> list[PracticeSession]:
        """获取练习历史"""
        if practice_type:
            sql = """
                SELECT id, practice_type, started_at, ended_at, total_questions, correct_count
                FROM practice_sessions
                WHERE ended_at IS NOT NULL AND practice_type = ?
                ORDER BY started_at DESC
                LIMIT ?
            """
            rows = self.storage.fetch_all(sql, (practice_type, limit))
        else:
            sql = """
                SELECT id, practice_type, started_at, ended_at, total_questions, correct_count
                FROM practice_sessions
                WHERE ended_at IS NOT NULL
                ORDER BY started_at DESC
                LIMIT ?
            """
            rows = self.storage.fetch_all(sql, (limit,))

        return [PracticeSession.from_row(row) for row in rows]
