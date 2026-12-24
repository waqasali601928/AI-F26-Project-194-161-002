from pathlib import Path
import hashlib
import hmac
import inspect
import io
import os
import pandas as pd
import streamlit as st
from vector_store import CourseVectorStore
from hybrid_recommender import HybridCourseRecommender
from database import RegistrationDB, MAX_CREDIT_HOURS

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_CSV = BASE_DIR / "data" / "courses_catalog.csv"
DB_PATH = BASE_DIR / "data" / "registration.db"
CHROMA_DIR = BASE_DIR / "chroma_db"
DISPLAY_LIMIT = 8

ENV_ADMIN_USERNAME = os.getenv("UNIVERSITY_ADMIN_USERNAME", "").strip().lower()
ENV_ADMIN_NAME = os.getenv("UNIVERSITY_ADMIN_NAME", "University Registrar Admin").strip()
ENV_ADMIN_PASS = os.getenv("UNIVERSITY_ADMIN_PASS", "")

st.set_page_config(page_title="AI Course Registration v2", page_icon="🎓", layout="wide")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    .stApp {
        background:
            radial-gradient(circle at 12% 0%, rgba(37, 99, 235, 0.08), transparent 36%),
            radial-gradient(circle at 92% 8%, rgba(14, 165, 233, 0.08), transparent 34%),
            #f4f7fb;
    }

    .block-container {
        padding-top: 2.8rem !important;
        padding-bottom: 2.5rem;
        max-width: 1320px;
    }

    /* Sidebar polish */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0b1324 0%, #111c33 100%);
        border-right: 1px solid rgba(148, 163, 184, 0.18);
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] .stCaption {
        color: #e2e8f0 !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(148, 163, 184, 0.25);
        border-radius: 12px;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary {
        color: #f8fafc !important;
        font-weight: 600;
    }
    [data-testid="stSidebar"] [data-testid="stAlert"] {
        background: rgba(16, 185, 129, 0.16);
        border: 1px solid rgba(52, 211, 153, 0.4);
        color: #d1fae5;
        border-radius: 12px;
    }

    /* Hero banner */
    .hero-box {
        position: relative;
        padding: 24px 28px;
        border-radius: 18px;
        background: linear-gradient(135deg, #091122 0%, #132c63 52%, #1d4ed8 100%);
        color: #ffffff;
        margin-bottom: 16px;
        box-shadow: 0 16px 36px rgba(15, 23, 42, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.14);
        overflow: visible;
    }
    .hero-badge {
        display: inline-block;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        padding: 4px 11px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.26);
        margin-bottom: 10px;
        line-height: 1.3;
    }
    .hero-box h3 {
        margin: 0;
        font-size: 1.65rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        line-height: 1.25;
    }
    .hero-box p {
        margin: 6px 0 0 0;
        color: rgba(226, 232, 240, 0.94);
        font-size: 0.96rem;
    }

    /* Session strip */
    .session-strip {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        align-items: center;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-left: 4px solid #2563eb;
        border-radius: 14px;
        padding: 12px 16px;
        margin-bottom: 16px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
    }
    .session-chip {
        font-size: 0.85rem;
        color: #1e293b;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        padding: 5px 11px;
        border-radius: 999px;
    }
    .session-chip strong {
        color: #0f172a;
    }

    /* Metric cards */
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 14px 16px;
        box-shadow: 0 6px 18px rgba(15, 23, 42, 0.04);
        transition: transform 0.16s ease, box-shadow 0.16s ease;
    }
    [data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 24px rgba(15, 23, 42, 0.08);
    }
    [data-testid="stMetricLabel"] {
        color: #64748b !important;
        font-weight: 600 !important;
        font-size: 0.72rem !important;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        line-height: 1.25 !important;
    }
    [data-testid="stMetricValue"] {
        color: #0f172a !important;
        font-weight: 800 !important;
        font-variant-numeric: tabular-nums;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: #ffffff;
        padding: 6px;
        border-radius: 14px;
        border: 1px solid #e2e8f0;
        margin-bottom: 14px;
        flex-wrap: wrap;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 9px 16px;
        font-weight: 600;
        color: #475569;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #1d4ed8 0%, #2563eb 100%) !important;
        color: #ffffff !important;
    }

    /* Buttons */
    .stButton > button,
    .stDownloadButton > button,
    .stFormSubmitButton > button {
        border-radius: 11px !important;
        font-weight: 600 !important;
        transition: all 0.15s ease !important;
    }
    .stButton > button:disabled,
    .stFormSubmitButton > button:disabled {
        opacity: 1 !important;
        background: #e2e8f0 !important;
        color: #475569 !important;
        border: 1px solid #cbd5e1 !important;
    }
    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"] {
        background: linear-gradient(135deg, #1d4ed8 0%, #2563eb 100%) !important;
        color: #ffffff !important;
        border: none !important;
        box-shadow: 0 8px 18px rgba(37, 99, 235, 0.24) !important;
    }
    .stButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button[kind="primary"]:hover {
        filter: brightness(1.06);
        transform: translateY(-1px);
    }

    /* Bordered course cards */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #ffffff;
        border: 1px solid #e2e8f0 !important;
        border-radius: 16px !important;
        padding: 8px 12px;
        box-shadow: 0 6px 20px rgba(15, 23, 42, 0.04);
    }
    .course-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin: 6px 0 10px 0;
    }
    .pill {
        font-size: 0.78rem;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 999px;
        background: #eff6ff;
        color: #1e40af;
        border: 1px solid #dbeafe;
    }
    .pill-muted {
        background: #f1f5f9;
        color: #334155;
        border-color: #e2e8f0;
    }
    .pill-ok {
        background: #ecfdf5;
        color: #065f46;
        border-color: #a7f3d0;
    }

    /* Dataframes */
    [data-testid="stDataFrame"] {
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        overflow: hidden;
        background: #ffffff;
    }
    </style>
    <div class="hero-box">
        <div class="hero-badge">University Registrar Suite • v2</div>
        <h3>🎓 AI-Based Course Registration System v2</h3>
        <p>Degree-aware registration, credit hour limits (max 22 CH), student forms, and AI recommendations</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if not DATA_CSV.exists():
    st.error(f"Catalog file not found: {DATA_CSV}")
    st.stop()

