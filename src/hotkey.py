"""
全局快捷键处理模块
使用低级键盘钩子劫持系统快捷键
"""

import keyboard
import threading
import logging
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class HotkeyManager:
    """全局快捷键管理器"""

    def __init__(self, hotkey_str: str):
        """
        初始化快捷键管理器

        Args:
            hotkey_str: 快捷键字符串，如 "win+h", "ctrl+shift+a"
        """
        self.hotkey_str = hotkey_str
        self.is_recording = False
        self.on_start: Optional[Callable] = None
        self.on_stop: Optional[Callable] = None
        self._hook = None

    def toggle_recording(self):
        """切换录音状态"""
        self.is_recording = not self.is_recording

        if self.is_recording:
            logger.info(f"开始录音 (快捷键: {self.hotkey_str})")
            if self.on_start:
                self.on_start()
        else:
            logger.info("停止录音")
            if self.on_stop:
                self.on_stop()

    def register(self, on_start: Callable, on_stop: Callable):
        """
        注册快捷键回调

        Args:
            on_start: 开始录音时的回调函数
            on_stop: 停止录音时的回调函数
        """
        self.on_start = on_start
        self.on_stop = on_stop

        try:
            # 尝试注册快捷键
            keyboard.add_hotkey(self.hotkey_str, self.toggle_recording)
            logger.info(f"成功注册全局快捷键: {self.hotkey_str}")
        except Exception as e:
            logger.error(f"注册快捷键失败: {e}")
            logger.info(f"提示: 某些系统快捷键（如 Win+H）可能需要管理员权限")
            raise

    def start(self):
        """启动快捷键监听（阻塞）"""
        logger.info(f"快捷键监听已启动，按 {self.hotkey_str} 开始/停止录音")
        # keyboard.wait() 是阻塞的，会一直等待直到程序退出
        try:
            keyboard.wait()
        except KeyboardInterrupt:
            pass

    def stop(self):
        """停止快捷键监听"""
        try:
            keyboard.remove_hotkey(self.hotkey_str)
            logger.info("快捷键监听已停止")
        except:
            pass


class AdminHotkeyManager:
    """
    需要管理员权限的快捷键管理器
    使用 Windows 低级键盘钩子
    """

    def __init__(self, hotkey_str: str):
        self.hotkey_str = hotkey_str
        self.is_recording = False
        self.on_start = None
        self.on_stop = None
        self._hook = None

    def register(self, on_start: Callable, on_stop: Callable):
        """注册快捷键（需要管理员权限）"""
        import ctypes
        from ctypes import wintypes

        self.on_start = on_start
        self.on_stop = on_stop

        # 定义 Windows API
        user32 = ctypes.windll.user32

        # 定义低级键盘钩子回调类型
        HOOKPROC = ctypes.CFUNCTYPE(
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_ulong)
        )

        # 全局钩子函数
        def low_level_keyboard_handler(nCode, wParam, lParam):
            # 这里实现快捷键检测逻辑
            # 需要检测 Win+H 组合键
            # ...

            return user32.CallNextHookExW(self._hook, nCode, wParam, lParam)

        # 创建钩子回调
        self._callback = HOOKPROC(low_level_keyboard_handler)

        # 设置钩子
        self._hook = user32.SetWindowsHookExW(
            13,  # WH_KEYBOARD_LL = 13
            self._callback,
            None,
            0
        )

        if not self._hook:
            logger.error("设置全局钩子失败，可能需要管理员权限")
            return False

        logger.info(f"成功注册管理员级快捷键: {self.hotkey_str}")
        return True

    def start(self):
        """启动消息循环"""
        import ctypes
        user32 = ctypes.windll.user32
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def stop(self):
        """停止监听"""
        if self._hook:
            import ctypes
            ctypes.windll.user32.UnhookWindowsHookExW(self._hook)
            self._hook = None
