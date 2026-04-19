"""词典服务 - 自动查询单词中文释义"""
import urllib.request
import urllib.error
import json
import hashlib
import time
import random
from dataclasses import dataclass
from typing import Optional


@dataclass
class DictionaryResult:
    """词典查询结果"""
    spelling: str
    definition: str
    phonetic: str = ""
    example: str = ""
    found: bool = True
    error: str = ""


class DictionaryService:
    """词典服务 - 使用有道词典API查询中文释义"""
    
    def __init__(self):
        # 有道词典免费API
        self.api_url = "https://dict.youdao.com/jsonapi_s?doctype=json&jsonversion=4"
    
    def lookup(self, word: str) -> DictionaryResult:
        """
        查询单词或词组的中文释义
        返回中文释义、音标
        """
        word = word.strip()
        
        if not word:
            return DictionaryResult(
                spelling=word,
                definition="",
                found=False,
                error="单词不能为空"
            )
        
        # 尝试有道词典
        result = self._lookup_youdao(word)
        if result.found:
            return result
        
        # 备用：尝试金山词霸
        return self._lookup_iciba(word)
    
    def _lookup_youdao(self, word: str) -> DictionaryResult:
        """使用有道词典查询（支持单词和词组）"""
        try:
            encoded_word = urllib.request.quote(word)
            url = f"https://dict.youdao.com/suggest?num=1&doctype=json&q={encoded_word}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
            
            # 获取详细释义
            detail_url = f"https://dict.youdao.com/jsonapi?q={encoded_word}"
            req2 = urllib.request.Request(detail_url, headers={'User-Agent': 'Mozilla/5.0'})
            
            with urllib.request.urlopen(req2, timeout=5) as response:
                detail = json.loads(response.read().decode('utf-8'))
            
            return self._parse_youdao(word, detail)
            
        except Exception as e:
            return DictionaryResult(
                spelling=word,
                definition="",
                found=False,
                error=str(e)
            )
    
    def _parse_youdao(self, word: str, data: dict) -> DictionaryResult:
        """解析有道词典响应"""
        definition = ""
        phonetic = ""
        
        # 获取音标
        if "ec" in data and "word" in data["ec"]:
            word_info = data["ec"]["word"][0] if data["ec"]["word"] else {}
            
            # 英式音标
            if "ukphone" in word_info:
                phonetic = word_info["ukphone"]
            elif "usphone" in word_info:
                phonetic = word_info["usphone"]
            
            # 获取中文释义
            if "trs" in word_info:
                defs = []
                for tr in word_info["trs"]:
                    if "tr" in tr and tr["tr"]:
                        for t in tr["tr"]:
                            if "l" in t and "i" in t["l"]:
                                defs.append(t["l"]["i"][0])
                definition = "; ".join(defs)
        
        # 备用：简单翻译
        if not definition and "fanyi" in data:
            if "tran" in data["fanyi"]:
                definition = data["fanyi"]["tran"]
        
        # 备用：web翻译
        if not definition and "web_trans" in data:
            if "web-translation" in data["web_trans"]:
                trans = data["web_trans"]["web-translation"]
                if trans and "trans" in trans[0]:
                    defs = [t["value"] for t in trans[0]["trans"][:3]]
                    definition = "; ".join(defs)
        
        if definition:
            return DictionaryResult(
                spelling=word,
                definition=definition,
                phonetic=phonetic,
                found=True
            )
        
        return DictionaryResult(
            spelling=word,
            definition="",
            found=False,
            error="未找到释义"
        )
    
    def _lookup_iciba(self, word: str) -> DictionaryResult:
        """使用金山词霸查询（备用，支持词组）"""
        try:
            encoded_word = urllib.request.quote(word)
            url = f"https://dict-co.iciba.com/api/dictionary.php?w={encoded_word}&type=json"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
            
            definition = ""
            phonetic = ""
            
            # 获取音标
            if "symbols" in data and data["symbols"]:
                symbol = data["symbols"][0]
                phonetic = symbol.get("ph_en", "") or symbol.get("ph_am", "")
                
                # 获取释义
                if "parts" in symbol:
                    defs = []
                    for part in symbol["parts"]:
                        pos = part.get("part", "")
                        means = part.get("means", [])
                        if means:
                            mean_str = "、".join(means[:3])
                            if pos:
                                defs.append(f"{pos} {mean_str}")
                            else:
                                defs.append(mean_str)
                    definition = "; ".join(defs)
            
            if definition:
                return DictionaryResult(
                    spelling=word,
                    definition=definition,
                    phonetic=phonetic,
                    found=True
                )
            
            return DictionaryResult(
                spelling=word,
                definition="",
                found=False,
                error="未找到释义"
            )
            
        except Exception as e:
            return DictionaryResult(
                spelling=word,
                definition="",
                found=False,
                error=f"查询失败: {str(e)}"
            )

    def lookup_chinese(self, chinese: str) -> list[DictionaryResult]:
        """
        中文查英文
        返回多个匹配的英文单词或词组
        """
        chinese = chinese.strip()
        
        if not chinese:
            return []
        
        try:
            # 使用有道词典中译英
            url = f"https://dict.youdao.com/jsonapi?q={urllib.request.quote(chinese)}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
            
            results = []
            seen = set()  # 避免重复
            
            # 从汉英词典获取
            if "ce" in data and "word" in data["ce"]:
                for word_entry in data["ce"]["word"][:5]:  # 最多5个结果
                    if "trs" in word_entry:
                        for tr in word_entry["trs"]:
                            if "tr" in tr and tr["tr"]:
                                for t in tr["tr"]:
                                    if "l" in t and "i" in t["l"]:
                                        eng_word = t["l"]["i"][0]
                                        # 允许单词和词组（包含空格）
                                        if eng_word and eng_word.lower() not in seen:
                                            # 检查是否是有效的英文（允许空格、连字符）
                                            clean = eng_word.replace(" ", "").replace("-", "")
                                            if clean.replace("'", "").isalpha():
                                                seen.add(eng_word.lower())
                                                # 查询这个英文单词/词组的详细信息
                                                detail = self.lookup(eng_word)
                                                if detail.found:
                                                    results.append(detail)
            
            # 从翻译结果获取
            if not results and "fanyi" in data:
                if "tran" in data["fanyi"]:
                    eng_word = data["fanyi"]["tran"].strip()
                    if eng_word and eng_word.lower() not in seen:
                        seen.add(eng_word.lower())
                        detail = self.lookup(eng_word)
                        if detail.found:
                            results.append(detail)
            
            # 从web翻译获取
            if not results and "web_trans" in data:
                if "web-translation" in data["web_trans"]:
                    for trans in data["web_trans"]["web-translation"][:3]:
                        if "trans" in trans:
                            for t in trans["trans"][:2]:
                                eng_word = t.get("value", "").strip()
                                if eng_word and eng_word.lower() not in seen:
                                    clean = eng_word.replace(" ", "").replace("-", "")
                                    if clean.replace("'", "").isalpha():
                                        seen.add(eng_word.lower())
                                        detail = self.lookup(eng_word)
                                        if detail.found:
                                            results.append(detail)
            
            return results[:5]  # 最多返回5个结果
            
        except Exception as e:
            return []