df = pd.read_csv(DATA_CSV)
if "degree" not in df.columns:
    df["degree"] = "General / CS"
df["degree"] = df["degree"].fillna("General").astype(str).str.strip()

if "semester" not in df.columns:
    df["semester"] = "All Semesters"
df["semester"] = df["semester"].fillna("All Semesters").astype(str).str.strip()

df["course_id"] = df["course_id"].astype(str).str.strip().str.upper()
df["seats_total"] = pd.to_numeric(df.get("seats_total", 0), errors="coerce").fillna(0).astype(int)
df["seats_taken"] = pd.to_numeric(df.get("seats_taken", 0), errors="coerce").fillna(0).astype(int)
df = RegistrationDB.assign_degree_credits(df)

catalog_sig = tuple(
    zip(
        df["course_id"],
        df["degree"],
        df["semester"],
        df["title"].astype(str),
        df["credit_hours"].astype(int),
    )
)


@st.cache_resource
def load_db(db_file: str, signature: tuple, _data_df: pd.DataFrame) -> RegistrationDB:
    database = RegistrationDB(db_file)
    database.sync_courses(_data_df)
    return database


@st.cache_resource
def load_engine(signature: tuple, _data_df: pd.DataFrame) -> HybridCourseRecommender:
    store = CourseVectorStore(persist_dir=str(CHROMA_DIR))
    store.index_courses(_data_df)
    peers = {}
    return HybridCourseRecommender(store, enrollments_by_student=peers)


def _hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _escape_pdf_text(text: str) -> str:
    safe = (
        str(text or "")
        .replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )
    return safe.encode("latin-1", errors="replace").decode("latin-1")


def _build_forms_csv(forms: list[dict]) -> bytes:
    rows = []
    for f in forms:
        courses = f.get("courses") or []
        total_courses = f.get("total_courses", len(courses))
        total_credits = f.get(
            "total_credits",
            sum(int(c.get("credit_hours", 3)) for c in courses),
        )
        if courses:
            for c in courses:
                rows.append(
                    {
                        "form_id": f.get("form_id"),
                        "student_name": f.get("student_name", ""),
                        "student_id": f.get("student_id", ""),
                        "degree": f.get("degree", ""),
                        "semester": f.get("semester", ""),
                        "total_courses": total_courses,
                        "total_credits": total_credits,
                        "submitted_at": f.get("submitted_at", ""),
                        "course_id": c.get("course_id", ""),
                        "course_title": c.get("title", ""),
                        "credit_hours": c.get("credit_hours", 3),
                        "status": c.get("status", "ENROLLED"),
                    }
                )
        else:
            rows.append(
                {
                    "form_id": f.get("form_id"),
                    "student_name": f.get("student_name", ""),
                    "student_id": f.get("student_id", ""),
                    "degree": f.get("degree", ""),
                    "semester": f.get("semester", ""),
                    "total_courses": total_courses,
                    "total_credits": total_credits,
                    "submitted_at": f.get("submitted_at", ""),
                    "course_id": "",
                    "course_title": "",
                    "credit_hours": 0,
                    "status": "",
                }
            )
    return pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig")


def _build_form_pdf(form_data: dict, max_credits: int, admin_username: str) -> bytes:
    courses = form_data.get("courses") or []
    total_credits = form_data.get(
        "total_credits",
        sum(int(c.get("credit_hours", 3)) for c in courses),
    )
    lines = [
        "AI-Based Course Registration System v2",
        f"Official Course Registration Receipt - Form #{form_data.get('form_id')}",
        "-" * 72,
        f"Student Name : {form_data.get('student_name', '')}",
        f"Roll Number  : {form_data.get('student_id', '')}",
        f"Degree       : {form_data.get('degree', '')}",
        f"Semester     : {form_data.get('semester', '')}",
        f"Total Credits: {total_credits} / {max_credits} CH",
        f"Submitted At : {form_data.get('submitted_at', '')}",
        f"Exported By  : {admin_username}",
        "-" * 72,
        "Registered Courses:",
    ]
    for idx, c in enumerate(courses, start=1):
        lines.append(
            f"{idx}. {c.get('course_id', '')} - {c.get('title', '')} "
            f"({c.get('credit_hours', 3)} CH, {c.get('status', 'ENROLLED')})"
        )

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        buf = io.BytesIO()
        pdf = canvas.Canvas(buf, pagesize=A4)
        _, height = A4
        y = height - 50
        for i, line in enumerate(lines):
            pdf.setFont("Helvetica-Bold" if i < 2 else "Helvetica", 12 if i == 1 else 10)
            pdf.drawString(45, y, _escape_pdf_text(line))
            y -= 18
            if y < 60:
                pdf.showPage()
                y = height - 50
        pdf.save()
        return buf.getvalue()
    except Exception:
        content_cmds = ["BT", "/F1 11 Tf", "15 TL", "45 780 Td"]
        for i, line in enumerate(lines):
            escaped = _escape_pdf_text(line)
            if i == 0:
                content_cmds.append(f"({escaped}) Tj")
            else:
                content_cmds.append(f"T* ({escaped}) Tj")
        content_cmds.append("ET")
        stream_bytes = "\n".join(content_cmds).encode("latin-1", errors="replace")

        objects = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
            (
                b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
            ),
            b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
            (
                f"5 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("ascii")
                + stream_bytes
                + b"\nendstream endobj\n"
            ),
        ]

        out = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for obj in objects:
            offsets.append(len(out))
            out.extend(obj)

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        out.extend(
            f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
        )
        return bytes(out)


