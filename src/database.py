from pathlib import Path
import sqlite3
import threading
from datetime import datetime
import json
import pandas as pd

MAX_CREDIT_HOURS = 22
CREDIT_LIMIT_MSG = "Credit hour limit reached: 22 se zyada credit hour se course register nahi ho skte."


class RegistrationDB:
    def __init__(self, db_path: str = "./data/registration.db"):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.db_path = str(db_path)
        self._lock = threading.RLock()
        self.conn = sqlite3.connect(self.db_path, timeout=30.0, check_same_thread=False)
        self.conn.execute("PRAGMA busy_timeout = 30000;")
        self.conn.execute("PRAGMA journal_mode = WAL;")
        self.conn.execute("PRAGMA synchronous = NORMAL;")
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            cur = self.conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS courses (
                    course_id TEXT PRIMARY KEY,
                    code TEXT,
                    title TEXT,
                    degree TEXT,
                    semester TEXT DEFAULT 'All Semesters',
                    level TEXT,
                    skills_required TEXT,
                    prereq_codes TEXT,
                    seats_total INTEGER,
                    seats_taken INTEGER,
                    credit_hours INTEGER DEFAULT 3
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS registrations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT,
                    course_id TEXT,
                    status TEXT,
                    UNIQUE(student_id, course_id)
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    student_id TEXT PRIMARY KEY,
                    student_name TEXT,
                    degree TEXT,
                    semester TEXT,
                    updated_at TEXT
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS registration_forms (
                    form_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT,
                    student_name TEXT,
                    degree TEXT,
                    semester TEXT,
                    courses_json TEXT,
                    total_courses INTEGER,
                    total_credits INTEGER DEFAULT 0,
                    submitted_at TEXT
                )
            """)
            self._ensure_columns()
            cur.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_reg_student_course_norm
                ON registrations (LOWER(TRIM(student_id)), UPPER(TRIM(course_id)))
            """)
            self.conn.commit()

    def _ensure_columns(self) -> None:
        course_cols = {row[1] for row in self.conn.execute("PRAGMA table_info(courses)").fetchall()}
        if "degree" not in course_cols:
            self.conn.execute("ALTER TABLE courses ADD COLUMN degree TEXT DEFAULT 'General'")
        if "semester" not in course_cols:
            self.conn.execute("ALTER TABLE courses ADD COLUMN semester TEXT DEFAULT 'All Semesters'")
        if "credit_hours" not in course_cols:
            self.conn.execute("ALTER TABLE courses ADD COLUMN credit_hours INTEGER DEFAULT 3")

        form_cols = {row[1] for row in self.conn.execute("PRAGMA table_info(registration_forms)").fetchall()}
        if "total_credits" not in form_cols:
            self.conn.execute("ALTER TABLE registration_forms ADD COLUMN total_credits INTEGER DEFAULT 0")

    @staticmethod
    def _pick_col(df: pd.DataFrame, candidates: list[str], default: str = "") -> pd.Series:
        for col in candidates:
            if col in df.columns:
                return df[col]
        return pd.Series([default] * len(df), index=df.index)

    @staticmethod
    def _is_all_degrees(degree: str | None) -> bool:
        if not degree:
            return True
        return degree.strip() in {"All Degrees", "Select Degree"}

    @staticmethod
    def assign_degree_credits(df: pd.DataFrame) -> pd.DataFrame:
        work = df.copy()
        work["degree"] = work["degree"].fillna("General").astype(str).str.strip()
        work["course_id"] = work["course_id"].astype(str).str.strip().str.upper()

        has_credits = "credit_hours" in work.columns
        credits = (
            pd.to_numeric(work["credit_hours"], errors="coerce")
            if has_credits
            else pd.Series([None] * len(work), index=work.index)
        )

        group_cols = ["degree", "semester"] if "semester" in work.columns else ["degree"]
        for _, idxs in work.groupby(group_cols).groups.items():
            idx_list = list(idxs)
            four_idx = idx_list[-1]
            for i in idx_list:
                val = credits.loc[i]
                if pd.isna(val) or int(val) not in (3, 4):
                    credits.loc[i] = 4 if i == four_idx else 3
                else:
                    credits.loc[i] = int(val)

            grp_credits = credits.loc[idx_list]
            if (grp_credits == 4).sum() == 0:
                credits.loc[four_idx] = 4
            elif (grp_credits == 4).sum() > 1:
                first_four = grp_credits[grp_credits == 4].index[0]
                for i in idx_list:
                    if i != first_four:
                        credits.loc[i] = 3

        work["credit_hours"] = credits.astype(int)
        return work

    def sync_courses(self, df: pd.DataFrame) -> None:
        if df.empty:
            return

        work = df.copy()
        work["course_id"] = self._pick_col(work, ["course_id", "code"], "").fillna("").astype(str).str.strip().str.upper()
        work["code"] = self._pick_col(work, ["code", "course_id"], "").fillna("").astype(str).str.strip().str.upper()
        work["title"] = self._pick_col(work, ["title"], "").fillna("").astype(str).str.strip()
        work["degree"] = self._pick_col(work, ["degree"], "General").fillna("General").astype(str).str.strip()
        work["semester"] = self._pick_col(work, ["semester"], "All Semesters").fillna("All Semesters").astype(str).str.strip()
        work["level"] = self._pick_col(work, ["level"], "Beginner").fillna("Beginner").astype(str).str.strip()
        work["skills_required"] = self._pick_col(work, ["skills_required", "skills"], "").fillna("").astype(str).str.strip()
        work["prereq_codes"] = self._pick_col(work, ["prereq_codes", "prereqs"], "").fillna("").astype(str).str.strip()
        work["credit_hours"] = self._pick_col(work, ["credit_hours", "credits"], 3)
        work = self.assign_degree_credits(work)

        seats_total = pd.to_numeric(self._pick_col(work, ["seats_total"], 0), errors="coerce").fillna(0).astype(int)
        seats_taken = pd.to_numeric(self._pick_col(work, ["seats_taken"], 0), errors="coerce").fillna(0).astype(int)

        deduped: dict[str, tuple] = {}
        for cid, code, title, degree, semester, level, skills, prereqs, total, taken, ch in zip(
            work["course_id"], work["code"], work["title"], work["degree"], work["semester"],
            work["level"], work["skills_required"], work["prereq_codes"],
            seats_total, seats_taken, work["credit_hours"],
        ):
            if cid and cid not in deduped:
                deduped[cid] = (
                    cid, code or cid, title, degree or "General", semester or "All Semesters",
                    level or "Beginner", skills, prereqs,
                    max(int(total), 0), max(int(taken), 0), int(ch),
                )

        if not deduped:
            return

        with self._lock:
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                self.conn.executemany(
                    """
                    INSERT OR IGNORE INTO courses
                    (course_id, code, title, degree, semester, level, skills_required, prereq_codes, seats_total, seats_taken, credit_hours)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    list(deduped.values()),
                )
                self.conn.executemany(
                    """
                    UPDATE courses
                    SET code = ?, title = ?, degree = ?, semester = ?, level = ?, skills_required = ?,
                        prereq_codes = ?, seats_total = ?, credit_hours = ?
                    WHERE course_id = ?
                    """,
                    [
                        (row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[10], row[0])
                        for row in deduped.values()
                    ],
                )
                self.conn.commit()
            except sqlite3.OperationalError:
                self.conn.rollback()
                raise

    def upsert_student(self, student_id: str, student_name: str, degree: str, semester: str) -> None:
        student_id = (student_id or "").strip()
        if not student_id:
            return
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                self.conn.execute(
                    """
                    INSERT INTO students (student_id, student_name, degree, semester, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(student_id) DO UPDATE SET
                        student_name = excluded.student_name,
                        degree = excluded.degree,
                        semester = excluded.semester,
                        updated_at = excluded.updated_at
                    """,
                    (student_id, student_name.strip(), degree.strip(), semester.strip(), now),
                )
                self.conn.commit()
            except sqlite3.OperationalError:
                self.conn.rollback()
                raise

    def get_active_credits(self, student_id: str) -> int:
        regs = self.get_registrations(student_id)
        return sum(int(r.get("credit_hours", 3)) for r in regs if r["status"] in ("ENROLLED", "WAITLISTED"))

    def create_registration_form(
        self,
        student_id: str,
        student_name: str,
        degree: str,
        semester: str,
    ) -> tuple[bool, str]:
        student_id = (student_id or "").strip()
        student_name = (student_name or "").strip()
        degree = (degree or "").strip()
        semester = (semester or "").strip()

        if not student_id or not student_name:
            return False, "Student Name and Roll Number are required to create a form."
        if not semester or semester == "Select Semester":
            return False, "Please select a Semester before creating a form."

        regs = self.get_registrations(student_id)
        if not regs:
            return False, "No registered courses found. Please register at least one course first."

        total_credits = sum(int(r.get("credit_hours", 3)) for r in regs if r["status"] in ("ENROLLED", "WAITLISTED"))
        if total_credits > MAX_CREDIT_HOURS:
            return False, CREDIT_LIMIT_MSG

        self.upsert_student(student_id, student_name, degree, semester)
        courses_list = [
            {
                "course_id": r["course_id"],
                "title": r["title"],
                "degree": r["degree"],
                "semester": r.get("semester", semester),
                "credit_hours": int(r.get("credit_hours", 3)),
                "status": r["status"],
            }
            for r in regs
        ]
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._lock:
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                cur = self.conn.execute(
                    """
                    INSERT INTO registration_forms
                    (student_id, student_name, degree, semester, courses_json, total_courses, total_credits, submitted_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student_id,
                        student_name,
                        degree,
                        semester,
                        json.dumps(courses_list),
                        len(courses_list),
                        total_credits,
                        now,
                    ),
                )
                self.conn.commit()
                return True, (
                    f"Registration Form #{cur.lastrowid} created successfully "
                    f"({len(courses_list)} courses, {total_credits}/{MAX_CREDIT_HOURS} credit hours)."
                )
            except sqlite3.OperationalError as exc:
                self.conn.rollback()
                return False, f"Database busy or locked: {exc}"

    def list_forms(self) -> list[dict]:
        with self._lock:
            rows = self.conn.execute(
                """
                SELECT form_id, student_id, student_name, degree, semester,
                       courses_json, total_courses, total_credits, submitted_at
                FROM registration_forms
                ORDER BY form_id DESC
                """
            ).fetchall()
        forms = []
        for r in rows:
            try:
                courses = json.loads(r[5] or "[]")
            except json.JSONDecodeError:
                courses = []
            computed_credits = sum(int(c.get("credit_hours", 3)) for c in courses)
            total_credits = int(r[7] or 0) or computed_credits
            forms.append({
                "form_id": r[0],
                "student_id": r[1],
                "student_name": r[2],
                "degree": r[3],
                "semester": r[4],
                "courses": courses,
                "total_courses": int(r[6] or len(courses)),
                "total_credits": total_credits,
                "submitted_at": r[8],
            })
        return forms

    def update_form(
        self,
        form_id: int,
        student_name: str,
        student_id: str,
        degree: str,
        semester: str,
        courses_list: list[dict],
    ) -> tuple[bool, str]:
        student_name = (student_name or "").strip()
        student_id = (student_id or "").strip()
        degree = (degree or "").strip()
        semester = (semester or "").strip()
        if not student_name or not student_id:
            return False, "Student Name and Roll Number are required."

        total_credits = sum(int(c.get("credit_hours", 3)) for c in courses_list)
        if total_credits > MAX_CREDIT_HOURS:
            return False, CREDIT_LIMIT_MSG

        with self._lock:
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                cur = self.conn.execute(
                    """
                    UPDATE registration_forms
                    SET student_name = ?,
                        student_id = ?,
                        degree = ?,
                        semester = ?,
                        courses_json = ?,
                        total_courses = ?,
                        total_credits = ?
                    WHERE form_id = ?
                    """,
                    (
                        student_name,
                        student_id,
                        degree,
                        semester,
                        json.dumps(courses_list),
                        len(courses_list),
                        total_credits,
                        int(form_id),
                    ),
                )
                self.conn.commit()
                if cur.rowcount == 0:
                    return False, f"Form #{form_id} was not found."
                return True, f"Form #{form_id} updated successfully ({total_credits}/{MAX_CREDIT_HOURS} credits)."
            except sqlite3.OperationalError as exc:
                self.conn.rollback()
                return False, f"Database busy or locked: {exc}"

    def delete_form(self, form_id: int) -> tuple[bool, str]:
        with self._lock:
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                cur = self.conn.execute(
                    "DELETE FROM registration_forms WHERE form_id = ?",
                    (int(form_id),),
                )
                self.conn.commit()
                if cur.rowcount == 0:
                    return False, f"Form #{form_id} was not found."
                return True, f"Form #{form_id} deleted successfully."
            except sqlite3.OperationalError as exc:
                self.conn.rollback()
                return False, f"Database busy or locked: {exc}"

    def list_courses(self, degree: str | None = None, semester: str | None = None) -> list[dict]:
        query = """
            SELECT course_id, title, degree, COALESCE(semester, 'All Semesters'), level,
                   prereq_codes, seats_total, seats_taken, COALESCE(credit_hours, 3)
            FROM courses WHERE 1=1
        """
        params: list[str] = []
        if not self._is_all_degrees(degree):
            query += " AND degree = ?"
            params.append(degree.strip())
        if semester and semester.strip() not in {"", "Select Semester", "All Semesters"}:
            query += " AND (semester = ? OR semester = 'All Semesters' OR semester IS NULL)"
            params.append(semester.strip())
        query += " ORDER BY course_id"

        with self._lock:
            rows = self.conn.execute(query, params).fetchall()
        return [
            {
                "course_id": r[0], "title": r[1], "degree": r[2], "semester": r[3],
                "level": r[4], "prereq_codes": r[5] or "",
                "seats_total": int(r[6] or 0), "seats_taken": int(r[7] or 0),
                "credit_hours": int(r[8] or 3),
            }
            for r in rows
        ]

    def get_registrations(self, student_id: str) -> list[dict]:
        student_id = (student_id or "").strip()
        if not student_id:
            return []
        with self._lock:
            rows = self.conn.execute(
                """
                SELECT r.course_id, c.title, c.degree, COALESCE(c.semester, 'All Semesters'),
                       c.level, r.status, c.seats_total, c.seats_taken, COALESCE(c.credit_hours, 3)
                FROM registrations r
                LEFT JOIN courses c ON UPPER(TRIM(r.course_id)) = UPPER(TRIM(c.course_id))
                WHERE LOWER(TRIM(r.student_id)) = LOWER(TRIM(?))
                ORDER BY r.id DESC
                """,
                (student_id,),
            ).fetchall()
        return [
            {
                "course_id": r[0], "title": r[1] or r[0], "degree": r[2] or "General",
                "semester": r[3] or "All Semesters", "level": r[4] or "", "status": r[5],
                "seats_total": int(r[6] or 0), "seats_taken": int(r[7] or 0),
                "credit_hours": int(r[8] or 3),
            }
            for r in rows
        ]

    def register_course(
        self,
        student_id: str,
        course_id: str,
        completed_courses: set[str],
        selected_degree: str = "All Degrees",
        max_courses: int = 20,
        ignore_prereqs: bool = True,
        max_credits: int = MAX_CREDIT_HOURS,
    ) -> tuple[bool, str]:
        student_id = (student_id or "").strip()
        course_id = (course_id or "").strip().upper()
        if not student_id or not course_id:
            return False, "Student ID and Course ID are required."

        credit_limit = MAX_CREDIT_HOURS
        course_cap = max(int(max_courses or 8), 8)

        with self._lock:
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                row = self.conn.execute(
                    """
                    SELECT course_id, degree, prereq_codes, seats_total, seats_taken, COALESCE(credit_hours, 3)
                    FROM courses WHERE UPPER(TRIM(course_id)) = ?
                    """,
                    (course_id,),
                ).fetchone()
                if not row:
                    self.conn.rollback()
                    return False, f"Course '{course_id}' was not found in the catalog."

                db_course_id, seats_total, seats_taken, course_credits = (
                    row[0], int(row[3] or 0), int(row[4] or 0), int(row[5] or 3),
                )

                reg_rows = self.conn.execute(
                    """
                    SELECT UPPER(TRIM(r.course_id)), r.status, COALESCE(c.credit_hours, 3)
                    FROM registrations r
                    LEFT JOIN courses c ON UPPER(TRIM(r.course_id)) = UPPER(TRIM(c.course_id))
                    WHERE LOWER(TRIM(r.student_id)) = LOWER(TRIM(?))
                      AND r.status IN ('ENROLLED', 'WAITLISTED')
                    """,
                    (student_id,),
                ).fetchall()
                existing_map = {r[0]: r[1] for r in reg_rows if r[0]}
                current_credits = sum(int(r[2] or 3) for r in reg_rows)

                if db_course_id in existing_map:
                    self.conn.rollback()
                    return False, f"You are already registered for {db_course_id} ({existing_map[db_course_id]})."

                if current_credits + course_credits > credit_limit:
                    self.conn.rollback()
                    return False, CREDIT_LIMIT_MSG

                if len(existing_map) >= course_cap:
                    self.conn.rollback()
                    return False, f"Course limit reached: you can hold at most {course_cap} active courses."

                status = "ENROLLED" if seats_taken < seats_total else "WAITLISTED"
                self.conn.execute(
                    "INSERT INTO registrations (student_id, course_id, status) VALUES (?, ?, ?)",
                    (student_id, db_course_id, status),
                )
                if status == "ENROLLED":
                    self.conn.execute(
                        "UPDATE courses SET seats_taken = seats_taken + 1 WHERE course_id = ?",
                        (db_course_id,),
                    )
                self.conn.commit()
                new_credits = current_credits + course_credits
                return True, f"Registered ({db_course_id}, {course_credits} CH) — Status: {status} ({new_credits}/{credit_limit} CH)"
            except sqlite3.IntegrityError:
                self.conn.rollback()
                return False, f"You are already registered for {course_id}."
            except sqlite3.OperationalError as exc:
                self.conn.rollback()
                return False, f"Database busy or locked: {exc}"

    def register_all_courses(
        self,
        student_id: str,
        course_ids: list[str],
        completed_courses: set[str],
        selected_degree: str = "All Degrees",
        max_courses: int = 20,
        ignore_prereqs: bool = True,
        max_credits: int = MAX_CREDIT_HOURS,
    ) -> tuple[int, list[str]]:
        student_id = (student_id or "").strip()
        if not student_id:
            return 0, ["Student ID is required."]

        credit_limit = MAX_CREDIT_HOURS
        course_cap = max(int(max_courses or 8), len(course_ids), 8)

        normalized_ids: list[str] = []
        seen: set[str] = set()
        for cid in course_ids:
            clean = str(cid).strip().upper()
            if clean and clean not in seen:
                seen.add(clean)
                normalized_ids.append(clean)

        if not normalized_ids:
            return 0, ["No courses selected to register."]

        registered_count = 0
        messages: list[str] = []
        hit_credit_limit = False

        with self._lock:
            try:
                self.conn.execute("BEGIN IMMEDIATE")

                reg_rows = self.conn.execute(
                    """
                    SELECT UPPER(TRIM(r.course_id)), COALESCE(c.credit_hours, 3)
                    FROM registrations r
                    LEFT JOIN courses c ON UPPER(TRIM(r.course_id)) = UPPER(TRIM(c.course_id))
                    WHERE LOWER(TRIM(r.student_id)) = LOWER(TRIM(?))
                      AND r.status IN ('ENROLLED', 'WAITLISTED')
                    """,
                    (student_id,),
                ).fetchall()
                existing_set = {r[0] for r in reg_rows if r[0]}
                active_count = len(existing_set)
                current_credits = sum(int(r[1] or 3) for r in reg_rows)

                for cid in normalized_ids:
                    if current_credits >= credit_limit:
                        hit_credit_limit = True
                        break

                    if cid in existing_set:
                        messages.append(f"{cid}: Already registered.")
                        continue

                    if active_count >= course_cap:
                        continue

                    row = self.conn.execute(
                        """
                        SELECT course_id, degree, prereq_codes, seats_total, seats_taken, COALESCE(credit_hours, 3)
                        FROM courses WHERE UPPER(TRIM(course_id)) = ?
                        """,
                        (cid,),
                    ).fetchone()
                    if not row:
                        messages.append(f"{cid}: Not found in catalog.")
                        continue

                    db_course_id, seats_total, seats_taken, course_credits = (
                        row[0], int(row[3] or 0), int(row[4] or 0), int(row[5] or 3),
                    )

                    if current_credits + course_credits > credit_limit:
                        hit_credit_limit = True
                        messages.append(f"{db_course_id}: {CREDIT_LIMIT_MSG}")
                        continue

                    status = "ENROLLED" if seats_taken < seats_total else "WAITLISTED"
                    self.conn.execute(
                        "INSERT INTO registrations (student_id, course_id, status) VALUES (?, ?, ?)",
                        (student_id, db_course_id, status),
                    )
                    if status == "ENROLLED":
                        self.conn.execute(
                            "UPDATE courses SET seats_taken = seats_taken + 1 WHERE course_id = ?",
                            (db_course_id,),
                        )

                    existing_set.add(db_course_id)
                    active_count += 1
                    current_credits += course_credits
                    registered_count += 1
                    messages.append(f"{db_course_id}: Registered ({status}, {course_credits} CH).")

                if hit_credit_limit and current_credits >= credit_limit:
                    messages.append(CREDIT_LIMIT_MSG)

                self.conn.commit()
                return registered_count, messages
            except sqlite3.OperationalError as exc:
                self.conn.rollback()
                return 0, [f"Database busy or locked: {exc}"]

    def drop_course(self, student_id: str, course_id: str) -> tuple[bool, str]:
        student_id = (student_id or "").strip()
        course_id = (course_id or "").strip().upper()
        with self._lock:
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                reg = self.conn.execute(
                    """
                    SELECT course_id, status FROM registrations
                    WHERE LOWER(TRIM(student_id)) = LOWER(TRIM(?))
                      AND UPPER(TRIM(course_id)) = ?
                    """,
                    (student_id, course_id),
                ).fetchone()
                if not reg:
                    self.conn.rollback()
                    return False, "Registration record not found."

                db_course_id, status = reg[0], reg[1]
                self.conn.execute(
                    """
                    DELETE FROM registrations
                    WHERE LOWER(TRIM(student_id)) = LOWER(TRIM(?))
                      AND course_id = ?
                    """,
                    (student_id, db_course_id),
                )
                if status == "ENROLLED":
                    self.conn.execute(
                        """
                        UPDATE courses
                        SET seats_taken = CASE WHEN seats_taken > 0 THEN seats_taken - 1 ELSE 0 END
                        WHERE course_id = ?
                        """,
                        (db_course_id,),
                    )
                self.conn.commit()
                return True, f"{db_course_id} has been dropped (previous status: {status})."
            except sqlite3.OperationalError as exc:
                self.conn.rollback()
                return False, f"Database busy or locked: {exc}"

    def close(self) -> None:
        with self._lock:
            self.conn.close()