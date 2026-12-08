"""Write rendered frames to GIF, MP4 and PNG files."""

import os

import cv2 as cv
from loguru import logger
from PIL import Image

from . import config


def _scaled(img, scale):
    if scale == 1:
        return img
    return cv.resize(img, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)


def write_animation(frames, gif_path=None, mp4_path=None, frames_dir=None, scale=1.0):
    """Consume (phase, frame, image) tuples, writing whichever outputs are requested.

    The first frame of each phase and the final frame are held for
    config.PHASE_PAUSE_FRAMES frames so viewers can read the setup.
    """
    frame_ms = config.FRAME_DURATION_MS
    pause = config.PHASE_PAUSE_FRAMES
    gif_frames, durations = [], []
    video = None
    last = None
    count = 0

    if frames_dir:
        os.makedirs(frames_dir, exist_ok=True)

    def emit(img, repeats):
        nonlocal video
        if gif_path:
            rgb = cv.cvtColor(img, cv.COLOR_BGR2RGB)
            gif_frames.append(Image.fromarray(rgb).convert('P', palette=Image.ADAPTIVE, colors=128))
            durations.append(frame_ms * repeats)
        if mp4_path:
            if video is None:
                h, w = img.shape[:2]
                video = cv.VideoWriter(mp4_path, cv.VideoWriter_fourcc(*'mp4v'), 1000 / frame_ms, (w, h))
                if not video.isOpened():
                    raise RuntimeError(f"Could not open video writer for {mp4_path}")
            for _ in range(repeats):
                video.write(img)

    for _phase, f, img in frames:
        if frames_dir:
            cv.imwrite(os.path.join(frames_dir, f"frame_{count:03d}.png"), img)
        count += 1
        small = _scaled(img, scale)
        emit(small, pause if f == 0 else 1)
        last = small

    if last is not None:
        emit(last, pause)

    if video is not None:
        video.release()
        logger.info(f"Wrote {mp4_path}")
    if gif_path and gif_frames:
        gif_frames[0].save(gif_path, save_all=True, append_images=gif_frames[1:],
                           duration=durations, loop=0)
        logger.info(f"Wrote {gif_path}")
    if frames_dir:
        logger.info(f"Wrote {count} frames to {frames_dir}")
    return count