def _ensure_admin_table(database: RegistrationDB) -> None:
    with database._lock:
        info_rows = database.conn.execute("PRAGMA table_info(admin_users)").fetchall()
        cols = {row[1] for row in info_rows}
        if info_rows and "username" not in cols:
            database.conn.execute("DROP TABLE admin_users")

        database.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_users (
                username TEXT PRIMARY KEY,
                admin_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT
            )
            """
        )
        if ENV_ADMIN_USERNAME and ENV_ADMIN_PASS:
            existing = database.conn.execute(
                "SELECT username FROM admin_users WHERE LOWER(TRIM(username)) = ?",
                (ENV_ADMIN_USERNAME,),
            ).fetchone()
            if not existing:
                database.conn.execute(
                    """
                    INSERT INTO admin_users (username, admin_name, password_hash, created_at)
                    VALUES (?, ?, ?, datetime('now'))
                    """,
                    (ENV_ADMIN_USERNAME, ENV_ADMIN_NAME, _hash_pw(ENV_ADMIN_PASS)),
                )
        database.conn.commit()


def _ensure_audit_table(database: RegistrationDB) -> None:
    with database._lock:
        database.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_username TEXT NOT NULL,
                action TEXT NOT NULL,
                target_id TEXT DEFAULT '',
                details TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now'))
            )
            """
        )
        database.conn.commit()


def _log_audit(
    database: RegistrationDB,
    admin_username: str,
    action: str,
    target_id: str = "",
    details: str = "",
) -> None:
    with database._lock:
        try:
            database.conn.execute(
                """
                INSERT INTO audit_logs (admin_username, action, target_id, details, created_at)
                VALUES (?, ?, ?, ?, datetime('now'))
                """,
                (
                    (admin_username or "unknown").strip().lower(),
                    action.strip(),
                    str(target_id or ""),
                    str(details or ""),
                ),
            )
            database.conn.commit()
        except Exception:
            database.conn.rollback()


