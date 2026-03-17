#!/usr/bin/env python3
"""
语音转文字脚本
支持多种语音识别服务
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Optional


def detect_language(audio_path: str) -> str:
    """从文件名猜测语言"""
    filename = os.path.basename(audio_path).lower()
    if "en" in filename or "english" in filename:
        return "en"
    elif "jp" in filename or "japanese" in filename:
        return "jp"
    elif "kr" in filename or "korean" in filename:
        return "kr"
    return "zh"


def transcribe_with_whisper_local(
    audio_path: str,
    model: str = "base",
    language: Optional[str] = None
) -> Dict:
    """使用本地 Whisper 模型进行语音识别"""
    try:
        import whisper
    except ImportError:
        raise ImportError("请安装 openai-whisper: pip install openai-whisper")

    print(f"使用 Whisper ({model}) 进行语音识别...")

    model_obj = whisper.load_model(model)
    result = model_obj.transcribe(audio_path, language=language)

    segments = []
    for segment in result.get("segments", []):
        segments.append({
            "start": round(segment["start"], 2),
            "end": round(segment["end"], 2),
            "text": segment["text"].strip()
        })

    return {
        "text": result["text"].strip(),
        "language": result.get("language", language or "unknown"),
        "segments": segments
    }


def transcribe_with_funasr(
    audio_path: str,
    model: str = "paraformer-zh",
    language: str = "zh"
) -> Dict:
    """使用 FunASR 进行语音识别"""
    try:
        from funasr import AutoModel
    except ImportError:
        raise ImportError("请安装 funasr: pip install funasr modelscope")

    print(f"使用 FunASR ({model}) 进行语音识别...")

    model_obj = AutoModel(model=model)
    result = model_obj.generate(input=audio_path)

    text = ""
    segments = []

    for item in result:
        if isinstance(item, dict):
            text += item.get("text", "")
            if "timestamp" in item:
                for ts in item["timestamp"]:
                    segments.append({
                        "start": ts[0] / 1000.0,
                        "end": ts[1] / 1000.0,
                        "text": ts[2] if len(ts) > 2 else ""
                    })

    return {
        "text": text.strip(),
        "language": language,
        "segments": segments
    }


def smart_transcribe(
    audio_path: str,
    provider: str = "whisper",
    language: Optional[str] = None,
    **kwargs
) -> Dict:
    """
    智能语音转文字
    """
    if not language:
        language = detect_language(audio_path)

    if provider == "whisper":
        return transcribe_with_whisper_local(
            audio_path,
            model=kwargs.get("model", "base"),
            language=language
        )
    elif provider == "funasr":
        return transcribe_with_funasr(
            audio_path,
            model=kwargs.get("model", "paraformer-zh"),
            language=language
        )
    else:
        raise ValueError(f"不支持的服务提供商: {provider}")


def main():
    parser = argparse.ArgumentParser(description="语音转文字")
    parser.add_argument("audio_path", help="音频文件路径")
    parser.add_argument("-p", "--provider", choices=["whisper", "funasr"],
                        default="whisper", help="服务提供商")
    parser.add_argument("-l", "--language", help="语言代码")
    parser.add_argument("-m", "--model", default="base", help="Whisper 模型大小")
    parser.add_argument("--json", help="输出 JSON 文件路径")

    args = parser.parse_args()

    kwargs = {"model": args.model} if args.provider == "whisper" else {}

    result = smart_transcribe(
        args.audio_path,
        provider=args.provider,
        language=args.language,
        **kwargs
    )

    print(f"\n转写结果 ({result['language']}):")
    print("-" * 50)
    print(result["text"])
    print("-" * 50)

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n转写结果已保存到: {args.json}")

    return result


if __name__ == "__main__":
    main()
