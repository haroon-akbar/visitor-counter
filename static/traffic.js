// Sends requests one after another and shows which pod answered the latest ones.
const KEEP = 40; // How many of the latest answers the bars show.
const PAUSE = 200; // Milliseconds between requests.

const button = document.getElementById("toggle");
const statusText = document.getElementById("status");
const list = document.getElementById("pods");
const rows = new Map();
let answers = [];
let running = false;

document.getElementById("traffic").hidden = false;

async function ask() {
  try {
    const response = await fetch("/api/pod", {
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    if (!response.ok) throw new Error(response.status);
    const { pod, version } = await response.json();
    return { name: pod, note: `Version ${version}` };
  } catch {
    return { name: "No answer", note: "Failed", failed: true };
  }
}

function makeRow(answer) {
  const row = document.createElement("li");
  if (answer.failed) row.className = "failed";
  for (const part of ["name", "note", "bar", "number"]) {
    const element = document.createElement("span");
    element.className = part;
    row.append(element);
  }
  row.querySelector(".name").textContent = answer.name;
  row.querySelector(".note").textContent = answer.note;
  row.querySelector(".bar").append(document.createElement("i"));
  list.append(row);
  return row;
}

function draw() {
  const totals = new Map();
  for (const answer of answers) {
    totals.set(answer.name, (totals.get(answer.name) ?? 0) + 1);
    if (!rows.has(answer.name)) rows.set(answer.name, makeRow(answer));
  }
  for (const [name, row] of rows) {
    const total = totals.get(name) ?? 0;
    if (total === 0) {
      row.remove(); // This pod has not answered lately, so it is probably gone.
      rows.delete(name);
      continue;
    }
    row.querySelector("i").style.width = `${(total / answers.length) * 100}%`;
    row.querySelector(".number").textContent = total;
  }
}

async function run() {
  while (running) {
    const answer = await ask();
    if (!running) break;
    answers = [...answers, answer].slice(-KEEP);
    draw();
    await new Promise((done) => setTimeout(done, PAUSE));
  }
}

let loop = Promise.resolve();

button.addEventListener("click", () => {
  running = !running;
  button.textContent = running ? "Stop" : "Start sending requests";
  statusText.textContent = running
    ? `Sending. The bars show the latest ${KEEP} answers.`
    : "Stopped.";
  if (running) {
    loop = loop.then(() => { // Let the previous run finish first.
      answers = [];
      draw();
      return run();
    });
  }
});
