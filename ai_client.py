"""Call the AI inference API hosted in Google Colab (see colab/roadguard_colab_server.ipynb).

The local Streamlit app sends each image to  <API_URL>/predict  and gets boxes back as JSON.
If the call fails, the report is still saved and flagged for manual review (status "failed").
"""
import io
import time

import requests

import ai_service


def _headers(key):
    return {"X-API-Key": key, "ngrok-skip-browser-warning": "1"}


def health(url, key, timeout=10):
    """Return (ok, info) for the Colab server."""
    try:
        r = requests.get(f"{url}/health", headers=_headers(key), timeout=timeout)
        return r.ok, (r.json() if r.ok else f"HTTP {r.status_code}")
    except Exception as e:
        return False, str(e)


def predict_remote(img, url, key, timeout=90):
    """Same return shape as ai_service.predict(); never raises."""
    start = time.time()
    try:
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=90)
        r = requests.post(f"{url}/predict", headers=_headers(key), timeout=timeout,
                          files={"file": ("image.jpg", buf.getvalue(), "image/jpeg")})
        r.raise_for_status()
        data = r.json()
        boxes = sorted(
            [{"label": b["label"], "conf": float(b["conf"]), "xyxy": [float(v) for v in b["xyxy"]]}
             for b in data.get("boxes", [])],
            key=lambda b: -b["conf"])
        top = boxes[0] if boxes else None
        if not top:
            status = "no_damage"
        else:
            status = "low_confidence" if top["conf"] < ai_service.LOW_CONF else "ok"
        return {
            "status": status,
            "label": top["label"] if top else None,
            "confidence": top["conf"] if top else None,
            "boxes": boxes,
            "annotated": ai_service._annotate(img, boxes) if boxes else None,
            "model_version": "colab:" + str(data.get("model_version", "unknown")),
            "inference_ms": (time.time() - start) * 1000,
        }
    except Exception as e:
        return {"status": "failed", "label": None, "confidence": None, "boxes": [], "annotated": None,
                "model_version": "colab", "inference_ms": None, "error": str(e)}
