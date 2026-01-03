"""
简单的 GUI 配置界面
使用 tkinter 实现
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
import yaml
import logging
from pathlib import Path
import threading

logger = logging.getLogger(__name__)


class ConfigGUI:
    """配置 GUI"""

    def __init__(self, config_file: str = "config.yaml", on_start_callback=None):
        self.config_file = Path(config_file)
        self.on_start_callback = on_start_callback
        self.config = self.load_config()

        self.root = tk.Tk()
        self.root.title("CapsType - 语音输入设置")
        self.root.geometry("500x400")

        # 图标
        try:
            self.root.iconbitmap("icon.ico")
        except:
            pass

        self.setup_ui()
        self.setup_log_handler()

    def load_config(self) -> dict:
        """加载配置"""
        if self.config_file.exists():
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def save_config(self):
        """保存配置"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.config, f, allow_unicode=True, default_flow_style=False)

    def setup_ui(self):
        """设置 UI"""
        # 主容器
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置区域
        config_frame = ttk.LabelFrame(main_frame, text="配置", padding="10")
        config_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        row = 0

        # 快捷键
        ttk.Label(config_frame, text="快捷键:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.hotkey_var = tk.StringVar(value=self.config.get('hotkey', 'ctrl+win+h'))
        hotkey_combo = ttk.Combobox(config_frame, textvariable=self.hotkey_var, width=20)
        hotkey_combo['values'] = ['ctrl+win+h', 'win+shift+h', 'win+h', 'ctrl+shift+space', 'f9', 'f10']
        hotkey_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1

        # 推理线程数
        ttk.Label(config_frame, text="推理线程数:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.threads_var = tk.IntVar(value=self.config.get('model', {}).get('threads', 4))
        ttk.Spinbox(config_frame, from_=1, to=16, textvariable=self.threads_var, width=10).grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        # 计算设备
        ttk.Label(config_frame, text="计算设备:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.device_var = tk.StringVar(value=self.config.get('model', {}).get('device', 'cpu'))
        device_combo = ttk.Combobox(config_frame, textvariable=self.device_var, width=10)
        device_combo['values'] = ['cpu', 'cuda']
        device_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        # VAD 阈值
        ttk.Label(config_frame, text="VAD 阈值:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.vad_var = tk.DoubleVar(value=self.config.get('audio', {}).get('vad_threshold', 0.5))
        ttk.Scale(config_frame, from_=0.1, to=1.0, variable=self.vad_var, orient=tk.HORIZONTAL).grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1

        # 自动提交
        self.auto_submit_var = tk.BooleanVar(value=self.config.get('output', {}).get('auto_submit', False))
        ttk.Checkbutton(config_frame, text="识别后自动按回车", variable=self.auto_submit_var).grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1

        # 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="日志", padding="10")
        log_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, width=60)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 按钮区域
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=10)

        ttk.Button(btn_frame, text="保存配置", command=self.save_and_close).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="测试录音", command=self.test_recording).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="退出", command=self.root.quit).pack(side=tk.LEFT, padx=5)

        # 配置网格权重
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        config_frame.columnconfigure(1, weight=1)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

    def setup_log_handler(self):
        """设置日志处理器"""
        class TextHandler(logging.Handler):
            def __init__(self, text_widget):
                super().__init__()
                self.text_widget = text_widget

            def emit(self, record):
                msg = self.format(record)
                def append():
                    self.text_widget.insert(tk.END, msg + '\n')
                    self.text_widget.see(tk.END)
                self.text_widget.after(0, append)

        # 添加处理器到根日志记录器
        handler = TextHandler(self.log_text)
        handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        logging.getLogger().addHandler(handler)

    def save_and_close(self):
        """保存配置并关闭"""
        # 更新配置
        self.config['hotkey'] = self.hotkey_var.get()
        self.config.setdefault('model', {})['threads'] = self.threads_var.get()
        self.config.setdefault('model', {})['device'] = self.device_var.get()
        self.config.setdefault('audio', {})['vad_threshold'] = self.vad_var.get()
        self.config.setdefault('output', {})['auto_submit'] = self.auto_submit_var.get()

        # 保存
        self.save_config()

        messagebox.showinfo("成功", "配置已保存！")

        if self.on_start_callback:
            self.on_start_callback(self.config)

        self.root.destroy()

    def test_recording(self):
        """测试录音"""
        self.log_text.insert(tk.END, "\n=== 测试录音 ===\n")
        self.log_text.see(tk.END)

        # TODO: 实现测试录音功能
        messagebox.showinfo("提示", "测试录音功能暂未实现\n请直接使用快捷键测试")

    def run(self):
        """运行 GUI"""
        self.root.mainloop()


def show_config_gui(on_start_callback=None):
    """显示配置 GUI"""
    gui = ConfigGUI(on_start_callback=on_start_callback)
    gui.run()
