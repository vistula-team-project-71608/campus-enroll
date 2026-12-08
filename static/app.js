const byId = (id) => document.getElementById(id);
const student = byId("student");
const course = byId("course");
const rosterCourse = byId("roster-course");
const form = byId("registration");
const buttons = [...form.querySelectorAll("button")];
let rosterRequest = 0;

async function request(path, options) {
  const response = await fetch(path, options);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "The request could not be completed.");
  return payload;
}

function showStatus(message, failed = false) {
  byId("status").textContent = message;
  byId("status").dataset.error = failed;
}

function fillOptions(select, rows, label) {
  const previous = select.value;
  select.replaceChildren(...rows.map((row) => new Option(label(row), row.id)));
  if (rows.some((row) => String(row.id) === previous)) select.value = previous;
  select.disabled = rows.length === 0;
}

function cell(row, value, className) {
  const td = row.insertCell();
  td.textContent = value;
  if (className) td.className = className;
  return td;
}

function emptyTable(body, columns, message) {
  body.replaceChildren();
  cell(body.insertRow(), message).colSpan = columns;
}

async function loadCatalog() {
  const { courses, students, sql } = await request("/api/catalog");
  const body = byId("catalog");
  body.replaceChildren();
  for (const item of courses) {
    const row = body.insertRow();
    const title = cell(row, item.title);
    const code = document.createElement("span");
    code.className = "course-code";
    code.textContent = item.code;
    title.prepend(code);
    cell(row, `${item.enrolled} / ${item.capacity}`);
    const seats = document.createElement("span");
    seats.className = item.available ? "seats" : "seats full";
    seats.textContent = item.available || "Full";
    cell(row, "").append(seats);
  }
  if (!courses.length) emptyTable(body, 3, "No courses available.");
  byId("catalog-sql").textContent = sql;
  fillOptions(student, students, (item) => item.name);
  const label = (item) => `${item.code} ${item.title}`;
  fillOptions(course, courses, label);
  fillOptions(rosterCourse, courses, label);
}

async function loadRoster() {
  const ticket = ++rosterRequest;
  const body = byId("roster");
  if (!rosterCourse.value) {
    emptyTable(body, 2, "No course selected.");
    return;
  }
  try {
    const { rows, sql } = await request(`/api/roster?course_id=${rosterCourse.value}`);
    if (ticket !== rosterRequest) return;
    body.replaceChildren();
    for (const studentRow of rows) {
      const row = body.insertRow();
      cell(row, studentRow.name);
      cell(row, studentRow.email);
    }
    if (!rows.length) emptyTable(body, 2, "Nobody is enrolled in this course yet.");
    byId("roster-sql").textContent = sql;
  } catch (error) {
    if (ticket === rosterRequest) emptyTable(body, 2, error.message);
  }
}

function updateButtons(busy = false) {
  for (const button of buttons) button.disabled = busy || !student.value || !course.value;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const selectedCourse = course.value;
  const selectedStudent = student.value;
  const method = event.submitter?.value === "withdraw" ? "DELETE" : "POST";
  updateButtons(true);
  showStatus("Saving…");
  try {
    const { message } = await request("/api/enrollments", {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ student_id: Number(selectedStudent), course_id: Number(selectedCourse) }),
    });
    showStatus(message);
  } catch (error) {
    showStatus(error.message, true);
  }
  try {
    await loadCatalog();
    rosterCourse.value = selectedCourse;
    await loadRoster();
  } catch (error) {
    showStatus(`Could not refresh the catalog. ${error.message}`, true);
  } finally {
    updateButtons();
  }
});

rosterCourse.addEventListener("change", loadRoster);
loadCatalog().then(() => {
  updateButtons();
  return loadRoster();
}).catch((error) => {
  emptyTable(byId("catalog"), 3, "Course catalog unavailable.");
  emptyTable(byId("roster"), 2, "Course roster unavailable.");
  showStatus(error.message, true);
});
