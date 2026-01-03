"""
语音识别服务模块
基于 sherpa-onnx + SenseVoice
"""

import logging
import numpy as np
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# 延迟导入 sherpa_onnx，因为安装可能失败
try:
    import sherpa_onnx
    SHERPA_AVAILABLE = True
except ImportError:
    SHERPA_AVAILABLE = False
    logger.error("sherpa_onnx 未安装，请运行: pip install sherpa-onnx")


def find_sense_voice_model() -> Optional[Path]:
    """
    自动查找 SenseVoice 模型目录

    Returns:
        模型目录路径，找不到返回 None
    """
    # 可能的模型目录名称
    possible_names = [
        "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09",
        "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17-int8",
        "sense_voice",
        "sense-voice",
    ]

    # 在 models/ 目录下查找
    models_dir = Path("models")
    if models_dir.exists():
        for name in possible_names:
            model_dir = models_dir / name
            if model_dir.exists() and (model_dir / "model.int8.onnx").exists():
                logger.info(f"找到模型: {model_dir}")
                return model_dir
            if model_dir.exists() and (model_dir / "model.onnx").exists():
                logger.info(f"找到模型: {model_dir}")
                return model_dir

    return None


class ASRService:
    """语音识别服务"""

    def __init__(
        self,
        model_type: str = "sense_voice",
        model_path: str = "",
        num_threads: int = 4,
        device: str = "cpu"
    ):
        """
        初始化 ASR 服务

        Args:
            model_type: 模型类型 (sense_voice)
            model_path: 模型路径（留空则自动查找）
            num_threads: 推理线程数
            device: 计算设备 (cpu, cuda)
        """
        if not SHERPA_AVAILABLE:
            raise RuntimeError("sherpa_onnx 未安装，请运行: pip install sherpa-onnx")

        self.model_type = model_type
        self.model_path = model_path
        self.num_threads = num_threads
        self.device = device
        self.recognizer = None

        self._init_model()

    def _init_model(self):
        """初始化识别模型"""
        logger.info(f"正在初始化 ASR 模型: {self.model_type}")

        # 查找模型路径
        if self.model_path:
            model_dir = Path(self.model_path)
        else:
            model_dir = find_sense_voice_model()
            if model_dir is None:
                raise FileNotFoundError(
                    f"找不到 SenseVoice 模型\n"
                    f"请运行 'python download_models.py' 下载模型\n"
                    f"或手动下载到以下目录之一:\n"
                    f"  - models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/\n"
                    f"  - models/sense_voice/"
                )

        logger.info(f"使用模型目录: {model_dir}")

        try:
            if self.model_type == "sense_voice":
                self._init_sense_voice(model_dir)
            else:
                raise ValueError(f"不支持的模型类型: {self.model_type}")

            logger.info("ASR 模型初始化完成")

        except Exception as e:
            logger.error(f"模型初始化失败: {e}")
            raise

    def _init_sense_voice(self, model_dir: Path):
        """初始化 SenseVoice 模型"""
        # 查找模型文件
        model_file = None
        for name in ["model.int8.onnx", "model.onnx"]:
            if (model_dir / name).exists():
                model_file = str(model_dir / name)
                break

        if model_file is None:
            raise FileNotFoundError(
                f"找不到模型文件: {model_dir}/model.int8.onnx\n"
                f"请确认模型已正确下载"
            )

        tokens_file = model_dir / "tokens.txt"
        if not tokens_file.exists():
            raise FileNotFoundError(
                f"找不到词表文件: {tokens_file}\n"
                f"请确认模型已正确下载"
            )

        # 离线识别配置 - SenseVoice 需要 model, language, use_itn 参数
        config = sherpa_onnx.OfflineRecognizerConfig(
            model_config=sherpa_onnx.OfflineModelConfig(
                sense_voice=sherpa_onnx.OfflineSenseVoiceModelConfig(
                    model=model_file,
                    language="auto",  # 自动检测语言
                    use_itn=False,    # 不使用 ITN
                ),
                tokens=str(tokens_file),
                num_threads=self.num_threads,
                provider=self.device,
                debug=False,
            ),
            decoding_method="greedy_search",
        )

        self.recognizer = sherpa_onnx.OfflineRecognizer(config)
        logger.info(f"SenseVoice 模型加载成功: {model_file}")

    def recognize(self, audio: np.ndarray, sample_rate: int = 16000) -> Optional[str]:
        """
        识别音频

        Args:
            audio: 音频数据（numpy 数组）
            sample_rate: 采样率

        Returns:
            识别文本，失败返回 None
        """
        if self.recognizer is None:
            logger.error("识别器未初始化")
            return None

        try:
            duration = len(audio) / sample_rate
            logger.info(f"正在识别音频，时长: {duration:.2f} 秒")

            # 创建音频流
            stream = self.recognizer.create_stream()
            stream.accept_waveform(sample_rate, audio)

            # 执行识别
            self.recognizer.decode_stream(stream)

            # 获取结果
            result = self.recognizer.get_result(stream)

            text = result.text.strip()
            if text:
                logger.info(f"识别结果: {text}")
            else:
                logger.warning("识别结果为空")

            return text if text else None

        except Exception as e:
            logger.error(f"识别失败: {e}")
            import traceback
            traceback.print_exc()
            return None


class StreamingASRService:
    """流式语音识别服务（实时识别，预留接口）"""

    def __init__(
        self,
        model_type: str = "paraformer",
        model_path: str = "",
        num_threads: int = 4,
        device: str = "cpu"
    ):
        """
        初始化流式 ASR 服务

        Args:
            model_type: 模型类型 (paraformer, zipformer)
            model_path: 模型路径
            num_threads: 推理线程数
            device: 计算设备
        """
        if not SHERPA_AVAILABLE:
            raise RuntimeError("sherpa_onnx 未安装")

        self.model_type = model_type
        self.recognizer = None

        raise NotImplementedError("流式识别暂未实现，请使用离线识别")
