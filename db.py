"""SQLite data layer for RoadGuard AI (users, reports, status history)."""
import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).parent
DB_PATH = Path(os.getenv("ROADGUARD_DB", BASE / "roadguard.db"))
UPLOAD_DIR = Path(os.getenv("ROADGUARD_UPLOADS", BASE / "uploads"))
STATUSES = ["Pending Review", "Verified", "In Progress", "Resolved", "Rejected"]
DEFAULT_ADMIN_PASSWORD = "admin123"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT UNIQUE NOT NULL,
  pw_hash TEXT NOT NULL,
  salt TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'user',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reports(
  id TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL,
  image_path TEXT NOT NULL,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  description TEXT,
  ai_status TEXT NOT NULL,
  ai_label TEXT,
  ai_conf REAL,
  model_version TEXT,
  inference_ms REAL,
  final_label TEXT,
  status TEXT NOT NULL DEFAULT 'Pending Review',
  ahash TEXT,
  duplicate_of TEXT,
  dup_distance_m REAL,
  dup_similarity REAL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS status_history(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  report_id TEXT NOT NULL,
  old_status TEXT,
  new_status TEXT NOT NULL,
  changed_by TEXT NOT NULL,
  note TEXT,
  changed_at TEXT NOT NULL
);
"""


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _conn():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")  # readers do not block the writer
    return c


def _run(sql, args=(), fetch=None):
    c = _conn()
    try:
        cur = c.execute(sql, args)
        c.commit()
        if fetch == "all":
            return [dict(r) for r in cur.fetchall()]
        if fetch == "one":
            r = cur.fetchone()
            return dict(r) if r else None
        return cur.lastrowid
    finally:
        c.close()


def init_db():
    c = _conn()
    try:
        c.executescript(SCHEMA)
        c.commit()
    finally:
        c.close()
    if not _run("SELECT id FROM users WHERE role='admin' LIMIT 1", fetch="one"):
        create_user("admin", os.getenv("ROADGUARD_ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD), "admin")


def admin_uses_default_password():
    return not os.getenv("ROADGUARD_ADMIN_PASSWORD")


# ---------- users ----------
def _hash(password, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 200_000).hex()


def create_user(username, password, role="user"):
    salt = secrets.token_hex(16)
    try:
        _run(
            "INSERT INTO users(username,pw_hash,salt,role,created_at) VALUES(?,?,?,?,?)",
            (username, _hash(password, salt), salt, role, now()),
        )
        return True
    except sqlite3.IntegrityError:
        return False


def verify_user(username, password):
    u = _run("SELECT * FROM users WHERE username=?", (username,), "one")
    if u and hmac.compare_digest(_hash(password, u["salt"]), u["pw_hash"]):
        return {"id": u["id"], "username": u["username"], "role": u["role"]}
    return None


# ---------- reports ----------
def new_report_id():
    for _ in range(20):
        rid = f"RG-{datetime.now():%Y%m%d}-{secrets.token_hex(2).upper()}"
        if not get_report(rid):
            return rid
    raise RuntimeError("Could not generate a unique report ID")


def add_report(r):
    t = now()
    data = {**r, "created_at": t, "updated_at": t, "status": "Pending Review"}
    cols = [
        "id", "user_id", "image_path", "lat", "lon", "description", "ai_status", "ai_label",
        "ai_conf", "model_version", "inference_ms", "status", "ahash", "duplicate_of",
        "dup_distance_m", "dup_similarity", "created_at", "updated_at",
    ]
    vals = [data.get(c) for c in cols]
    _run(f"INSERT INTO reports({','.join(cols)}) VALUES({','.join('?' * len(cols))})", vals)
    _run(
        "INSERT INTO status_history(report_id,old_status,new_status,changed_by,note,changed_at) VALUES(?,?,?,?,?,?)",
        (r["id"], None, "Pending Review", "system", "Report created", t),
    )


def get_report(rid):
    return _run("SELECT * FROM reports WHERE id=?", (rid.strip(),), "one")


def list_reports(status=None, label=None, user_id=None):
    where, args = [], []
    if status:
        where.append("status=?")
        args.append(status)
    if label:
        where.append("COALESCE(final_label, ai_label)=?")
        args.append(label)
    if user_id is not None:
        where.append("user_id=?")
        args.append(user_id)
    sql = "SELECT * FROM reports" + (" WHERE " + " AND ".join(where) if where else "")
    return _run(sql + " ORDER BY created_at DESC", args, "all")


def update_report(rid, admin_username, status, final_label, note):
    old = get_report(rid)
    if not old:
        return False
    t = now()
    _run("UPDATE reports SET status=?, final_label=?, updated_at=? WHERE id=?", (status, final_label, t, rid))
    _run(
        "INSERT INTO status_history(report_id,old_status,new_status,changed_by,note,changed_at) VALUES(?,?,?,?,?,?)",
        (rid, old["status"], status, admin_username, note, t),
    )
    return True


def history(rid):
    return _run("SELECT * FROM status_history WHERE report_id=? ORDER BY id", (rid,), "all")


def stats():
    rows = list_reports()
    out = {"total": len(rows), "by_status": {}, "by_label": {}, "by_day": {}, "reviewed": 0, "agree": 0}
    for r in rows:
        out["by_status"][r["status"]] = out["by_status"].get(r["status"], 0) + 1
        lab = r["final_label"] or r["ai_label"]
        if lab:
            out["by_label"][lab] = out["by_label"].get(lab, 0) + 1
        day = r["created_at"][:10]
        out["by_day"][day] = out["by_day"].get(day, 0) + 1
        if r["final_label"] and r["ai_label"]:
            out["reviewed"] += 1
            out["agree"] += int(r["final_label"] == r["ai_label"])
    return out
