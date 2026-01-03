"""
音频录制与 VAD 模块
处理麦克风输入和语音活动检测
"""

import numpy as np
import sounddevice as sd
import logging
from collections import deque
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class VAD:
    """语音活动检测（Voice Activity Detection）"""

    def __init__(self, threshold: float = 0.5, sample_rate: int = 16000):
        """
        初始化 VAD

        Args:
            threshold: 能量阈值（0.0 - 1.0）
            sample_rate: 采样率
        """
        self.threshold = threshold
        self.sample_rate = sample_rate
        self.energy_history = deque(maxlen=10)

    def compute_energy(self, audio: np.ndarray) -> float:
        """计算音频能量"""
        return np.sqrt(np.mean(audio ** 2))

    def is_speech(self, audio: np.ndarray) -> bool:
        """
        检测音频是否包含语音

        Args:
            audio: 音频数据

        Returns:
            True 表示包含语音
        """
        energy = self.compute_energy(audio)

        # 归一化能量
        self.energy_history.append(energy)
        avg_energy = np.mean(self.energy_history) if self.energy_history else energy

        if avg_energy > 0:
            normalized_energy = energy / avg_energy
        else:
            normalized_energy = energy

        return normalized_energy > self.threshold


class AudioRecorder:
    """音频录制器"""

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        chunk_size: int = 1024,
        vad_threshold: float = 0.5,
        silence_duration: float = 1.5,
        min_duration: float = 0.5
    ):
        """
        初始化录音器

        Args:
            sample_rate: 采样率
            channels: 声道数
            chunk_size: 音频块大小
            vad_threshold: VAD 阈值
            silence_duration: 静音持续时间（秒）
            min_duration: 最小录音时长（秒）
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.silence_duration = silence_duration
        self.min_duration = min_duration

        self.vad = VAD(threshold=vad_threshold, sample_rate=sample_rate)
        self.is_recording = False
        self.audio_buffer = []
        self.silence_frames = 0
        self.stream: Optional[sd.InputStream] = None

    def audio_callback(self, indata, frames, time, status):
        """音频流回调函数"""
        if status:
            logger.warning(f"音频流状态: {status}")

        if not self.is_recording:
            return

        # 转换为 numpy 数组
        audio_chunk = indata[:, 0] if self.channels == 1 else indata

        # VAD 检测
        if self.vad.is_speech(audio_chunk):
            self.audio_buffer.append(audio_chunk.copy())
            self.silence_frames = 0
        else:
            # 检测到静音
            if len(self.audio_buffer) > 0:
                self.audio_buffer.append(audio_chunk.copy())
                self.silence_frames += 1

                # 计算静音时长
                silence_duration = (self.silence_frames * self.chunk_size /
                                   self.sample_rate)

                # 超过静音阈值，停止录音
                if silence_duration >= self.silence_duration:
                    # 检查最小时长
                    total_duration = len(self.audio_buffer) * self.chunk_size / self.sample_rate
                    if total_duration >= self.min_duration:
                        logger.info("检测到静音，停止录音")
                        self.stop()

    def start(self) -> bool:
        """开始录音"""
        if self.is_recording:
            logger.warning("录音已在进行中")
            return False

        self.audio_buffer = []
        self.silence_frames = 0
        self.is_recording = True

        try:
            # 列出可用的音频设备
            devices = sd.query_devices()
            logger.info(f"使用默认输入设备: {sd.default.device[0]}")

            # 创建音频流
            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                blocksize=self.chunk_size,
                callback=self.audio_callback
            )
            self.stream.start()
            logger.info("录音已开始")
            return True

        except Exception as e:
            logger.error(f"启动录音失败: {e}")
            self.is_recording = False
            return False

    def stop(self) -> Optional[np.ndarray]:
        """
        停止录音并返回音频数据

        Returns:
            音频数据（numpy 数组），如果录音失败返回 None
        """
        if not self.is_recording:
            return None

        self.is_recording = False

        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

        if not self.audio_buffer:
            logger.warning("没有录音数据")
            return None

        # 合并音频数据
        audio_data = np.concatenate(self.audio_buffer)

        duration = len(audio_data) / self.sample_rate
        logger.info(f"录音已停止，时长: {duration:.2f} 秒")

        return audio_data

    def get_duration(self) -> float:
        """获取当前录音时长（秒）"""
        if not self.audio_buffer:
            return 0.0
        return len(self.audio_buffer) * self.chunk_size / self.sample_rate
