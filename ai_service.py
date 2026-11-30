"""AI layer: YOLO inference wrapper.

If a trained model file exists (default: models/best.pt) and `ultralytics` is installed,
real predictions are made. Otherwise the app runs in DEMO MODE with clearly labelled,
placeholder predictions so the interface can be developed and tested before training ends.
Demo predictions are NOT results and must never be reported as model performance.
"""
import hashlib
import os
import time
from pathlib import Path

from PIL import Image, ImageDraw

MODEL_PATH = Path(os.getenv("ROADGUARD_MODEL", Path(__file__).parent / "models" / "best.pt"))
LOW_CONF = float(os.getenv("ROADGUARD_LOW_CONF", "0.40"))  # below this -> "needs manual review"

# RDD2022 damage classes
LABELS = {
    "D00": "Longitudinal crack",
    "D10": "Transverse crack",
    "D20": "Alligator crack",
    "D40": "Pothole",
}


def load_model():
    """Return (model, version) or (None, 'demo')."""
    if MODEL_PATH.exists():
        try:
            from ultralytics import YOLO

            return YOLO(str(MODEL_PATH)), MODEL_PATH.name
        except Exception:
            return None, "demo"
    return None, "demo"


def _annotate(img, boxes):
    out = img.copy()
    d = ImageDraw.Draw(out)
    w = max(3, img.width // 200)
    for b in boxes:
        x1, y1, x2, y2 = b["xyxy"]
        d.rectangle([x1, y1, x2, y2], outline=(245, 158, 11), width=w)
        tag = f'{LABELS.get(b["label"], b["label"])} {b["conf"]:.2f}'
        d.rectangle([x1, max(0, y1 - 22), x1 + 8 * len(tag) + 8, y1], fill=(245, 158, 11))
        d.text((x1 + 4, max(0, y1 - 18)), tag, fill=(11, 18, 32))
    return out


def predict(img, model, version):
    """img: PIL RGB image. Returns a dict; never raises (failures keep the report)."""
    start = time.time()
    try:
        if model is None:  # ---- DEMO MODE ----
            h = int(hashlib.sha256(img.tobytes()[:4096]).hexdigest(), 16)
            code = list(LABELS)[h % 4]
            w, ht = img.size
            boxes = [{"label": code, "conf": 0.5 + (h % 40) / 100,
                      "xyxy": [w * 0.3, ht * 0.45, w * 0.7, ht * 0.85]}]
            status = "demo"
        else:
            res = model(img, verbose=False)[0]
            boxes = [
                {"label": res.names[int(c)], "conf": float(p), "xyxy": [float(v) for v in xy]}
                for c, p, xy in zip(res.boxes.cls, res.boxes.conf, res.boxes.xyxy.tolist())
            ]
            boxes.sort(key=lambda b: -b["conf"])
            if not boxes:
                status = "no_damage"
            else:
                status = "low_confidence" if boxes[0]["conf"] < LOW_CONF else "ok"
        top = boxes[0] if boxes else None
        return {
            "status": status,
            "label": top["label"] if top else None,
            "confidence": top["conf"] if top else None,
            "boxes": boxes,
            "annotated": _annotate(img, boxes) if boxes else None,
            "model_version": version,
            "inference_ms": (time.time() - start) * 1000,
        }
    except Exception as e:  # keep the report, send it to manual review
        return {"status": "failed", "label": None, "confidence": None, "boxes": [],
                "annotated": None, "model_version": version, "inference_ms": None, "error": str(e)}
