"""
模型下载脚本
自动下载 SenseVoice 模型到 models/ 目录
"""

import os
import urllib.request
from pathlib import Path
from tqdm import tqdm

class ModelDownloader:
    """模型下载器"""

    def __init__(self, model_dir: str = "models"):
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(exist_ok=True)

    def download_with_progress(self, url: str, dest: Path) -> bool:
        """
        带进度条的下载

        Returns:
            True if successful, False otherwise
        """
        print(f"正在下载: {url}")

        try:
            def progress_hook(block_num, block_size, total_size):
                if pbar.total != total_size:
                    pbar.total = total_size
                pbar.update(block_num * block_size - pbar.n)

            with tqdm(total=0, unit='B', unit_scale=True, unit_divisor=1024) as pbar:
                urllib.request.urlretrieve(url, dest, reporthook=progress_hook)

            print(f"✓ 下载完成: {dest.name}")
            return True

        except Exception as e:
            print(f"✗ 下载失败: {e}")
            return False

    def download_sense_voice(self) -> bool:
        """
        下载 SenseVoice 模型（推荐版本）

        模型: sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09
        语言: 中文、英文、日文、韩文、粤语
        大小: 约 200MB

        Returns:
            True if successful, False otherwise
        """
        model_path = self.model_dir / "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09"

        if model_path.exists():
            # 检查必需文件
            if (model_path / "model.int8.onnx").exists() and (model_path / "tokens.txt").exists():
                print(f"✓ 模型已存在: {model_path}")
                return True
            else:
                print(f"⚠ 模型目录存在但不完整，重新下载...")

        print("正在下载 SenseVoice 模型...")
        print("模型: sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09")
        print("语言: 中文、英文、日文、韩文、粤语")
        print("大小: 约 230MB，请耐心等待...")
        print("\n" + "=" * 60)

        # 使用 Hugging Face 镜像下载
        base_url = "https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/resolve/main/"

        # 必需文件
        required_files = [
            ("model.int8.onnx", "主模型文件"),
            ("tokens.txt", "词表文件"),
        ]

        # 可选文件
        optional_files = [
            ("lang.json", "语言配置"),
            ("README.md", "说明文档"),
        ]

        model_path.mkdir(exist_ok=True)

        # 下载必需文件
        print("\n[必需文件]")
        required_success = True
        for file, desc in required_files:
            url = f"{base_url}{file}"
            dest = model_path / file
            print(f"  下载 {desc} ({file})...")
            if not self.download_with_progress(url, dest):
                print(f"  ✗ {desc} 下载失败")
                required_success = False
                break

        if not required_success:
            print("\n✗ 必需文件下载失败，请尝试手动下载")
            self._print_manual_download_instructions()
            return False

        # 下载可选文件
        print("\n[可选文件]")
        for file, desc in optional_files:
            url = f"{base_url}{file}"
            dest = model_path / file
            print(f"  下载 {desc} ({file})...")
            if not self.download_with_progress(url, dest):
                print(f"  ⚠ {desc} 下载失败（非必需，跳过）")

        print(f"\n✓ 模型下载完成: {model_path}")
        print(f"  - model.int8.onnx (主模型)")
        print(f"  - tokens.txt (词表)")
        return True

    def _print_manual_download_instructions(self):
        """打印手动下载说明"""
        print("\n" + "=" * 60)
        print("手动下载说明")
        print("=" * 60)
        print("\n方法1: GitHub Releases")
        print("  1. 访问: https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models")
        print("  2. 搜索: sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09")
        print("  3. 下载并解压到: models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/")
        print("\n方法2: Hugging Face")
        print("  1. 访问: https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09")
        print("  2. 下载以下文件:")
        print("     - model.int8.onnx")
        print("     - tokens.txt")
        print("  3. 放到: models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/")
        print("=" * 60)


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print(" " * 12 + "CapsType - 模型下载工具")
    print("=" * 60)

    print("\n将下载 SenseVoice 模型:")
    print("  - 模型: sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09")
    print("  - 语言: 中文、英文、日文、韩文、粤语")
    print("  - 大小: 约 230MB")
    print("  - 位置: models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/")

    print("\n按回车继续，Ctrl+C 取消...")
    try:
        input()
    except KeyboardInterrupt:
        print("\n\n已取消")
        return

    downloader = ModelDownloader()

    # 下载主模型
    success = downloader.download_sense_voice()

    if success:
        print("\n" + "=" * 60)
        print("模型下载完成！")
        print("\n下一步:")
        print("  1. 运行 'python main.py' 启动程序")
        print("  2. 按 Win+H 开始录音")
        print("=" * 60)
    else:
        print("\n下载失败，请按照手动下载说明操作")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n下载已取消")
    except Exception as e:
        print(f"\n\n错误: {e}")
        import traceback
        traceback.print_exc()
