-- Read and sort the larger courses.
SELECT code, title, capacity
FROM courses
WHERE capacity >= 3
ORDER BY code;

-- DB101 roster. The app binds course_id as a parameter.
SELECT s.name, s.email
FROM enrollments AS e
JOIN students AS s ON s.id = e.student_id
WHERE e.course_id = 1
ORDER BY s.name, s.id;

-- Counts and open seats, including courses with zero enrollments.
SELECT c.code, c.capacity, COUNT(e.student_id) AS enrolled,
       c.capacity - COUNT(e.student_id) AS available
FROM courses AS c
LEFT JOIN enrollments AS e ON e.course_id = c.id
GROUP BY c.id, c.code, c.capacity
ORDER BY c.code;

-- Exercise solution. Keep only the groups with two or more students.
SELECT c.code, COUNT(e.student_id) AS enrolled
FROM courses AS c
LEFT JOIN enrollments AS e ON e.course_id = c.id
GROUP BY c.id, c.code
HAVING COUNT(e.student_id) >= 2
ORDER BY c.code;
