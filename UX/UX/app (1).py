"""RoadGuard AI - Streamlit frontend.   Run:  streamlit run app.py"""
import io
import os

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

import ai_client
import ai_service
import business
import db
import duplicates
import maps
import video_service

st.set_page_config(page_title="RoadGuard AI", page_icon="🛣️", layout="wide")
db.init_db()

LABELS = ai_service.LABELS
MAX_BYTES = 5 * 1024 * 1024
DISCLAIMER = ("AI predictions are estimates that require human review. RoadGuard AI supports reporting "
              "and review; it does not replace road engineers or make official repair decisions.")
STATUS_ICON = {"Pending Review": "🟡", "Verified": "🟢", "In Progress": "🔵", "Resolved": "✅", "Rejected": "⚪"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@600;800&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
h1, h2, h3 { font-family: 'Outfit', sans-serif !important; letter-spacing: -0.01em; }
[data-testid="stSidebar"] { background: #0B1220; }
[data-testid="stSidebar"] * { color: #F1F4FA !important; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
  background: #F59E0B; color: #0B1220; border: 0; font-weight: 700; }
.hero { background: #0B1220; color: #fff; padding: 34px 38px 30px; border-radius: 16px;
  border-bottom: 8px solid #F59E0B; margin-bottom: 18px; }
.hero h1 { color: #fff; font-size: 54px; margin: 0 0 6px; }
.hero h1 span { color: #FFC24B; }
.hero p { color: #D5DCE9; font-size: 18px; margin: 0; max-width: 760px; }
.pill { display:inline-block; background:#F59E0B; color:#0B1220; border-radius:99px;
  padding:3px 13px; font-weight:600; font-size:13px; margin:12px 8px 0 0; }
.step { background:#0B1220; color:#fff; border-radius:12px; padding:14px 16px; height:100%; }
.step b { display:block; color:#FFC24B; font-family:'Outfit',sans-serif; font-size:26px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

if "user" not in st.session_state:
    st.session_state.user = None


@st.cache_resource(show_spinner="Loading AI model...")
def get_model():
    return ai_service.load_model()


def label_name(code):
    return LABELS.get(code, code) if code else "Not classified"


def cfg():
    """Connection settings: (Colab API URL, API key, Google Maps key). Sidebar values beat env vars."""
    ss = st.session_state
    url = (ss.get("api_url") or os.getenv("ROADGUARD_API_URL", "")).strip().rstrip("/")
    key = (ss.get("api_key") or os.getenv("ROADGUARD_API_KEY", "")).strip()
    gkey = (ss.get("gmaps_key") or os.getenv("GOOGLE_MAPS_API_KEY", "")).strip()
    return url, key, gkey


def run_ai(img):
    """Use the Colab API if a URL is set, otherwise the local model (or demo mode)."""
    url, key, _ = cfg()
    if url:
        return ai_client.predict_remote(img, url, key)
    model, version = get_model()
    return ai_service.predict(img, model, version)


def store_report(user, img, lat, lon, desc, ai):
    """Save image + report, flag a possible duplicate. Returns (report_id, duplicate_candidate)."""
    h = duplicates.ahash(img)
    dup = duplicates.find_duplicate(lat, lon, h, db.list_reports())
    rid = db.new_report_id()
    path = db.UPLOAD_DIR / f"{rid}.jpg"
    img.save(path, "JPEG", quality=88)
    db.add_report({
        "id": rid, "user_id": user["id"], "image_path": str(path), "lat": lat, "lon": lon,
        "description": desc, "ai_status": ai["status"], "ai_label": ai["label"],
        "ai_conf": ai["confidence"], "model_version": ai["model_version"],
        "inference_ms": ai["inference_ms"], "ahash": h,
        "duplicate_of": dup["id"] if dup else None,
        "dup_distance_m": dup["distance_m"] if dup else None,
        "dup_similarity": dup["similarity"] if dup else None,
    })
    return rid, dup


def is_admin():
    u = st.session_state.user
    return bool(u and u["role"] == "admin")


def prepare_image(uploaded):
    """Validate and normalise an upload. Re-saving drops EXIF (incl. hidden GPS) for privacy."""
    if uploaded.size > MAX_BYTES:
        raise ValueError("File is larger than 5 MB.")
    raw = uploaded.getvalue()
    Image.open(io.BytesIO(raw)).verify()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    img.thumbnail((1600, 1600))
    return img


def ai_message(ai_status):
    if ai_status == "demo":
        st.info("Demo mode: no trained model is connected yet, so this prediction is a placeholder.")
    elif ai_status == "low_confidence":
        st.warning("The AI is not confident about this image. It is flagged for manual review.")
    elif ai_status == "no_damage":
        st.info("The AI did not detect damage. The report is kept for manual review.")
    elif ai_status == "failed":
        st.warning("The AI was unavailable for this image. The report is kept for manual review.")


def report_card(r, show_image=True):
    c1, c2 = st.columns([1, 1.2])
    with c1:
        if show_image:
            try:
                st.image(r["image_path"], use_container_width=True)
            except Exception:
                st.caption("Image not available.")
    with c2:
        st.markdown(f"### {r['id']}")
        st.markdown(f"**Status:** {STATUS_ICON.get(r['status'], '')} {r['status']}")
        conf = f" ({r['ai_conf']:.0%})" if r["ai_conf"] is not None else ""
        st.markdown(f"**AI prediction:** {label_name(r['ai_label'])}{conf}")
        if r["final_label"]:
            st.markdown(f"**Verified type:** {label_name(r['final_label'])}")
        st.markdown(f"**Location:** {r['lat']:.5f}, {r['lon']:.5f}")
        st.markdown(f"**Submitted:** {r['created_at']} UTC")
        if r["description"]:
            st.markdown(f"**Description:** {r['description']}")
        ai_message(r["ai_status"])


# ------------------------------------------------------------------ pages
def page_home():
    st.markdown(
        '<div class="hero"><h1>Road<span>Guard</span> AI</h1>'
        "<p>Report road damage with a photo and a location. AI suggests the damage type, "
        "an administrator verifies it, and you can track it to resolution.</p>"
        '<span class="pill">Detect</span><span class="pill">Locate</span>'
        '<span class="pill">Report</span><span class="pill">Monitor</span></div>',
        unsafe_allow_html=True,
    )
    s = db.stats()
    m = st.columns(3)
    m[0].metric("Reports submitted", s["total"])
    m[1].metric("Pending review", s["by_status"].get("Pending Review", 0))
    m[2].metric("Verified or resolved", s["by_status"].get("Verified", 0) + s["by_status"].get("Resolved", 0))
    st.subheader("How it works")
    steps = ["Upload a road photo and location", "AI predicts damage type and confidence",
             "Report gets a unique ID (Pending Review)", "Admin verifies and updates the status"]
    cols = st.columns(4)
    for i, (c, t) in enumerate(zip(cols, steps), 1):
        c.markdown(f'<div class="step"><b>0{i}</b>{t}</div>', unsafe_allow_html=True)
    st.caption(DISCLAIMER)


def page_submit():
    st.header("Submit a road damage report")
    user = st.session_state.user
    if not user:
        st.info("Please log in or register first (sidebar > Login / Register).")
        return
    _, _, gkey = cfg()
    with st.expander("Pick the location on the map"):
        components.html(maps.picker_html(gkey) if gkey else maps.osm_picker_html(), height=470)
        st.caption("Click the road on the map, copy the coordinates, then type them into the fields below.")
    with st.form("submit_form"):
        up = st.file_uploader("Road image (JPG or PNG, max 5 MB)", type=["jpg", "jpeg", "png"])
        c1, c2 = st.columns(2)
        lat = c1.number_input("Latitude", value=23.8103, min_value=-90.0, max_value=90.0, format="%.6f")
        lon = c2.number_input("Longitude", value=90.4125, min_value=-180.0, max_value=180.0, format="%.6f")
        desc = st.text_area("Description (optional)", max_chars=500)
        go = st.form_submit_button("Submit report", type="primary")
    st.caption("Enter the coordinates manually (for example from your maps app). "
               "Photo location data (EXIF) is removed on upload.")
    if not go:
        return
    if up is None:
        st.error("Please choose an image.")
        return
    try:
        img = prepare_image(up)
    except Exception as e:
        st.error(f"Could not use this image: {e}")
        return

    with st.spinner("Analysing image..."):
        ai = run_ai(img)
    rid, dup = store_report(user, img, lat, lon, desc.strip() or None, ai)
    st.success(f"Report submitted. Your report ID is **{rid}**. Save it to track the status.")
    if dup:
        st.info(f"A similar report may already exist ({dup['id']}). Yours was still saved; "
                "an administrator will review it.")
    r = db.get_report(rid)
    if ai["annotated"] is not None:
        st.image(ai["annotated"], caption="AI-marked region (estimate)", use_container_width=True)
    report_card(r, show_image=ai["annotated"] is None)
    st.caption(DISCLAIMER)


def page_track():
    st.header("Track a report")
    rid = st.text_input("Report ID", placeholder="RG-20261124-AB12")
    if not rid:
        return
    r = db.get_report(rid)
    if not r:
        st.error("No report found with that ID.")
        return
    report_card(r)
    st.subheader("Status history")
    hist = pd.DataFrame(db.history(r["id"]))[["changed_at", "old_status", "new_status", "note"]]
    st.dataframe(hist, hide_index=True, use_container_width=True)


def page_map():
    st.header("Map and list of reports")
    f1, f2 = st.columns(2)
    status = f1.selectbox("Status", ["All"] + db.STATUSES)
    label = f2.selectbox("Damage type", ["All"] + list(LABELS), format_func=lambda c: "All" if c == "All" else label_name(c))
    rows = db.list_reports(None if status == "All" else status, None if label == "All" else label)
    if not rows:
        st.info("No reports match these filters yet.")
        return
    df = pd.DataFrame(rows)
    _, _, gkey = cfg()
    shown = [r for r in rows if r["status"] != "Rejected"]
    if gkey:
        components.html(maps.reports_html(shown, LABELS, gkey), height=600)
    else:
        components.html(maps.osm_reports_html(shown, LABELS), height=600)
    st.caption("Red = verified, amber = pending review, blue = in progress, green = resolved. "
               + ("Google Maps." if gkey else "Free OpenStreetMap (add a Google Maps key in the sidebar to use Google Maps)."))
    view = df[["id", "status", "ai_label", "final_label", "lat", "lon", "created_at"]].copy()
    view["ai_label"] = view["ai_label"].map(label_name)
    view["final_label"] = view["final_label"].map(lambda c: label_name(c) if c else "")
    st.dataframe(view, hide_index=True, use_container_width=True)


def page_mine():
    st.header("My reports")
    user = st.session_state.user
    if not user:
        st.info("Please log in to see your reports.")
        return
    rows = db.list_reports(user_id=user["id"])
    if not rows:
        st.info("You have not submitted any reports yet.")
    for r in rows:
        with st.container(border=True):
            report_card(r)


def page_admin():
    st.header("Admin review")
    if not is_admin():
        st.warning("Administrator access required.")
        return
    status = st.selectbox("Show", ["Pending Review"] + [s for s in db.STATUSES if s != "Pending Review"] + ["All"])
    rows = db.list_reports(None if status == "All" else status)
    # AI trouble first, then newest
    prio = {"failed": 0, "low_confidence": 1, "no_damage": 2}
    rows.sort(key=lambda r: prio.get(r["ai_status"], 3))
    if not rows:
        st.success("Nothing in this queue.")
        return
    rid = st.selectbox("Report", [r["id"] for r in rows],
                       format_func=lambda i: next(f"{r['id']}  |  {r['status']}  |  AI: {r['ai_status']}" for r in rows if r["id"] == i))
    r = db.get_report(rid)
    report_card(r)
    if r["duplicate_of"]:
        other = db.get_report(r["duplicate_of"])
        with st.container(border=True):
            st.markdown(f"**Possible duplicate of {r['duplicate_of']}** "
                        f"({r['dup_distance_m']:.0f} m away, similarity {r['dup_similarity']:.0%})")
            if other:
                st.image(other["image_path"], width=240)
            st.caption("Review the earlier report. Nothing is merged or deleted automatically.")
    with st.form("review_form"):
        codes = list(LABELS)
        cur = r["final_label"] or r["ai_label"]
        label = st.selectbox("Verified damage type", codes, index=codes.index(cur) if cur in codes else 0,
                             format_func=label_name)
        new_status = st.selectbox("Status", db.STATUSES, index=db.STATUSES.index(r["status"]))
        note = st.text_input("Note (optional)")
        save = st.form_submit_button("Save review", type="primary")
    if save:
        db.update_report(r["id"], st.session_state.user["username"], new_status, label, note.strip() or None)
        st.success("Saved.")
        st.rerun()
    st.subheader("Status history")
    st.dataframe(pd.DataFrame(db.history(r["id"]))[["changed_at", "changed_by", "old_status", "new_status", "note"]],
                 hide_index=True, use_container_width=True)


def page_analytics():
    st.header("Analytics")
    if not is_admin():
        st.warning("Administrator access required.")
        return
    s = db.stats()
    if not s["total"]:
        st.info("No reports yet.")
        return
    m = st.columns(3)
    m[0].metric("Total reports", s["total"])
    m[1].metric("Reviewed by admin", s["reviewed"])
    m[2].metric("AI agrees with admin", f"{s['agree'] / s['reviewed']:.0%}" if s["reviewed"] else "n/a")
    st.caption("The agreement rate comes from real admin reviews. It is a rough signal, not a model evaluation: "
               "use a held-out test set for official metrics.")
    c1, c2 = st.columns(2)
    c1.subheader("By status")
    c1.bar_chart(pd.Series(s["by_status"]))
    c2.subheader("By damage type")
    c2.bar_chart(pd.Series({label_name(k): v for k, v in s["by_label"].items()}))
    st.subheader("Reports per day")
    st.line_chart(pd.Series(s["by_day"]).sort_index())


def page_route():
    st.header("Route safety check")
    st.caption("Enter where you are going. The map shows the routes and the reported road damage along each one.")
    _, _, gkey = cfg()
    rows = [r for r in db.list_reports() if r["status"] != "Rejected"]
    if gkey:
        components.html(maps.route_html(rows, LABELS, gkey), height=780)
    else:
        st.info("Using the free OpenStreetMap route finder (no key needed). Type place names, "
                "or coordinates like 23.84, 90.41. Add a Google Maps key in the sidebar to use Google Maps instead.")
        components.html(maps.osm_route_html(rows, LABELS), height=780)
    st.caption("Red = verified by an administrator, amber = not yet verified. Only reported damage is shown: "
               "no marker does not guarantee a good road.")


def page_video():
    st.header("Road video analysis")
    st.caption("Upload a video filmed from a vehicle. One frame is analysed every few seconds. "
               "Where each frame was filmed is estimated from the start and end points you enter "
               "(constant speed on a straight line), so locations are approximate.")
    up = st.file_uploader("Road video (MP4, MOV, AVI or MKV, max 100 MB)", type=["mp4", "mov", "avi", "mkv"])
    c = st.columns(4)
    lat1 = c[0].number_input("Start latitude", value=23.8103, format="%.6f")
    lon1 = c[1].number_input("Start longitude", value=90.4125, format="%.6f")
    lat2 = c[2].number_input("End latitude", value=23.8203, format="%.6f")
    lon2 = c[3].number_input("End longitude", value=90.4225, format="%.6f")
    every = st.slider("Analyse one frame every (seconds)", 1.0, 5.0, 2.0, 0.5)
    if st.button("Analyse video", type="primary"):
        if up is None:
            st.error("Please choose a video.")
        elif up.size > 100 * 1024 * 1024:
            st.error("The video is larger than 100 MB.")
        else:
            with st.spinner("Reading video..."):
                frames, duration = video_service.extract_frames(up.getvalue(), every)
            if not frames:
                st.error("Could not read any frames from this video.")
            else:
                results, bar = [], st.progress(0.0)
                for i, (t, img) in enumerate(frames):
                    la, lo = video_service.interpolate(lat1, lon1, lat2, lon2, t, duration)
                    results.append({"t": t, "lat": la, "lon": lo, "img": img, "ai": run_ai(img)})
                    bar.progress((i + 1) / len(frames))
                st.session_state["video_result"] = {"results": results, "duration": duration}
    vr = st.session_state.get("video_result")
    if not vr:
        return
    results = vr["results"]
    hits = [x for x in results if x["ai"]["status"] in ("ok", "low_confidence", "demo")]
    failed = sum(1 for x in results if x["ai"]["status"] == "failed")
    m = st.columns(3)
    m[0].metric("Frames analysed", len(results))
    m[1].metric("Frames with damage", len(hits))
    m[2].metric("Video length", f"{vr['duration']:.0f} s")
    if any(x["ai"]["status"] == "demo" for x in results):
        st.info("Demo mode: no trained model is connected, so these detections are placeholders.")
    if failed:
        st.warning(f"The AI could not analyse {failed} frame(s). Check the Colab connection in the sidebar.")
    if hits:
        st.dataframe(pd.DataFrame([{
            "time (s)": round(x["t"]), "damage": label_name(x["ai"]["label"]),
            "confidence": f"{x['ai']['confidence']:.0%}", "approx. lat": round(x["lat"], 5),
            "approx. lon": round(x["lon"], 5)} for x in hits]), hide_index=True, use_container_width=True)
        cols = st.columns(3)
        for i, x in enumerate(hits[:12]):
            cols[i % 3].image(x["ai"]["annotated"], caption=f"{x['t']:.0f} s", use_container_width=True)
        user = st.session_state.user
        if st.button("Save detections as reports (Pending Review)"):
            if not user:
                st.error("Please log in to save reports.")
            else:
                n = 0
                for x in hits[:20]:
                    store_report(user, x["img"], x["lat"], x["lon"], f"From video at {x['t']:.0f} s", x["ai"])
                    n += 1
                st.success(f"Saved {n} report(s). Administrators will review them.")
    else:
        st.success("No damage detected in the analysed frames.")


def page_business():
    business.render()


def page_login():
    st.header("Login / Register")
    user = st.session_state.user
    if user:
        st.success(f"Logged in as **{user['username']}** ({user['role']}).")
        if st.button("Log out"):
            st.session_state.user = None
            st.rerun()
        return
    t1, t2 = st.tabs(["Login", "Register"])
    with t1:
        with st.form("login_form"):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            ok = st.form_submit_button("Login", type="primary")
        if ok:
            found = db.verify_user(u.strip(), p)
            if found:
                st.session_state.user = found
                st.rerun()
            st.error("Wrong username or password.")
        if db.admin_uses_default_password():
            st.caption("Admin account uses the default password. Set ROADGUARD_ADMIN_PASSWORD before real use.")
    with t2:
        with st.form("register_form"):
            u2 = st.text_input("Choose a username")
            p2 = st.text_input("Choose a password (min 8 characters)", type="password")
            ok2 = st.form_submit_button("Create account", type="primary")
        if ok2:
            if len(u2.strip()) < 3 or len(p2) < 8:
                st.error("Username needs 3+ characters and password 8+ characters.")
            elif db.create_user(u2.strip(), p2):
                st.success("Account created. You can log in now.")
            else:
                st.error("That username is taken.")


# ------------------------------------------------------------------ navigation
PAGES = {
    "Home": page_home, "Submit Report": page_submit, "Track Report": page_track,
    "Map & Reports": page_map, "Route Safety": page_route, "Video Analysis": page_video,
    "Business": page_business, "My Reports": page_mine, "Admin Review": page_admin,
    "Analytics": page_analytics, "Login / Register": page_login,
}


def main():
    with st.sidebar:
        st.markdown("## 🛣️ RoadGuard AI")
        user = st.session_state.user
        st.caption(f"Signed in: {user['username']}" if user else "Not signed in")
        names = ["Home", "Submit Report", "Track Report", "Map & Reports", "Route Safety",
                 "Video Analysis", "Business"]
        if user:
            names.append("My Reports")
        if is_admin():
            names += ["Admin Review", "Analytics"]
        names.append("Login / Register")
        choice = st.radio("Go to", names, label_visibility="collapsed")
        with st.expander("Connections"):
            st.text_input("Colab API URL", key="api_url", placeholder="https://xxxx.trycloudflare.com")
            st.text_input("Colab API key", key="api_key", type="password")
            st.text_input("Google Maps API key", key="gmaps_key", type="password")
            if st.button("Test AI connection"):
                url, key, _ = cfg()
                if not url:
                    st.warning("No Colab URL set: the local model or demo mode is used.")
                else:
                    ok, info = ai_client.health(url, key)
                    st.success("Connected.") if ok else st.error(f"Not reachable: {info}")
        st.caption("SE331 Capstone · Team 04 · Daffodil International University")
    PAGES[choice]()


main()
