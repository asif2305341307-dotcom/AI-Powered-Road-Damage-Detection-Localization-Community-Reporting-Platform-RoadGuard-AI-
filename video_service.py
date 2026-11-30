"""Road-video analysis helpers: sample frames, estimate where each frame was filmed."""
import os
import tempfile

import cv2
from PIL import Image


def extract_frames(data, every_sec=2.0, max_frames=40):
    """Return ([(seconds, PIL image), ...], duration_seconds). Samples one frame every `every_sec`."""
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        f.write(data)
        path = f.name
    try:
        cap = cv2.VideoCapture(path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        duration = total / fps if total else 0.0
        frames, t = [], 0.0
        while len(frames) < max_frames:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, frame = cap.read()
            if not ok:
                break
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            img.thumbnail((1280, 1280))
            frames.append((t, img))
            t += every_sec
            if duration and t > duration:
                break
        cap.release()
        return frames, duration
    finally:
        os.unlink(path)


def interpolate(lat1, lon1, lat2, lon2, t, duration):
    """Position of a frame assuming constant speed on a straight line from start to end.
    This is an APPROXIMATION; real GPS data (GPX) would be more accurate."""
    f = 0.0 if duration <= 0 else min(1.0, t / duration)
    return lat1 + (lat2 - lat1) * f, lon1 + (lon2 - lon1) * f
