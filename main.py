"""
Windows 语音输入 Demo
主程序入口
"""

import sys
import yaml
import logging
from pathlib import Path

from src.hotkey import HotkeyManager
from src.audio import AudioRecorder
from src.asr import ASRService, find_sense_voice_model
from src.output import KeyboardOutput, NotificationManager
from src.tray import SystemTray
from src.gui import show_config_gui


def load_config(config_file: str = "config.yaml") -> dict:
    """加载配置文件"""
    config_path = Path(config_file)

    if not config_path.exists():
        # 创建默认配置
        default_config = {
            'hotkey': 'win+shift+h',
            'model': {
                'type': 'sense_voice',
                'path': '',
                'threads': 4,
                'device': 'cpu',
                'batch_size': 1,
            },
            'audio': {
                'sample_rate': 16000,
                'channels': 1,
                'chunk_size': 1024,
                'vad_threshold': 0.5,
                'silence_duration': 1500,
                'min_duration': 500,
            },
            'output': {
                'auto_submit': False,
                'typing_delay': 0.01,
                'show_notification': True,
                'log_level': 'INFO',
            },
            'app': {
                'icon': 'icon.ico',
                'name': '语音输入',
            }
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(default_config, f, allow_unicode=True, default_flow_style=False)

        print(f"已创建默认配置文件: {config_file}")
        return default_config

    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def setup_logging(level: str = 'INFO'):
    """设置日志"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('voice_input.log', encoding='utf-8')
        ]
    )


class VoiceInputApp:
    """语音输入应用主类"""

    def __init__(self, config: dict):
        self.config = config
        self.is_running = False

        # 初始化通知管理器
        self.notification = NotificationManager()

        # 初始化音频录制器
        audio_cfg = config['audio']
        self.recorder = AudioRecorder(
            sample_rate=audio_cfg['sample_rate'],
            channels=audio_cfg['channels'],
            chunk_size=audio_cfg['chunk_size'],
            vad_threshold=audio_cfg['vad_threshold'],
            silence_duration=audio_cfg['silence_duration'] / 1000,  # 转换为秒
            min_duration=audio_cfg['min_duration'] / 1000,
        )

        # 初始化 ASR 服务
        model_cfg = config['model']
        self.asr = ASRService(
            model_type=model_cfg['type'],
            model_path=model_cfg['path'],
            num_threads=model_cfg['threads'],
            device=model_cfg['device'],
        )

        # 初始化键盘输出器
        output_cfg = config['output']
        self.keyboard = KeyboardOutput(
            typing_delay=output_cfg['typing_delay'],
            auto_submit=output_cfg['auto_submit'],
        )

        # 初始化快捷键管理器
        self.hotkey_manager = HotkeyManager(config['hotkey'])

        # 初始化系统托盘
        app_cfg = config.get('app', {})
        self.tray = SystemTray(
            icon_path=app_cfg.get('icon', 'icon.ico'),
            app_name=app_cfg.get('name', '语音输入'),
            on_start=self.on_recording_start,
            on_stop=self.on_recording_stop,
            on_quit=self.quit,
        )

    def on_recording_start(self):
        """录音开始回调"""
        if self.recorder.is_recording:
            self.notification.show_error("录音已在进行中")
            return

        if self.config['output']['show_notification']:
            self.notification.show_recording_started()

        # 更新托盘状态
        if self.tray.icon:
            self.tray.update_title(f"{self.config['app']['name']} - 录音中...")

        # 启动录音
        self.recorder.start()

    def on_recording_stop(self):
        """录音停止回调"""
        if not self.recorder.is_recording:
            return

        if self.config['output']['show_notification']:
            self.notification.show_recording_stopped()

        # 更新托盘状态
        if self.tray.icon:
            self.tray.update_title(f"{self.config['app']['name']} - 识别中...")

        # 停止录音并获取音频
        audio_data = self.recorder.stop()

        if audio_data is None:
            self.notification.show_error("没有录音数据")
            if self.tray.icon:
                self.tray.update_title(self.config['app']['name'])
            return

        # 识别音频
        text = self.asr.recognize(
            audio_data,
            sample_rate=self.config['audio']['sample_rate']
        )

        if text:
            if self.config['output']['show_notification']:
                self.notification.show_recognition_result(text)

            # 显示托盘通知
            if self.tray.icon:
                self.tray.notify("识别结果", text[:50] + ("..." if len(text) > 50 else ""))

            # 输出到键盘
            self.keyboard.type_text(text)
        else:
            self.notification.show_error("识别失败或没有语音")

        # 恢复托盘状态
        if self.tray.icon:
            self.tray.update_title(self.config['app']['name'])

    def run(self):
        """运行应用"""
        print("\n" + "=" * 60)
        print(" " * 15 + "Windows 语音输入 Demo")
        print("=" * 60)
        print(f"\n快捷键: {self.config['hotkey']}")
        print(f"模型: SenseVoice (中文/英文/日文/韩文/粤语)")
        print(f"设备: {self.config['model']['device'].upper()}")
        print(f"\n按快捷键开始/停止录音")
        print("或右键托盘图标选择操作")
        print("按 Ctrl+C 退出\n")

        # 注册快捷键回调
        self.hotkey_manager.register(
            on_start=self.on_recording_start,
            on_stop=self.on_recording_stop
        )

        # 启动系统托盘
        self.tray.start()

        self.is_running = True

        try:
            # 阻塞监听快捷键
            self.hotkey_manager.start()
        except KeyboardInterrupt:
            print("\n\n程序已退出")
        except Exception as e:
            print(f"\n\n错误: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.quit()

    def quit(self):
        """退出应用"""
        if not self.is_running:
            return

        print("\n正在退出...")

        # 停止录音
        if self.recorder.is_recording:
            self.recorder.stop()

        # 停止托盘
        self.tray.stop()

        # 停止快捷键监听
        self.hotkey_manager.stop()

        self.is_running = False
        print("已退出")


def main():
    """主函数"""
    import argparse

    # 解析命令行参数
    parser = argparse.ArgumentParser(description="CapsType - 语音输入工具")
    parser.add_argument('--config', action='store_true', help='打开配置界面')
    parser.add_argument('--no-gui', action='store_true', help='不显示 GUI，直接运行')
    args = parser.parse_args()

    # 加载配置
    config = load_config()

    # 如果请求配置界面
    if args.config:
        show_config_gui()
        return

    # 设置日志
    setup_logging(config['output']['log_level'])

    # 检查模型
    model_dir = find_sense_voice_model()
    if model_dir is None:
        print("\n" + "=" * 60)
        print("模型文件不存在！")
        print("=" * 60)
        print("\n请先运行: python download_models.py")
        print("\n或者手动下载模型:")
        print("\n方法1: GitHub Releases")
        print("  1. 访问: https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models")
        print("  2. 下载: sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09.tar.bz2")
        print("  3. 解压到: models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/")
        print("\n方法2: Hugging Face")
        print("  1. 访问: https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09")
        print("  2. 下载所有文件到: models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/")
        print("\n" + "=" * 60)
        sys.exit(1)

    print(f"[OK] 找到模型: {model_dir}")

    # 创建并运行应用
    app = VoiceInputApp(config)

    try:
        app.run()
    except Exception as e:
        logging.error(f"应用运行失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
