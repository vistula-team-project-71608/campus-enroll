INSERT INTO students (id, name, email) VALUES
    (1, 'Maya Chen', 'maya@example.test'),
    (2, 'Leo Martins', 'leo@example.test'),
    (3, 'Sara Nowak', 'sara@example.test'),
    (4, 'Omar Ali', 'omar@example.test');

INSERT INTO courses (id, code, title, capacity) VALUES
    (1, 'DB101', 'Relational Databases', 3),
    (2, 'PY201', 'Python Programming', 3),
    (3, 'WEB110', 'Web Development', 2),
    (4, 'STAT210', 'Applied Statistics', 2);

INSERT INTO enrollments (student_id, course_id) VALUES
    (1, 1), (2, 1), (1, 2), (3, 2), (2, 4);
