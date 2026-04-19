"""自定义错误类型"""


class VocabularyError(Exception):
    """基础错误类"""
    pass


class WordExistsError(VocabularyError):
    """单词已存在"""
    def __init__(self, spelling: str):
        self.spelling = spelling
        super().__init__(f"单词 '{spelling}' 已存在")


class WordNotFoundError(VocabularyError):
    """单词不存在"""
    def __init__(self, word_id: int):
        self.word_id = word_id
        super().__init__(f"单词ID {word_id} 不存在")


class GroupNotFoundError(VocabularyError):
    """近形词组不存在"""
    def __init__(self, group_id: int):
        self.group_id = group_id
        super().__init__(f"近形词组ID {group_id} 不存在")


class InvalidCSVError(VocabularyError):
    """CSV格式错误"""
    def __init__(self, line_number: int, reason: str):
        self.line_number = line_number
        self.reason = reason
        super().__init__(f"第 {line_number} 行格式错误: {reason}")


class ImportFileError(VocabularyError):
    """导入文件错误"""
    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(f"文件导入失败: {reason}")


class DatabaseError(VocabularyError):
    """数据库错误"""
    def __init__(self, operation: str, reason: str):
        self.operation = operation
        self.reason = reason
        super().__init__(f"数据库操作 '{operation}' 失败: {reason}")
