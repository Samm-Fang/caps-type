# Windows 语音输入 Demo

基于 sherpa-onnx + SenseVoice 的本地离线语音输入工具，可替代 Win+H 语音输入。

## 特性

- ✅ **完全离线**：无需联网，本地识别
- ✅ **中文优化**：使用阿里 SenseVoice 模型，中文识别效果优于 Whisper 50%+
- ✅ **多语言支持**：中文、英文、日文、韩文、粤语
- ✅ **低延迟**：离线识别，实时上屏
- ✅ **轻量级**：VRAM 占用 < 700MB
- ✅ **全局快捷键**：支持劫持 Win+H（或自定义快捷键）
- ✅ **系统托盘**：托盘图标操作，方便快捷
- ✅ **高鲁棒性**：内置 VAD（语音活动检测）

## 系统要求

- Windows 10/11
- Python 3.8 - 3.10
- 显存：建议 4GB+（CPU 也能跑，但会慢）

## 快速开始

### 1. 安装依赖

```bash
cd voice-input-demo
pip install -r requirements.txt
```

### 2. 下载模型

**自动下载（推荐）**：
```bash
python download_models.py
```

**手动下载**：

如果自动下载失败，可以手动下载：

**方法1：GitHub Releases**
1. 访问：https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models
2. 下载：`sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09.tar.bz2`
3. 解压到：`models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/`

**方法2：Hugging Face**
1. 访问：https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09
2. 下载所有文件到：`models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/`

下载完成后，目录结构应该是：
```
voice-input-demo/
├── models/
│   └── sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/
│       ├── model.int8.onnx
│       ├── tokens.txt
│       ├── lang.json
│       └── README.md
```

### 3. 运行

```bash
python main.py
```

- 按 `Win+H` 开始/停止录音
- 或右键托盘图标选择操作
- 识别结果会自动输入到当前光标位置

## 配置

编辑 `config.yaml` 修改配置：

```yaml
# 快捷键设置
hotkey: "win+h"

# 模型设置
model:
  type: "sense_voice"
  path: ""  # 留空则自动查找
  threads: 4
  device: "cpu"  # cpu 或 cuda

# 音频设置
audio:
  sample_rate: 16000
  channels: 1
  chunk_size: 1024
  vad_threshold: 0.5  # VAD 阈值
  silence_duration: 1500  # 静音多久自动停止（毫秒）
  min_duration: 500  # 最小录音时长（毫秒）

# 输出设置
output:
  auto_submit: false  # 识别完自动按回车
  typing_delay: 0.01  # 打字速度
  show_notification: true  # 显示通知
```

## 项目结构

```
voice-input-demo/
├── main.py                 # 主程序入口
├── config.yaml             # 配置文件
├── requirements.txt        # 依赖列表
├── download_models.py      # 模型下载脚本
├── icon.ico                # 应用图标
├── src/
│   ├── hotkey.py          # 全局快捷键处理
│   ├── audio.py           # 音频录制与 VAD
│   ├── asr.py             # 语音识别服务
│   ├── output.py          # 键盘模拟输出
│   └── tray.py            # 系统托盘图标
├── models/                 # 模型目录（自动下载）
└── README.md              # 本文件
```

## 技术栈

- **语音识别**：sherpa-onnx + SenseVoice (阿里通义实验室)
- **音频处理**：sounddevice + numpy
- **快捷键**：keyboard (低级键盘钩子)
- **输入模拟**：pyautogui
- **系统托盘**：pystray + Pillow

## 常见问题

### Q: 无法劫持 Win+H？

A: Win+H 是系统保护快捷键，需要：
1. 以管理员权限运行 CMD
2. 运行 `python main.py`
3. 或改用其他快捷键（如 `ctrl+shift+space`）

### Q: 识别速度慢？

A: 可以：
1. 减小 `model.threads` 数值
2. 使用 GPU 加速（安装 CUDA 版本的 onnxruntime）
3. 使用更小的模型

### Q: 识别不准确？

A: 可以：
1. 调整 `audio.vad_threshold` 参数
2. 靠近麦克风说话
3. 在安静环境使用

### Q: 模型下载失败？

A: 参考"手动下载"部分，或使用代理/VPN

## License

MIT License

## 参考资料

- [sherpa-onnx 官方文档](https://k2-fsa.github.io/sherpa/onnx/)
- [SenseVoice 模型](https://github.com/FunAudioLLM/SenseVoice)
- [CapsWriter-Offline](https://github.com/HaujetZhao/CapsWriter-Offline)
