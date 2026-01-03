"""
系统托盘图标模块
使用 pystray 显示系统托盘图标
"""

import logging
import threading
from pathlib import Path
from typing import Callable, Optional

logger = logging.getLogger(__name__)

# 延迟导入，因为可能未安装
try:
    import pystray
    from PIL import Image
    PYSTRAY_AVAILABLE = True
except ImportError:
    PYSTRAY_AVAILABLE = False
    logger.warning("pystray 未安装，系统托盘功能不可用")


class SystemTray:
    """系统托盘管理器"""

    def __init__(
        self,
        icon_path: str = "icon.ico",
        app_name: str = "语音输入",
        on_start: Optional[Callable] = None,
        on_stop: Optional[Callable] = None,
        on_quit: Optional[Callable] = None
    ):
        """
        初始化系统托盘

        Args:
            icon_path: 图标文件路径
            app_name: 应用名称
            on_start: 开始录音回调
            on_stop: 停止录音回调
            on_quit: 退出应用回调
        """
        if not PYSTRAY_AVAILABLE:
            logger.warning("pystray 未安装，无法创建系统托盘")
            return

        self.icon_path = Path(icon_path)
        self.app_name = app_name
        self.on_start = on_start
        self.on_stop = on_stop
        self.on_quit = on_quit

        self.icon = None
        self.is_running = False
        self._thread = None

    def _create_icon(self):
        """创建托盘图标"""
        # 加载图标
        if self.icon_path.exists():
            try:
                icon_image = Image.open(str(self.icon_path))
            except Exception as e:
                logger.warning(f"加载图标失败: {e}，使用默认图标")
                icon_image = self._create_default_icon()
        else:
            logger.warning(f"图标文件不存在: {self.icon_path}，使用默认图标")
            icon_image = self._create_default_icon()

        # 创建菜单
        menu = pystray.Menu(
            pystray.MenuItem("开始录音", self._on_start_click, default=True),
            pystray.MenuItem("停止录音", self._on_stop_click),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self._on_quit_click),
        )

        # 创建图标
        self.icon = pystray.Icon(
            name=self.app_name,
            icon=icon_image,
            title=self.app_name,
            menu=menu
        )

    def _create_default_icon(self):
        """创建默认图标（简单的方块）"""
        from PIL import Image, ImageDraw

        # 创建 64x64 的图标
        size = 64
        image = Image.new("RGB", (size, size), (0, 120, 215))  # Windows 蓝色
        draw = ImageDraw.Draw(image)

        # 画一个简单的麦克风图标
        # 外框
        draw.ellipse([16, 8, 48, 40], outline=(255, 255, 255), width=3)
        # 内部
        draw.rectangle([28, 16, 36, 32], fill=(255, 255, 255))
        # 底部支架
        draw.line([32, 40, 32, 48], fill=(255, 255, 255), width=3)
        draw.line([24, 48, 40, 48], fill=(255, 255, 255), width=3)

        return image

    def _on_start_click(self):
        """开始录音菜单点击"""
        logger.info("托盘: 开始录音")
        if self.on_start:
            self.on_start()

    def _on_stop_click(self):
        """停止录音菜单点击"""
        logger.info("托盘: 停止录音")
        if self.on_stop:
            self.on_stop()

    def _on_quit_click(self):
        """退出菜单点击"""
        logger.info("托盘: 退出应用")
        self.stop()
        if self.on_quit:
            self.on_quit()

    def start(self):
        """启动系统托盘"""
        if not PYSTRAY_AVAILABLE:
            return False

        if self.is_running:
            logger.warning("托盘已在运行")
            return False

        self._create_icon()

        # 在独立线程中运行托盘
        self._thread = threading.Thread(target=self._run_icon, daemon=True)
        self._thread.start()

        self.is_running = True
        logger.info("系统托盘已启动")
        return True

    def _run_icon(self):
        """运行托盘图标（阻塞）"""
        try:
            self.icon.run()
        except Exception as e:
            logger.error(f"托盘运行错误: {e}")

    def stop(self):
        """停止系统托盘"""
        if not PYSTRAY_AVAILABLE or not self.is_running:
            return

        if self.icon:
            self.icon.stop()

        self.is_running = False
        logger.info("系统托盘已停止")

    def update_title(self, title: str):
        """更新托盘标题"""
        if self.icon:
            self.icon.title = title

    def update_icon(self, icon_path: str):
        """更新托盘图标"""
        if not self.icon:
            return

        icon_path = Path(icon_path)
        if icon_path.exists():
            try:
                icon_image = Image.open(str(icon_path))
                self.icon.icon = icon_image
                logger.info(f"托盘图标已更新: {icon_path}")
            except Exception as e:
                logger.error(f"更新图标失败: {e}")

    def notify(self, title: str, message: str):
        """显示通知"""
        if self.icon:
            try:
                self.icon.notify(message, title)
            except Exception as e:
                logger.error(f"显示通知失败: {e}")
