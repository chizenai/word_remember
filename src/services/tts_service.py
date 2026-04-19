"""文字转语音服务 - 单词发音"""
import urllib.request
import tempfile
import os
from typing import Optional


class TTSService:
    """文字转语音服务"""
    
    def __init__(self):
        self._temp_file: Optional[str] = None
        self._player = None
    
    def speak(self, text: str, lang: str = "en"):
        """
        播放文字发音
        使用有道词典的发音API
        """
        try:
            # 使用有道词典发音
            encoded_text = urllib.request.quote(text)
            
            # 英式发音
            url = f"https://dict.youdao.com/dictvoice?audio={encoded_text}&type=1"
            
            # 下载音频到临时文件
            temp_file = tempfile.NamedTemporaryFile(suffix='.mp3', delete=False)
            self._temp_file = temp_file.name
            temp_file.close()
            
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as response:
                with open(self._temp_file, 'wb') as f:
                    f.write(response.read())
            
            # 播放音频
            self._play_audio(self._temp_file)
            
        except Exception as e:
            print(f"发音失败: {e}")
    
    def _play_audio(self, file_path: str):
        """播放音频文件"""
        try:
            # 尝试使用 PyQt6 的多媒体模块
            from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
            from PyQt6.QtCore import QUrl
            from PyQt6.QtWidgets import QApplication
            
            app = QApplication.instance()
            if app:
                if self._player is None:
                    self._player = QMediaPlayer()
                    self._audio_output = QAudioOutput()
                    self._player.setAudioOutput(self._audio_output)
                
                self._player.setSource(QUrl.fromLocalFile(file_path))
                self._audio_output.setVolume(1.0)
                self._player.play()
                return
        except ImportError:
            pass
        
        try:
            # Windows: 使用系统播放器
            import subprocess
            import sys
            
            if sys.platform == 'win32':
                # 使用 Windows Media Player
                subprocess.Popen(
                    ['powershell', '-c', f'(New-Object Media.SoundPlayer "{file_path}").PlaySync()'],
                    shell=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            elif sys.platform == 'darwin':
                # macOS
                subprocess.Popen(['afplay', file_path])
            else:
                # Linux
                subprocess.Popen(['aplay', file_path])
        except Exception as e:
            print(f"播放失败: {e}")
    
    def cleanup(self):
        """清理临时文件"""
        if self._temp_file and os.path.exists(self._temp_file):
            try:
                os.remove(self._temp_file)
            except:
                pass


# 全局实例
_tts_service: Optional[TTSService] = None

def get_tts_service() -> TTSService:
    """获取TTS服务实例"""
    global _tts_service
    if _tts_service is None:
        _tts_service = TTSService()
    return _tts_service
