"""
键盘模拟输出模块
将识别结果输出到当前光标位置
"""

import pyautogui
import time
import logging
import threading
from typing import Optional

logger = logging.getLogger(__name__)

# 设置 pyautogui 安全参数
pyautogui.PAUSE = 0.01  # 每个按键的间隔（秒）
pyautogui.FAILSAFE = False  # 禁用故障保护


class KeyboardOutput:
    """键盘模拟输出器"""

    def __init__(self, typing_delay: float = 0.01, auto_submit: bool = False):
        """
        初始化键盘输出器

        Args:
            typing_delay: 打字延迟（秒）
            auto_submit: 是否自动提交（回车键）
        """
        self.typing_delay = typing_delay
        self.auto_submit = auto_submit
        self._is_typing = False
        self._stop_typing = False

    def type_text(self, text: str, delay: Optional[float] = None):
        """
        模拟键盘输入文本

        Args:
            text: 要输入的文本
            delay: 自定义延迟（可选）
        """
        if not text:
            return

        self._is_typing = True
        self._stop_typing = False

        # 使用独立线程执行打字，避免阻塞
        def type_thread():
            try:
                logger.info(f"正在输入文本: {text[:50]}...")

                actual_delay = delay if delay is not None else self.typing_delay

                # 逐字符输入
                for char in text:
                    if self._stop_typing:
                        logger.info("打字已中断")
                        break

                    pyautogui.write(char, interval=actual_delay)

                # 自动提交
                if self.auto_submit and not self._stop_typing:
                    time.sleep(0.1)
                    pyautogui.press('enter')
                    logger.info("已自动提交")

                logger.info("文本输入完成")

            except Exception as e:
                logger.error(f"文本输入失败: {e}")
            finally:
                self._is_typing = False

        thread = threading.Thread(target=type_thread, daemon=True)
        thread.start()

    def stop_typing(self):
        """停止当前打字"""
        self._stop_typing = True
        logger.info("正在停止打字...")

    def is_typing(self) -> bool:
        """是否正在打字"""
        return self._is_typing

    def press_key(self, key: str):
        """
        模拟按键

        Args:
            key: 按键名称（如 'enter', 'backspace', 'ctrl+a'）
        """
        try:
            pyautogui.press(key)
            logger.debug(f"已按键: {key}")
        except Exception as e:
            logger.error(f"按键失败: {e}")

    def hotkey(self, *keys: str):
        """
        模拟组合键

        Args:
            keys: 按键列表（如 'ctrl', 'a'）
        """
        try:
            pyautogui.hotkey(*keys)
            logger.debug(f"已按下组合键: {'+'.join(keys)}")
        except Exception as e:
            logger.error(f"组合键失败: {e}")

    def write_to_clipboard(self, text: str):
        """
        将文本写入剪贴板

        Args:
            text: 要写入的文本
        """
        try:
            pyautogui.write_to_clipboard(text)
            logger.info("已写入剪贴板")
        except Exception as e:
            logger.error(f"写入剪贴板失败: {e}")

    def paste_from_clipboard(self):
        """从剪贴板粘贴"""
        try:
            pyautogui.hotkey('ctrl', 'v')
            logger.info("已从剪贴板粘贴")
        except Exception as e:
            logger.error(f"粘贴失败: {e}")


class NotificationManager:
    """通知管理器（显示录音状态）"""

    @staticmethod
    def show_recording_started():
        """显示录音开始通知"""
        try:
            # 简单的控制台输出
            print("\n🎤 录音已开始...")
        except Exception as e:
            logger.error(f"显示通知失败: {e}")

    @staticmethod
    def show_recording_stopped():
        """显示录音停止通知"""
        try:
            print("\n⏹️  录音已停止，正在识别...")
        except Exception as e:
            logger.error(f"显示通知失败: {e}")

    @staticmethod
    def show_recognition_result(text: str):
        """显示识别结果"""
        try:
            print(f"\n✓ 识别结果: {text}")
        except Exception as e:
            logger.error(f"显示通知失败: {e}")

    @staticmethod
    def show_error(message: str):
        """显示错误通知"""
        try:
            print(f"\n❌ 错误: {message}")
        except Exception as e:
            logger.error(f"显示通知失败: {e}")
