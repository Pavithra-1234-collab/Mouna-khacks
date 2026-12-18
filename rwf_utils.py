import io
from pathlib import PurePosixPath

import av
import cv2
import numpy as np
import torch


CLASS_TO_IDX = {"NonFight": 0, "Fight": 1}
FRAME_SIZE = (112, 112)
SAMPLE_EVERY_N = 5
SEQUENCE_LENGTH = 32


def label_from_sample_key(key):
    if not isinstance(key, str) or not key:
        raise ValueError("A non-empty WebDataset __key__ is required")

    parts = PurePosixPath(key.replace("\\", "/")).parts
    class_folders = [part for part in parts if part in CLASS_TO_IDX]
    if len(class_folders) != 1:
        raise ValueError(
            f"Expected exactly one Fight or NonFight folder in sample key {key!r}"
        )
    return CLASS_TO_IDX[class_folders[0]]


def sample_split_from_key(key):
    parts = PurePosixPath(key.replace("\\", "/")).parts
    split_folders = [part for part in parts if part in {"train", "val"}]
    if len(split_folders) > 1:
        raise ValueError(f"Ambiguous train/val folder in sample key {key!r}")
    return split_folders[0] if split_folders else None


def decode_sampled_frames(video_bytes, max_frames=SEQUENCE_LENGTH, every_n=SAMPLE_EVERY_N):
    if max_frames < 1 or every_n < 1:
        raise ValueError("max_frames and every_n must be positive")

    container = av.open(io.BytesIO(video_bytes))
    frames = []
    try:
        for index, frame in enumerate(container.decode(video=0)):
            if index % every_n == 0:
                frames.append(np.asarray(frame.to_image()))
                if len(frames) == max_frames:
                    break
    finally:
        container.close()

    if not frames:
        raise ValueError("No decodable video frames found")
    return np.stack(frames)


def prepare_rgb_sequence(frames_rgb):
    if len(frames_rgb) == 0:
        raise ValueError("At least one RGB frame is required")

    resized = []
    for frame in frames_rgb[:SEQUENCE_LENGTH]:
        frame = np.asarray(frame)
        if frame.ndim != 3 or frame.shape[2] != 3:
            raise ValueError("Expected RGB frames with three channels")
        resized.append(cv2.resize(frame, FRAME_SIZE))

    sequence = np.stack(resized)
    if len(sequence) < SEQUENCE_LENGTH:
        padding = np.repeat(
            sequence[-1:],
            SEQUENCE_LENGTH - len(sequence),
            axis=0,
        )
        sequence = np.concatenate((sequence, padding), axis=0)
    return sequence


def bgr_frame_to_rgb_sample(frame_bgr):
    frame_bgr = np.asarray(frame_bgr)
    if frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
        raise ValueError("Expected a BGR frame with three channels")
    frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    return cv2.resize(frame_rgb, FRAME_SIZE)


def rgb_frames_to_tensor(frames_rgb, device="cpu"):
    sequence = prepare_rgb_sequence(frames_rgb)
    tensor = torch.from_numpy(sequence).permute(0, 3, 1, 2).contiguous().float()
    return tensor.unsqueeze(0).to(device)
