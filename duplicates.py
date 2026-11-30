"""Potential-duplicate detection: geographic distance + image similarity.

Both thresholds are STARTING VALUES. Tune them on a small test set (several photos of the
same pothole vs. different potholes) and report the values you chose.
A flagged report is never deleted or rejected automatically; an admin decides.
"""
import math
import os

from PIL import Image

RADIUS_M = float(os.getenv("ROADGUARD_DUP_RADIUS_M", "25"))   # phone GPS error is often 5-10 m
MIN_SIMILARITY = float(os.getenv("ROADGUARD_DUP_SIM", "0.80"))  # 0..1, higher = more alike


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dlmb = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def ahash(img, size=8):
    """Average hash (64-bit) as a 16-char hex string."""
    g = img.convert("L").resize((size, size), Image.LANCZOS)
    px = list(g.getdata())
    avg = sum(px) / len(px)
    bits = "".join("1" if p >= avg else "0" for p in px)
    return f"{int(bits, 2):0{size * size // 4}x}"


def similarity(h1, h2):
    if not h1 or not h2:
        return 0.0
    dist = bin(int(h1, 16) ^ int(h2, 16)).count("1")
    return 1 - dist / (len(h1) * 4)


def find_duplicate(lat, lon, img_hash, existing):
    """Return the best candidate {id, distance_m, similarity} or None."""
    best = None
    for r in existing:
        if r["status"] == "Rejected":
            continue
        d = haversine_m(lat, lon, r["lat"], r["lon"])
        if d > RADIUS_M:
            continue
        s = similarity(img_hash, r.get("ahash"))
        if s >= MIN_SIMILARITY and (best is None or s > best["similarity"]):
            best = {"id": r["id"], "distance_m": d, "similarity": s}
    return best
