#!/usr/bin/env python3
"""
关键帧提取脚本
从视频中提取关键帧，支持按操作步骤检测（画面变化、场景切换）
"""

import cv2
import numpy as np
import os
import sys
import json
import argparse
from pathlib import Path
from typing import List, Dict, Tuple, Optional


def extract_frames_by_scene_change(
    video_path: str,
    output_dir: str,
    threshold: float = 30.0,
    min_scene_duration: float = 1.0,
    max_frames: int = 50
) -> List[Dict]:
    """
    通过场景变化检测提取关键帧
    """
    os.makedirs(output_dir, exist_ok=True)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"无法打开视频文件: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    min_frames_between_scenes = int(min_scene_duration * fps)

    keyframes = []
    prev_frame = None
    frame_count = 0
    last_keyframe_frame = 0

    print(f"视频信息: {fps} FPS, 总帧数: {total_frames}")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)

        if prev_frame is not None:
            diff = cv2.absdiff(prev_frame, gray)
            change_score = np.mean(diff)

            frames_since_last = frame_count - last_keyframe_frame
            if change_score > threshold and frames_since_last >= min_frames_between_scenes:
                timestamp = frame_count / fps
                frame_path = os.path.join(output_dir, f"frame_{len(keyframes):04d}.jpg")
                cv2.imwrite(frame_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])

                keyframes.append({
                    "timestamp": round(timestamp, 2),
                    "frame_path": frame_path,
                    "change_score": round(float(change_score), 2),
                    "frame_number": frame_count
                })
                last_keyframe_frame = frame_count
                print(f"提取关键帧 #{len(keyframes)}: {timestamp:.2f}s (变化分数: {change_score:.2f})")

                if len(keyframes) >= max_frames:
                    break

        prev_frame = gray
        frame_count += 1

    cap.release()

    if len(keyframes) < 3:
        print("场景变化检测不足，改用时间间隔提取...")
        keyframes = extract_frames_by_interval(video_path, output_dir, interval=3.0, max_frames=max_frames)

    return keyframes


def extract_frames_by_interval(
    video_path: str,
    output_dir: str,
    interval: float = 3.0,
    max_frames: int = 50
) -> List[Dict]:
    """
    按固定时间间隔提取关键帧
    """
    os.makedirs(output_dir, exist_ok=True)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"无法打开视频文件: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_interval = int(interval * fps)

    keyframes = []
    frame_count = 0

    print(f"按 {interval}s 间隔提取关键帧...")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_count % frame_interval == 0:
            timestamp = frame_count / fps
            frame_path = os.path.join(output_dir, f"frame_{len(keyframes):04d}.jpg")
            cv2.imwrite(frame_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])

            keyframes.append({
                "timestamp": round(timestamp, 2),
                "frame_path": frame_path,
                "change_score": 0,
                "frame_number": frame_count
            })
            print(f"提取关键帧 #{len(keyframes)}: {timestamp:.2f}s")

            if len(keyframes) >= max_frames:
                break

        frame_count += 1

    cap.release()
    return keyframes


def extract_frames_by_motion(
    video_path: str,
    output_dir: str,
    motion_threshold: float = 5000.0,
    max_frames: int = 50
) -> List[Dict]:
    """
    通过运动检测提取关键帧（检测操作节点）
    """
    os.makedirs(output_dir, exist_ok=True)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"无法打开视频文件: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)

    keyframes = []
    prev_frame = None
    frame_count = 0
    motion_frames = []

    print("通过运动检测提取关键帧...")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)

        if prev_frame is not None:
            diff = cv2.absdiff(prev_frame, gray)
            motion_score = np.sum(diff > 25)

            if motion_score > motion_threshold:
                motion_frames.append((frame_count, frame, motion_score))

        prev_frame = gray
        frame_count += 1

    cap.release()

    if motion_frames:
        grouped = []
        current_group = [motion_frames[0]]

        for i in range(1, len(motion_frames)):
            if motion_frames[i][0] - motion_frames[i-1][0] < fps * 2:
                current_group.append(motion_frames[i])
            else:
                grouped.append(current_group)
                current_group = [motion_frames[i]]
        grouped.append(current_group)

        for group in grouped[:max_frames]:
            frame_count, frame, _ = group[-1]
            timestamp = frame_count / fps
            frame_path = os.path.join(output_dir, f"frame_{len(keyframes):04d}.jpg")
            cv2.imwrite(frame_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])

            keyframes.append({
                "timestamp": round(timestamp, 2),
                "frame_path": frame_path,
                "change_score": 0,
                "frame_number": frame_count
            })
            print(f"提取关键帧 #{len(keyframes)}: {timestamp:.2f}s")

    return keyframes


def smart_extract_frames(
    video_path: str,
    output_dir: str,
    mode: str = "auto",
    max_frames: int = 50
) -> List[Dict]:
    """
    智能提取关键帧，自动选择最佳策略
    """
    if mode == "auto":
        keyframes = extract_frames_by_scene_change(video_path, output_dir, max_frames=max_frames)

        if len(keyframes) < 5:
            motion_frames = extract_frames_by_motion(video_path, output_dir + "_motion", max_frames=max_frames)
            all_timestamps = set(kf["timestamp"] for kf in keyframes)
            for mf in motion_frames:
                if mf["timestamp"] not in all_timestamps:
                    keyframes.append(mf)
                    all_timestamps.add(mf["timestamp"])

            keyframes.sort(key=lambda x: x["timestamp"])
            keyframes = keyframes[:max_frames]
    elif mode == "scene":
        keyframes = extract_frames_by_scene_change(video_path, output_dir, max_frames=max_frames)
    elif mode == "interval":
        keyframes = extract_frames_by_interval(video_path, output_dir, max_frames=max_frames)
    elif mode == "motion":
        keyframes = extract_frames_by_motion(video_path, output_dir, max_frames=max_frames)
    else:
        raise ValueError(f"未知的提取模式: {mode}")

    return keyframes


def main():
    parser = argparse.ArgumentParser(description="从视频中提取关键帧")
    parser.add_argument("video_path", help="视频文件路径")
    parser.add_argument("-o", "--output", default="./keyframes", help="输出目录")
    parser.add_argument("-m", "--mode", choices=["auto", "scene", "interval", "motion"],
                        default="auto", help="提取模式")
    parser.add_argument("-n", "--max-frames", type=int, default=50, help="最大提取帧数")
    parser.add_argument("--json", help="输出 JSON 文件路径")

    args = parser.parse_args()

    keyframes = smart_extract_frames(
        args.video_path,
        args.output,
        mode=args.mode,
        max_frames=args.max_frames
    )

    result = {
        "video_path": args.video_path,
        "total_keyframes": len(keyframes),
        "keyframes": keyframes
    }

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"关键帧信息已保存到: {args.json}")

    print(f"\n总计提取 {len(keyframes)} 个关键帧到 {args.output}")
    return result


if __name__ == "__main__":
    main()
