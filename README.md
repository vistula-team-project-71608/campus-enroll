# Campus Enroll

Campus Enroll is a course registration app for a class presentation on relational databases and SQL. It displays courses and available seats, shows class rosters, and lets you enroll or withdraw a student. The catalog and roster each show the SQL that generated them.

## Run the application

You need Python 3.11 or later and a web browser. The app uses Python's standard library and SQLite. Open a terminal in the folder containing `app.py`.

```powershell
python app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). If `python` is unavailable on Windows, use `py app.py`. Stop the server with Ctrl+C. The first run creates `campus.sqlite3` and populates it with fictional records. Changes persist across server restarts. If port 8000 is in use, run `python app.py --port 8001` and open port 8001 instead.

## Database design

| Table | What it stores | Key |
|---|---|---|
| `students` | Student names and unique email addresses | `id` |
| `courses` | Course codes, titles, and seat capacities | `id` |
| `enrollments` | A student, a course, and the enrollment time | `(student_id, course_id)` |

The enrollment table connects students and courses through two foreign keys. Its composite primary key prevents duplicate enrollments. The roster uses an `INNER JOIN` to retrieve student names. The catalog uses a `LEFT JOIN` and `COUNT` so courses with no enrollments still appear. The app checks available seats and inserts the enrollment in one SQLite write transaction to prevent competing requests from claiming the same seat.

## Live demonstration

1. Start with a fresh seed database. Use `python app.py --db presentation.sqlite3` with a filename that does not yet exist.
2. Show that DB101 has 2 of 3 seats occupied and that WEB110 has no students. Expand **View catalog SQL** and point to `LEFT JOIN` and `COUNT(e.student_id)`.
3. Select DB101 in **Course roster**. Show Leo Martins and Maya Chen and expand **View roster SQL**.
4. Enroll Omar Ali in DB101. His name appears in the roster and DB101 becomes 3 / 3.
5. Try enrolling Omar again, then try enrolling Sara Nowak in DB101. The first attempt reports a duplicate and the second reports that the course is full.
6. Withdraw Omar from DB101. The catalog and roster return to their starting state.

## Project files

| File | Purpose |
|---|---|
| `app.py` | Local HTTP server, parameterized SQL, and enrollment transactions |
| `schema.sql` | Tables, keys, constraints, and course index |
| `seed.sql` | Four fictional students, four courses, and five enrollments |
| `queries.sql` | Read-only SQL examples and the presentation exercise solution |
| `static/` | Browser interface |

To run `queries.sql` in a SQLite editor, open the database that the app creates, then run each SQL statement individually. The app binds to the local computer and uses a shared demo interface without user accounts.


## Team

- [Artem Yuhai (72709)](https://github.com/vistula-team-project-72709)
- [Kyrylo Yun (71608)](https://github.com/vistula-team-project-71608)