def _list_audit_logs(database: RegistrationDB, limit: int = 100) -> list[dict]:
    with database._lock:
        rows = database.conn.execute(
            """
            SELECT log_id, admin_username, action, target_id, details, created_at
            FROM audit_logs
            ORDER BY log_id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
    return [
        {
            "log_id": r[0],
            "admin_username": r[1],
            "action": r[2],
            "target_id": r[3],
            "details": r[4],
            "created_at": r[5],
        }
        for r in rows
    ]


def _validate_form_credits(
    course_ids: list[str], credits_lookup: dict[str, int], max_credits: int
) -> tuple[bool, int, str]:
    total_ch = sum(int(credits_lookup.get(cid, 3)) for cid in course_ids)
    if total_ch > max_credits:
        return (
            False,
            total_ch,
            f"Credit hour limit exceeded: selected courses total {total_ch} CH (max allowed: {max_credits} CH).",
        )
    return True, total_ch, ""


def _has_any_admin(database: RegistrationDB) -> bool:
    with database._lock:
        row = database.conn.execute("SELECT COUNT(*) FROM admin_users").fetchone()
    return bool(row and int(row[0]) > 0)


def _verify_admin_login(
    database: RegistrationDB, username: str, password: str
) -> tuple[bool, dict | None, str]:
    clean_user = (username or "").strip().lower()
    if not clean_user or not password:
        return False, None, "Username and password are required."

    with database._lock:
        row = database.conn.execute(
            "SELECT username, admin_name, password_hash FROM admin_users WHERE LOWER(TRIM(username)) = ?",
            (clean_user,),
        ).fetchone()

    if not row:
        return False, None, "Invalid username or password."

    stored = row[2]
    is_valid = hmac.compare_digest(stored, _hash_pw(password)) or hmac.compare_digest(
        stored, password
    )
    if not is_valid:
        return False, None, "Invalid username or password."

    return True, {"username": row[0], "admin_name": row[1]}, "Admin login successful."


def _save_admin_credentials(
    database: RegistrationDB,
    username: str,
    admin_name: str,
    password: str,
    current_username: str = "",
    current_password: str = "",
) -> tuple[bool, str]:
    clean_user = (username or "").strip().lower()
    clean_name = (admin_name or "").strip() or "University Registrar Admin"
    if not clean_user or not password:
        return False, "Username and password are required."
    if len(password) < 4:
        return False, "Password must be at least 4 characters long."

    with database._lock:
        count_row = database.conn.execute("SELECT COUNT(*) FROM admin_users").fetchone()
        admin_count = int(count_row[0]) if count_row else 0

    if admin_count > 0:
        ok, _, msg = _verify_admin_login(database, current_username, current_password)
        if not ok:
            return False, f"Existing admin verification failed: {msg}"

    with database._lock:
        try:
            database.conn.execute("BEGIN IMMEDIATE")
            if current_username and current_username.strip().lower() != clean_user:
                database.conn.execute(
                    "DELETE FROM admin_users WHERE LOWER(TRIM(username)) = ?",
                    (current_username.strip().lower(),),
                )
            database.conn.execute(
                """
                INSERT INTO admin_users (username, admin_name, password_hash, created_at)
                VALUES (?, ?, ?, datetime('now'))
                ON CONFLICT(username) DO UPDATE SET
                    admin_name = excluded.admin_name,
                    password_hash = excluded.password_hash
                """,
                (clean_user, clean_name, _hash_pw(password)),
            )
            database.conn.commit()
            return True, f"Admin credentials saved ('{clean_user}'). Please sign in from the Login tab."
        except Exception as exc:
            database.conn.rollback()
            return False, f"Could not save credentials: {exc}"


def _list_catalog_rows(database: RegistrationDB, degree: str, semester: str) -> list[dict]:
    sig = inspect.signature(database.list_courses)
    if "semester" in sig.parameters:
        try:
            return database.list_courses(degree=degree, semester=semester)
        except TypeError:
            pass
    rows = database.list_courses(degree=degree)
    if semester and semester not in {"Select Semester", "All Semesters"}:
        sem_rows = [r for r in rows if r.get("semester") in (semester, "All Semesters", None)]
        if sem_rows:
            return sem_rows
    return rows


db = load_db(str(DB_PATH), catalog_sig, df)
_ensure_admin_table(db)
_ensure_audit_table(db)
recommender = load_engine(catalog_sig, df)

if "auth_admin" not in st.session_state:
    st.session_state.auth_admin = None


def logout_admin() -> None:
    current_admin = st.session_state.get("auth_admin") or {}
    if current_admin.get("username"):
        _log_audit(
            db,
            current_admin["username"],
            "ADMIN_LOGOUT",
            current_admin["username"],
            "Admin logged out",
        )
    st.session_state.auth_admin = None
    for key in [
        k for k in st.session_state.keys() if k.startswith("recs_") or k.startswith("confirm_del_")
    ]:
        st.session_state.pop(key, None)
    st.rerun()


if st.session_state.auth_admin is None:
    _, center_col, _ = st.columns([1, 1.5, 1])
    with center_col:
        with st.container(border=True):
            st.subheader("🏛️ University Admin Portal — Login")
            has_admin = _has_any_admin(db)
            login_tab, setup_tab = st.tabs(
                [
                    "Login",
                    "First-Time Admin Setup" if not has_admin else "Change Admin Username / Password",
                ]
            )

            with login_tab:
                if not has_admin:
                    st.info(
                        "No admin account is configured yet. Please create your username and password in the "
                        "**First-Time Admin Setup** tab."
                    )
                with st.form("admin_login_form"):
                    username_input = st.text_input(
                        "Username", value="", placeholder="Enter admin username"
                    )
                    password_input = st.text_input(
                        "Password", type="password", placeholder="Enter password"
                    )
                    if st.form_submit_button("Login", type="primary", use_container_width=True):
                        ok, admin_data, msg = _verify_admin_login(
                            db, username_input, password_input
                        )
                        if ok and admin_data:
                            st.session_state.auth_admin = admin_data
                            _log_audit(
                                db,
                                admin_data["username"],
                                "ADMIN_LOGIN",
                                admin_data["username"],
                                "Admin signed in",
                            )
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

            with setup_tab:
                with st.form("admin_setup_form"):
                    cur_user = ""
                    cur_pass = ""
                    if has_admin:
                        st.caption(
                            "Verify current admin credentials, then save a new username and password."
                        )
                        cur_user = st.text_input(
                            "Current Username", placeholder="Existing admin username"
                        )
                        cur_pass = st.text_input(
                            "Current Password",
                            type="password",
                            placeholder="Existing password",
                        )

                    new_name = st.text_input(
                        "Admin Display Name",
                        value=ENV_ADMIN_NAME,
                        placeholder="University Registrar Admin",
                    )
                    new_user = st.text_input("New Username", placeholder="Choose an admin username")
                    new_pass = st.text_input(
                        "New Password",
                        type="password",
                        placeholder="Choose a password (min 4 chars)",
                    )
                    new_pass2 = st.text_input(
                        "Confirm New Password", type="password", placeholder="Re-enter password"
                    )

                    if st.form_submit_button(
                        "Save Admin Credentials", type="primary", use_container_width=True
                    ):
                        if new_pass != new_pass2:
                            st.error("New password and confirmation password do not match.")
                        else:
                            ok, msg = _save_admin_credentials(
                                db,
                                username=new_user,
                                admin_name=new_name,
                                password=new_pass,
                                current_username=cur_user,
                                current_password=cur_pass,
                            )
                            if ok:
                                _log_audit(
                                    db,
                                    new_user.strip().lower(),
                                    "ADMIN_SETUP_SAVED",
                                    new_user.strip().lower(),
                                    f"Previous={cur_user.strip().lower() or 'NONE'}",
                                )
                                st.success(msg)
                            else:
                                st.error(msg)
    st.stop()

auth_admin = st.session_state.auth_admin

with st.sidebar:
    st.header("University Admin")
    st.success(f"Logged in: **{auth_admin['admin_name']}** (`{auth_admin['username']}`)")
    if st.button("🚪 Logout", use_container_width=True):
        logout_admin()

    with st.expander("Update Admin Username / Password"):
        with st.form("sidebar_admin_update"):
            upd_cur_pass = st.text_input("Current Password", type="password", key="upd_cur_pass")
            upd_name = st.text_input("Admin Name", value=auth_admin["admin_name"], key="upd_name")
            upd_user = st.text_input("New Username", value=auth_admin["username"], key="upd_user")
            upd_pass = st.text_input("New Password", type="password", key="upd_pass")
            upd_pass2 = st.text_input("Confirm Password", type="password", key="upd_pass2")
            if st.form_submit_button("Update Credentials", use_container_width=True):
                if upd_pass != upd_pass2:
                    st.error("Passwords do not match.")
                else:
                    ok, msg = _save_admin_credentials(
                        db,
                        username=upd_user,
                        admin_name=upd_name,
                        password=upd_pass,
                        current_username=auth_admin["username"],
                        current_password=upd_cur_pass,
                    )
                    if ok:
                        new_u = upd_user.strip().lower()
                        _log_audit(
                            db,
                            new_u,
                            "ADMIN_CREDENTIALS_UPDATED",
                            new_u,
                            f"Updated from {auth_admin['username']}",
                        )
                        st.session_state.auth_admin = {
                            "username": new_u,
                            "admin_name": upd_name.strip() or "University Registrar Admin",
                        }
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    st.divider()
    st.header("Student Profile")
    student_name = st.text_input(
        "Student Name", value="", placeholder="Enter student full name"
    ).strip()
    student_id = st.text_input(
        "Roll / Student ID", value="", placeholder="Enter roll number"
    ).strip()

    degrees = ["Select Degree", "All Degrees"] + sorted(df["degree"].unique().tolist())
    degree_choice = st.selectbox("Degree / Program", degrees, index=0)

    semester_options = [
        "Select Semester",
        "1st Semester",
        "2nd Semester",
        "3rd Semester",
        "4th Semester",
        "5th Semester",
        "6th Semester",
        "7th Semester",
        "8th Semester",
    ]
    semester = st.selectbox("Semester", semester_options, index=0)
    max_courses = st.slider("Max Active Courses", min_value=1, max_value=12, value=8)
    st.caption(f"Credit Hour Cap: **{MAX_CREDIT_HOURS} CH** (fixed)")
    allow_prereq_override = st.checkbox(
        "Allow registration despite missing prerequisites",
        value=True,
    )
    target_level = st.selectbox(
        "Target Level", ["All", "Beginner", "Intermediate", "Advanced"], index=0
    )
    run_btn = st.button("Recommend Courses", use_container_width=True, type="primary")

current_skills = ""
completed_courses = ""
query = ""

effective_degree = "All Degrees" if degree_choice == "Select Degree" else degree_choice
effective_semester = "" if semester == "Select Semester" else semester
display_name = student_name or "Not Entered"
display_roll = student_id or "Not Entered"
display_semester = effective_semester or "Not Selected"

filtered_df = df if effective_degree == "All Degrees" else df[df["degree"] == effective_degree]
if effective_semester and (filtered_df["semester"] == effective_semester).any():
    filtered_df = filtered_df[filtered_df["semester"] == effective_semester]

done_set: set[str] = set()
my_regs = db.get_registrations(student_id) if student_id else []
registered_ids = {str(item["course_id"]).strip().upper() for item in my_regs}
active_credits = sum(
    int(item.get("credit_hours", 3))
    for item in my_regs
    if item.get("status") in ("ENROLLED", "WAITLISTED")
)
all_forms = db.list_forms()

credit_map = dict(zip(df["course_id"], df["credit_hours"].astype(int)))
course_title_map = dict(zip(df["course_id"], df["title"]))
course_degree_map = dict(zip(df["course_id"], df["degree"]))

st.markdown(
    f"""
    <div class="session-strip">
        <span class="session-chip"><strong>Student:</strong> {display_name}</span>
        <span class="session-chip"><strong>Roll No:</strong> {display_roll}</span>
        <span class="session-chip"><strong>Degree:</strong> {degree_choice}</span>
        <span class="session-chip"><strong>Semester:</strong> {display_semester}</span>
        <span class="session-chip"><strong>Credits:</strong> {active_credits}/{MAX_CREDIT_HOURS} CH</span>
    </div>
    """,
    unsafe_allow_html=True,
)

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Catalog Courses", len(filtered_df))
m2.metric(
    "Total Credits (Catalog)",
    int(filtered_df["credit_hours"].sum()) if not filtered_df.empty else 0,
)
m3.metric(
    "Open Seats",
    int((filtered_df["seats_total"] - filtered_df["seats_taken"]).sum())
    if not filtered_df.empty
    else 0,
)
m4.metric("My Credits", f"{active_credits}/{MAX_CREDIT_HOURS}")
m5.metric("Submitted Forms", len(all_forms))

if filtered_df.empty:
    st.info("No courses are available in the catalog for this degree/semester.")
    st.stop()

tab_rec, tab_direct, tab_mine, tab_forms = st.tabs(
    [
        "🤖 AI Recommendations & Register",
        "⚡ Direct Course Registration",
        "📋 My Registrations (Create Form)",
        "🗂️ Submitted Forms List",
    ]
)

norm_student_key = student_id.upper() or "EMPTY"


def _profile_ready() -> bool:
    if not student_name or not student_id or not effective_semester:
        st.warning("Please enter Student Name, Roll / Student ID, and select a Semester first.")
        return False
    return True


with tab_rec:
    sem_key = effective_semester or "ALL_SEM"
    effective_limit = min(max(int(max_courses), DISPLAY_LIMIT), len(filtered_df))
    state_key = f"recs_{effective_degree}_{sem_key}_{target_level}_{effective_limit}_{norm_student_key}"
    if run_btn or state_key not in st.session_state:
        profile = {
            "current_skills": current_skills,
            "completed_courses": completed_courses,
            "target_level": "" if target_level == "All" else target_level,
        }
        allowed_ids = set(filtered_df["course_id"].tolist())
        raw_recs = recommender.recommend(
            student_id or "GUEST", profile, query, top_n=max(len(df), 1)
        )
        matched = [
            r for r in raw_recs if str(r["course_id"]).strip().upper() in allowed_ids
        ]

        if target_level != "All":
            level_matched = [
                r
                for r in matched
                if str(r.get("level", "")).strip().lower() == target_level.lower()
            ]
            if level_matched:
                matched = level_matched

        if not matched:
            source_df = filtered_df
            if target_level != "All":
                lv_df = filtered_df[
                    filtered_df["level"].astype(str).str.lower() == target_level.lower()
                ]
                if not lv_df.empty:
                    source_df = lv_df
            matched = [
                {
                    "course_id": row["course_id"],
                    "title": row["title"],
                    "level": row.get("level", ""),
                    "final_score": 0.0,
                    "readiness_score": 0.0,
                    "missing_prereqs": [],
                    "missing_skills": [],
                }
                for _, row in source_df.iterrows()
            ]

        target_show_count = min(DISPLAY_LIMIT, len(matched))
        st.session_state[state_key] = matched[:target_show_count]

    shown_recs = st.session_state[state_key]
    rec_ids = [str(r["course_id"]).strip().upper() for r in shown_recs]
    effective_max_courses = max(int(max_courses), len(rec_ids), DISPLAY_LIMIT)

    col_bulk_1, col_bulk_2 = st.columns([1.6, 2.4])
    with col_bulk_1:
        bulk_ignore_prereqs = st.checkbox(
            "Bypass prerequisites for bulk register",
            value=allow_prereq_override,
            key="bulk_bypass_prereqs",
        )
    with col_bulk_2:
        if st.button(
            f"Register All Shown Courses ({len(rec_ids)})",
            type="secondary",
            use_container_width=True,
            key=f"reg_all_{effective_degree}_{sem_key}_{norm_student_key}",
        ):
            if _profile_ready():
                count, logs = db.register_all_courses(
                    student_id=student_id,
                    course_ids=rec_ids,
                    completed_courses=done_set,
                    selected_degree=effective_degree,
                    max_courses=effective_max_courses,
                    ignore_prereqs=bulk_ignore_prereqs,
                    max_credits=MAX_CREDIT_HOURS,
                )
                db.upsert_student(
                    student_id, student_name, degree_choice, effective_semester
                )
                has_limit_msg = any(
                    "credit hour limit" in line.lower() or "limit" in line.lower()
                    for line in logs
                )
                if count > 0:
                    st.success(
                        f"Bulk registration completed: {count} new course(s) registered."
                    )
                if has_limit_msg:
                    st.error(
                        f"Credit hour limit reached: cannot register more than {MAX_CREDIT_HOURS} credit hours."
                    )
                with st.expander("Registration Details"):
                    for line in logs:
                        st.write(f"- {line}")
                st.rerun()

    for r in shown_recs:
        cid = str(r["course_id"]).strip().upper()
        row_match = df[df["course_id"] == cid]
        deg_label = row_match["degree"].iloc[0] if not row_match.empty else effective_degree
        sem_label = (
            row_match["semester"].iloc[0] if not row_match.empty else display_semester
        )
        ch_val = int(row_match["credit_hours"].iloc[0]) if not row_match.empty else 3
        seats_left = (
            int(row_match["seats_total"].iloc[0] - row_match["seats_taken"].iloc[0])
            if not row_match.empty
            else 0
        )
        already_registered = cid in registered_ids
        would_exceed_credits = (not already_registered) and (
            active_credits + ch_val > MAX_CREDIT_HOURS
        )

        with st.container(border=True):
            c1, c2 = st.columns([4, 1.35])
            with c1:
                st.subheader(f"{cid} — {r['title']} ({ch_val} CH)")
                st.markdown(
                    f"""
                    <div class="course-pills">
                        <span class="pill">{deg_label}</span>
                        <span class="pill pill-muted">{sem_label}</span>
                        <span class="pill pill-muted">{ch_val} CH</span>
                        <span class="pill pill-muted">{r['level']}</span>
                        <span class="pill pill-ok">{seats_left} Open Seats</span>
                        <span class="pill pill-muted">Match {r['final_score']} • Readiness {r['readiness_score']}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.progress(min(max(float(r["final_score"]), 0.0), 1.0))
                st.write(
                    f"Missing Prereqs: `{', '.join(r['missing_prereqs']) or 'None'}`  •  "
                    f"Missing Skills: `{', '.join(r['missing_skills']) or 'None'}`"
                )
            with c2:
                st.write("")
                if already_registered:
                    label = f"Already Registered ({cid})"
                elif would_exceed_credits:
                    label = f"Limit {MAX_CREDIT_HOURS} CH Reached"
                else:
                    label = f"Register {cid} ({ch_val} CH)"

                if st.button(
                    label,
                    key=f"reg_{effective_degree}_{sem_key}_{norm_student_key}_{cid}",
                    disabled=already_registered,
                    use_container_width=True,
                ):
                    if _profile_ready():
                        if would_exceed_credits:
                            st.error(
                                f"Credit hour limit reached: cannot register more than {MAX_CREDIT_HOURS} credit hours."
                            )
                        else:
                            ok, msg = db.register_course(
                                student_id=student_id,
                                course_id=cid,
                                completed_courses=done_set,
                                selected_degree=effective_degree,
                                max_courses=effective_max_courses,
                                ignore_prereqs=allow_prereq_override,
                                max_credits=MAX_CREDIT_HOURS,
                            )
                            (st.success if ok else st.error)(msg)
                            if ok:
                                db.upsert_student(
                                    student_id, student_name, degree_choice, effective_semester
                                )
                                st.rerun()

with tab_direct:
    st.subheader("Register Directly by Course Code")
    catalog_rows = _list_catalog_rows(
        db, degree=effective_degree, semester=effective_semester
    )
    if not catalog_rows:
        st.info("No courses found for this degree/semester.")
    else:
        options = [
            f"{c['course_id']} — {c['title']} ({c['credit_hours']} CH, {c['degree']}, open: {max(int(c.get('seats_total', 0)) - int(c.get('seats_taken', 0)), 0)})"
            for c in catalog_rows
        ]
        chosen = st.selectbox("Select Course", options)
        chosen_id = chosen.split(" — ")[0].strip()
        manual_id = st.text_input("Or Type Course ID Manually", value=chosen_id)
        if st.button("Submit Direct Registration", type="primary"):
            if _profile_ready():
                ok, msg = db.register_course(
                    student_id=student_id,
                    course_id=manual_id,
                    completed_courses=done_set,
                    selected_degree=effective_degree,
                    max_courses=max(int(max_courses), DISPLAY_LIMIT),
                    ignore_prereqs=allow_prereq_override,
                    max_credits=MAX_CREDIT_HOURS,
                )
                (st.success if ok else st.error)(msg)
                if ok:
                    db.upsert_student(
                        student_id, student_name, degree_choice, effective_semester
                    )
                    st.rerun()

with tab_mine:
    st.subheader(f"Registered Courses — {display_name} ({display_roll})")
    st.caption(
        f"Degree: {degree_choice} | Semester: {display_semester} | Active Credits: {active_credits}/{MAX_CREDIT_HOURS} CH"
    )

    if not student_id:
        st.info("Enter a Roll / Student ID in the sidebar to view registrations.")
    elif not my_regs:
        st.info("No registration records found yet.")
    else:
        st.dataframe(pd.DataFrame(my_regs), use_container_width=True, hide_index=True)
        for item in my_regs:
            ch_item = int(item.get("credit_hours", 3))
            col_a, col_b = st.columns([4, 1])
            col_a.write(
                f"**{item['course_id']}** — {item['title']} (`{ch_item} CH`, `{item['status']}`)"
            )
            if col_b.button(
                "Drop", key=f"drop_{norm_student_key}_{item['course_id']}", use_container_width=True
            ):
                ok, msg = db.drop_course(student_id, item["course_id"])
                (st.success if ok else st.warning)(msg)
                if ok:
                    _log_audit(
                        db,
                        auth_admin["username"],
                        "COURSE_DROPPED",
                        student_id,
                        f"Course={item['course_id']}",
                    )
                    st.rerun()

        st.divider()
        if st.button(
            "📄 Generate & Submit Registration Form",
            type="primary",
            use_container_width=True,
        ):
            if _profile_ready():
                ok, msg = db.create_registration_form(
                    student_id=student_id,
                    student_name=student_name,
                    degree=degree_choice,
                    semester=effective_semester,
                )
                (st.success if ok else st.error)(msg)
                if ok:
                    _log_audit(
                        db,
                        auth_admin["username"],
                        "FORM_SUBMITTED",
                        student_id,
                        f"Degree={degree_choice}, Semester={effective_semester}",
                    )
                    st.rerun()

with tab_forms:
    st.subheader("All Submitted Registration Forms")
    if not all_forms:
        st.info("No registration forms have been submitted yet.")
    else:
        summary_rows = [
            {
                "Form ID": f"#{f['form_id']}",
                "Student Name": f["student_name"],
                "Roll Number": f["student_id"],
                "Degree": f["degree"],
                "Semester": f["semester"],
                "Courses Count": f.get("total_courses", len(f.get("courses") or [])),
                "Credit Hours": f.get("total_credits", 0),
                "Submitted At": f.get("submitted_at", ""),
            }
            for f in all_forms
        ]
        st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)
        st.download_button(
            label="📥 Export All Forms to CSV",
            data=_build_forms_csv(all_forms),
            file_name="submitted_registration_forms.csv",
            mime="text/csv",
            key="dl_all_forms_csv",
        )

        form_semester_options = [
            "1st Semester",
            "2nd Semester",
            "3rd Semester",
            "4th Semester",
            "5th Semester",
            "6th Semester",
            "7th Semester",
            "8th Semester",
        ]
        degree_edit_options = ["All Degrees"] + sorted(df["degree"].unique().tolist())
        all_course_ids = df["course_id"].tolist()

        st.divider()
        st.markdown("### Quick Edit / Delete Form")
        form_map = {f["form_id"]: f for f in all_forms}
        selected_fid = st.selectbox(
            "Select Form to Edit or Delete",
            options=list(form_map.keys()),
            format_func=lambda fid: f"Form #{fid} — {form_map[fid]['student_name']} ({form_map[fid]['student_id']})",
            key="quick_select_form_id",
        )
        sel_form = form_map[selected_fid]

        with st.form(key=f"quick_edit_form_{selected_fid}"):
            qc1, qc2 = st.columns(2)
            q_name = qc1.text_input(
                "Student Name", value=sel_form["student_name"], key=f"qname_{selected_fid}"
            )
            q_roll = qc2.text_input(
                "Roll Number", value=sel_form["student_id"], key=f"qroll_{selected_fid}"
            )

            qc3, qc4 = st.columns(2)
            q_deg_choices = (
                degree_edit_options
                if sel_form["degree"] in degree_edit_options
                else [sel_form["degree"]] + degree_edit_options
            )
            q_deg_idx = (
                q_deg_choices.index(sel_form["degree"])
                if sel_form["degree"] in q_deg_choices
                else 0
            )
            q_degree = qc3.selectbox(
                "Degree / Program", q_deg_choices, index=q_deg_idx, key=f"qdeg_{selected_fid}"
            )

            q_sem_idx = (
                form_semester_options.index(sel_form["semester"])
                if sel_form["semester"] in form_semester_options
                else 0
            )
            q_semester = qc4.selectbox(
                "Semester",
                form_semester_options,
                index=q_sem_idx,
                key=f"qsem_{selected_fid}",
            )

            q_current_cids = [
                c["course_id"]
                for c in (sel_form.get("courses") or [])
                if c.get("course_id") in all_course_ids
            ]
            q_courses = st.multiselect(
                f"Courses in Form (Max {MAX_CREDIT_HOURS} CH)",
                options=all_course_ids,
                default=q_current_cids,
                format_func=lambda cid: f"{cid} ({credit_map.get(cid, 3)} CH)",
                key=f"qcourses_{selected_fid}",
            )

            qb1, qb2 = st.columns(2)
            q_save = qb1.form_submit_button(
                "Save Changes", type="primary", use_container_width=True
            )
            q_delete = qb2.form_submit_button(
                "Delete Selected Form", use_container_width=True
            )

            if q_save:
                credits_ok, total_ch, credit_err = _validate_form_credits(
                    q_courses, credit_map, MAX_CREDIT_HOURS
                )
                if not credits_ok:
                    st.error(credit_err)
                else:
                    existing_status = {
                        c["course_id"]: c.get("status", "ENROLLED")
                        for c in (sel_form.get("courses") or [])
                    }
                    updated_courses = [
                        {
                            "course_id": cid,
                            "title": course_title_map.get(cid, cid),
                            "degree": course_degree_map.get(cid, q_degree),
                            "credit_hours": credit_map.get(cid, 3),
                            "status": existing_status.get(cid, "ENROLLED"),
                        }
                        for cid in q_courses
                    ]
                    ok, msg = db.update_form(
                        form_id=selected_fid,
                        student_name=q_name,
                        student_id=q_roll,
                        degree=q_degree,
                        semester=q_semester,
                        courses_list=updated_courses,
                    )
                    (st.success if ok else st.error)(msg)
                    if ok:
                        _log_audit(
                            db,
                            auth_admin["username"],
                            "FORM_UPDATED",
                            f"#{selected_fid}",
                            f"Roll={q_roll}, Semester={q_semester}, Credits={total_ch}/{MAX_CREDIT_HOURS} CH",
                        )
                        st.rerun()

            if q_delete:
                ok, msg = db.delete_form(selected_fid)
                (st.success if ok else st.warning)(msg)
                if ok:
                    _log_audit(
                        db,
                        auth_admin["username"],
                        "FORM_DELETED",
                        f"#{selected_fid}",
                        f"Roll={sel_form.get('student_id', '')}",
                    )
                    st.rerun()

        st.markdown("### Individual Form Details (Edit / Delete / Download)")
        for f in all_forms:
            fid = f["form_id"]
            courses_list = f.get("courses") or []
            total_credits = f.get("total_credits", 0)
            with st.expander(
                f"Form #{fid} — {f['student_name']} ({f['student_id']}) | {f['semester']} | {total_credits} CH",
                expanded=False,
            ):
                st.write(f"**Student Name:** {f['student_name']}")
                st.write(f"**Roll Number:** {f['student_id']}")
                st.write(f"**Degree / Program:** {f['degree']}")
                st.write(f"**Semester:** {f['semester']}")
                st.write(
                    f"**Total Credit Hours:** {total_credits} / {MAX_CREDIT_HOURS} CH"
                )
                st.write(f"**Submitted At:** {f.get('submitted_at', '')}")
                if courses_list:
                    st.table(pd.DataFrame(courses_list))

                with st.form(key=f"edit_form_{fid}"):
                    st.markdown("**Edit Form**")
                    ec1, ec2 = st.columns(2)
                    edit_name = ec1.text_input(
                        "Student Name", value=f["student_name"], key=f"ename_{fid}"
                    )
                    edit_roll = ec2.text_input(
                        "Roll Number", value=f["student_id"], key=f"eroll_{fid}"
                    )

                    ec3, ec4 = st.columns(2)
                    deg_choices = (
                        degree_edit_options
                        if f["degree"] in degree_edit_options
                        else [f["degree"]] + degree_edit_options
                    )
                    deg_idx = (
                        deg_choices.index(f["degree"])
                        if f["degree"] in deg_choices
                        else 0
                    )
                    edit_degree = ec3.selectbox(
                        "Degree / Program", deg_choices, index=deg_idx, key=f"edeg_{fid}"
                    )
                    sem_idx = (
                        form_semester_options.index(f["semester"])
                        if f["semester"] in form_semester_options
                        else 0
                    )
                    edit_semester = ec4.selectbox(
                        "Semester",
                        form_semester_options,
                        index=sem_idx,
                        key=f"esem_{fid}",
                    )

                    current_cids = [
                        c["course_id"]
                        for c in courses_list
                        if c.get("course_id") in all_course_ids
                    ]
                    edit_courses = st.multiselect(
                        f"Courses in Form (Max {MAX_CREDIT_HOURS} CH)",
                        options=all_course_ids,
                        default=current_cids,
                        format_func=lambda cid: f"{cid} ({credit_map.get(cid, 3)} CH)",
                        key=f"ecourses_{fid}",
                    )
                    if st.form_submit_button("Save Changes", type="primary"):
                        credits_ok, total_ch, credit_err = _validate_form_credits(
                            edit_courses, credit_map, MAX_CREDIT_HOURS
                        )
                        if not credits_ok:
                            st.error(credit_err)
                        else:
                            existing_status = {
                                c["course_id"]: c.get("status", "ENROLLED")
                                for c in courses_list
                            }
                            updated_courses = [
                                {
                                    "course_id": cid,
                                    "title": course_title_map.get(cid, cid),
                                    "degree": course_degree_map.get(cid, edit_degree),
                                    "credit_hours": credit_map.get(cid, 3),
                                    "status": existing_status.get(cid, "ENROLLED"),
                                }
                                for cid in edit_courses
                            ]
                            ok, msg = db.update_form(
                                form_id=fid,
                                student_name=edit_name,
                                student_id=edit_roll,
                                degree=edit_degree,
                                semester=edit_semester,
                                courses_list=updated_courses,
                            )
                            (st.success if ok else st.error)(msg)
                            if ok:
                                _log_audit(
                                    db,
                                    auth_admin["username"],
                                    "FORM_UPDATED",
                                    f"#{fid}",
                                    f"Roll={edit_roll}, Semester={edit_semester}, Credits={total_ch}/{MAX_CREDIT_HOURS} CH",
                                )
                                st.rerun()

                receipt_lines = [
                    f"COURSE REGISTRATION FORM #{fid}",
                    "=" * 40,
                    f"Student Name : {f['student_name']}",
                    f"Roll Number  : {f['student_id']}",
                    f"Degree       : {f['degree']}",
                    f"Semester     : {f['semester']}",
                    f"Total Credits: {total_credits} / {MAX_CREDIT_HOURS} CH",
                    f"Submitted At : {f.get('submitted_at', '')}",
                    "-" * 40,
                    "REGISTERED COURSES:",
                ]
                for c in courses_list:
                    ch_c = int(
                        c.get("credit_hours", credit_map.get(c["course_id"], 3))
                    )
                    receipt_lines.append(
                        f"- {c['course_id']} | {c['title']} ({ch_c} CH, {c.get('status', 'ENROLLED')})"
                    )
                receipt_text = "\n".join(receipt_lines)
                pdf_bytes = _build_form_pdf(f, MAX_CREDIT_HOURS, auth_admin["username"])

                act1, act2, act3 = st.columns([1.6, 1.6, 1.2])
                with act1:
                    st.download_button(
                        label=f"Download Form #{fid} (.txt)",
                        data=receipt_text,
                        file_name=f"form_{fid}_{f['student_id']}.txt",
                        mime="text/plain",
                        key=f"dl_form_{fid}",
                        use_container_width=True,
                    )
                with act2:
                    st.download_button(
                        label=f"Download Form #{fid} (.pdf)",
                        data=pdf_bytes,
                        file_name=f"form_{fid}_{f['student_id']}.pdf",
                        mime="application/pdf",
                        key=f"dl_form_pdf_{fid}",
                        use_container_width=True,
                    )
                with act3:
                    confirm_key = f"confirm_del_{fid}"
                    if st.button(
                        f"Delete Form #{fid}",
                        key=f"del_form_{fid}",
                        use_container_width=True,
                    ):
                        st.session_state[confirm_key] = True

                if st.session_state.get(f"confirm_del_{fid}", False):
                    st.warning(
                        f"Confirm deleting Form #{fid} for {f['student_name']}?"
                    )
                    c_yes, c_no = st.columns(2)
                    if c_yes.button(
                        "Yes, Delete",
                        key=f"yes_del_{fid}",
                        type="primary",
                        use_container_width=True,
                    ):
                        ok, msg = db.delete_form(fid)
                        st.session_state.pop(f"confirm_del_{fid}", None)
                        (st.success if ok else st.warning)(msg)
                        if ok:
                            _log_audit(
                                db,
                                auth_admin["username"],
                                "FORM_DELETED",
                                f"#{fid}",
                                f"Roll={f.get('student_id', '')}",
                            )
                            st.rerun()
                    if c_no.button(
                        "Cancel", key=f"no_del_{fid}", use_container_width=True
                    ):
                        st.session_state.pop(f"confirm_del_{fid}", None)
                        st.rerun()

        st.divider()
        st.markdown("### Admin Audit Logs")
        audit_rows = _list_audit_logs(db, limit=100)
        if not audit_rows:
            st.info("No audit log entries recorded yet.")
        else:
            audit_df = pd.DataFrame(audit_rows)
            st.dataframe(audit_df, use_container_width=True, hide_index=True)
            st.download_button(
                label="📥 Export Audit Logs to CSV",
                data=audit_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="admin_audit_logs.csv",
                mime="text/csv",
                key="dl_audit_logs_csv",
            )