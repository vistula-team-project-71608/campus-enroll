import argparse
import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parent
CATALOG_SQL = """
    SELECT c.id, c.code, c.title, c.capacity,
           COUNT(e.student_id) AS enrolled,
           c.capacity - COUNT(e.student_id) AS available
    FROM courses AS c
    LEFT JOIN enrollments AS e ON e.course_id = c.id
    GROUP BY c.id, c.code, c.title, c.capacity
    ORDER BY c.code
""".strip()
ROSTER_SQL = """
    SELECT s.name, s.email, e.enrolled_at
    FROM enrollments AS e
    JOIN students AS s ON s.id = e.student_id
    WHERE e.course_id = ?
    ORDER BY s.name, s.id
""".strip()
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
}


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(path):
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        with db:
            if db.execute("PRAGMA user_version").fetchone()[0] == 0:
                for filename in ("schema.sql", "seed.sql"):
                    sql = (ROOT / filename).read_text(encoding="utf-8")
                    for statement in sql.split(";"):
                        if statement.strip():
                            db.execute(statement)
                db.execute("PRAGMA user_version = 1")


def positive_id(value):
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise RequestError(400, "Choose a valid student or course.")
    return value


def update_enrollment(db, *, enroll, student_id, course_id):
    db.execute("BEGIN IMMEDIATE")
    with db:
        if not db.execute("SELECT 1 FROM students WHERE id = ?", (student_id,)).fetchone():
            raise RequestError(404, "Student could not be found.")
        course = db.execute("SELECT capacity FROM courses WHERE id = ?", (course_id,)).fetchone()
        if course is None:
            raise RequestError(404, "Course could not be found.")

        pair = (student_id, course_id)
        if not enroll:
            removed = db.execute(
                "DELETE FROM enrollments WHERE student_id = ? AND course_id = ?", pair
            ).rowcount
            if removed == 0:
                raise RequestError(404, "This student has no enrollment in this course.")
            return

        if db.execute(
            "SELECT 1 FROM enrollments WHERE student_id = ? AND course_id = ?", pair
        ).fetchone():
            raise RequestError(409, "This student is already enrolled in this course.")
        enrolled = db.execute(
            "SELECT COUNT(*) FROM enrollments WHERE course_id = ?", (course_id,)
        ).fetchone()[0]
        if enrolled >= course["capacity"]:
            raise RequestError(409, "This course is full.")
        db.execute("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)", pair)


class Handler(BaseHTTPRequestHandler):
    def send_content(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, payload):
        self.send_content(status, json.dumps(payload).encode(), "application/json; charset=utf-8")

    def handle_api(self, action):
        try:
            with closing(connect(self.server.db_path)) as db:
                status, result = action(db)
        except RequestError as error:
            status, result = error.status, {"error": str(error)}
        except sqlite3.OperationalError as error:
            if getattr(error, "sqlite_errorcode", 0) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                status, result = 503, {"error": "The database is busy. Please try again."}
            else:
                self.log_error("Database operation failed: %s", error)
                status, result = 500, {"error": "Could not complete the database operation."}
        self.send_json(status, result)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path in STATIC:
            filename, content_type = STATIC[url.path]
            self.send_content(200, (ROOT / "static" / filename).read_bytes(), content_type)
            return

        def read(db):
            if url.path == "/api/catalog":
                return 200, {
                    "courses": [dict(row) for row in db.execute(CATALOG_SQL)],
                    "students": [dict(row) for row in db.execute(
                        "SELECT id, name FROM students ORDER BY name, id"
                    )],
                    "sql": CATALOG_SQL,
                }
            if url.path == "/api/roster":
                try:
                    course_id = positive_id(int(parse_qs(url.query).get("course_id", [""])[0]))
                except ValueError:
                    raise RequestError(400, "Choose a valid course.") from None
                if not db.execute("SELECT 1 FROM courses WHERE id = ?", (course_id,)).fetchone():
                    raise RequestError(404, "Course could not be found.")
                return 200, {
                    "rows": [dict(row) for row in db.execute(ROSTER_SQL, (course_id,))],
                    "sql": ROSTER_SQL,
                }
            raise RequestError(404, "Page could not be found.")

        self.handle_api(read)

    def change_enrollment(self, *, enroll):
        def change(db):
            if urlsplit(self.path).path != "/api/enrollments":
                raise RequestError(404, "Page could not be found.")
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if self.headers.get_content_type() != "application/json" or not 0 < length <= 2048:
                    raise ValueError
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError
            except ValueError:
                raise RequestError(400, "Supply a valid enrollment request.") from None

            update_enrollment(db, enroll=enroll, student_id=positive_id(payload.get("student_id")),
                              course_id=positive_id(payload.get("course_id")))
            return (201, {"message": "Enrollment saved."}) if enroll else (
                200, {"message": "Enrollment withdrawn."})

        self.handle_api(change)

    def do_POST(self):
        self.change_enrollment(enroll=True)

    def do_DELETE(self):
        self.change_enrollment(enroll=False)


def main():
    parser = argparse.ArgumentParser(description="Run Campus Enroll locally.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", type=Path, default=ROOT / "campus.sqlite3")
    args = parser.parse_args()
    args.db.parent.mkdir(parents=True, exist_ok=True)
    initialize(args.db)
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.db_path = args.db
        print(f"Campus Enroll is running at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
