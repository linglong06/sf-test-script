#!/usr/bin/env python3
"""
音频提取脚本
从视频中提取音频轨道
"""

import subprocess
import os
import sys
import argparse
import json
from pathlib import Path


def extract_audio(
    video_path: str,
    output_path: str,
    audio_format: str = "wav",
    sample_rate: int = 16000,
    channels: int = 1
) -> str:
    """
    从视频中提取音频
    """
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    codec_map = {
        "wav": "pcm_s16le",
        "mp3": "libmp3lame",
        "aac": "aac"
    }

    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vn",
        "-acodec", codec_map.get(audio_format, "pcm_s16le"),
        "-ar", str(sample_rate),
        "-ac", str(channels),
        "-y",
        output_path
    ]

    print(f"正在提取音频: {video_path} -> {output_path}")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"音频提取成功: {output_path}")
        return output_path
    except subprocess.CalledProcessError as e:
        print(f"音频提取失败: {e.stderr}")
        raise RuntimeError(f"音频提取失败: {e.stderr}")
    except FileNotFoundError:
        raise RuntimeError("ffmpeg 未安装，请先安装 ffmpeg")


def get_video_info(video_path: str) -> dict:
    """
    获取视频文件信息
    """
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        video_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except Exception as e:
        print(f"获取视频信息失败: {e}")
        return {}


def main():
    parser = argparse.ArgumentParser(description="从视频中提取音频")
    parser.add_argument("video_path", help="视频文件路径")
    parser.add_argument("-o", "--output", help="输出音频文件路径")
    parser.add_argument("-f", "--format", choices=["wav", "mp3", "aac"],
                        default="wav", help="音频格式")
    parser.add_argument("-r", "--sample-rate", type=int, default=16000,
                        help="采样率")
    parser.add_argument("-c", "--channels", type=int, default=1,
                        help="声道数")

    args = parser.parse_args()

    if args.output:
        output_path = args.output
    else:
        video_dir = os.path.dirname(args.video_path)
        video_name = os.path.splitext(os.path.basename(args.video_path))[0]
        output_path = os.path.join(video_dir if video_dir else ".", f"{video_name}.{args.format}")

    extract_audio(
        args.video_path,
        output_path,
        audio_format=args.format,
        sample_rate=args.sample_rate,
        channels=args.channels
    )

    info = get_video_info(args.video_path)
    if info:
        duration = float(info.get("format", {}).get("duration", 0))
        print(f"音频时长: {duration:.2f} 秒")


if __name__ == "__main__":
    main()
