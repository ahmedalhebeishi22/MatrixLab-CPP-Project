"use strict";

const $ = (id) => document.getElementById(id);
const binaryOperators = "+-*/";
const invalidCellCharacters = /[\s\[\];]/u;
const defaultRequest = { a: "[1 -2.5;4 5.2]", b: "[3 1;2 4]", operation: "*", exponent: "2" };
const operations = {
  "+": ["Addition", "A and B must have the same dimensions."],
  "-": ["Subtraction", "A and B must have the same dimensions."],
  "*": ["Multiplication", "The columns of A must match the rows of B."],
  T: ["Transpose", "Exchange rows and columns. Complex signs are preserved."],
  "^": ["Power", "A must be square and the exponent must be a positive integer."],
  D: ["Determinant", "A must be square. A singular matrix has determinant zero."],
  I: ["Inverse", "A must be square and invertible."],
  "/": ["Division", "Calculate A × B⁻¹. B must be square and invertible."],
};

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function api(path, request) {
  const response = await fetch(path, request === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  const data = await response.json();
  if (!response.ok && !data.output) throw new Error(data.error || "The local engine is unavailable.");
  return data;
}

// This only splits console notation for editing and display. The C++ engine
// validates numeric tokens and performs all matrix arithmetic.
function matrixRows(text) {
  if (text.length < 3 || text[0] !== "[" || text.at(-1) !== "]") return null;
  const rows = text.slice(1, -1).split(";").map((row) => row.split(" "));
  const width = rows[0].length;
  if (rows.length > 100 || width > 100 || rows.some((row) =>
    row.length !== width || row.some((value) => !value || invalidCellCharacters.test(value)))) return null;
  return rows;
}

function consoleMatrix(rows) {
  return `[${rows.map((row) => row.join(" ")).join(";")}]`;
}

function displayTable(rows) {
  const table = element("table", "matrix-table result-table");
  table.setAttribute("aria-label", "Calculated matrix");
  const body = table.createTBody();
  for (const row of rows) {
    const tr = body.insertRow();
    for (const token of row) tr.insertCell().textContent = token;
  }
  const bracket = element("div", "matrix-bracket");
  bracket.append(table);
  return bracket;
}

function editMatrix(id, name) {
  const card = $(id);
  card.innerHTML = `
    <header class="panel-heading editor-heading">
      <h2>Matrix ${name}</h2>
      <div class="segmented" role="group" aria-label="Matrix ${name} input mode">
        <button type="button" data-mode="grid">Grid</button>
        <button type="button" data-mode="text">Text</button>
      </div>
    </header>
    <div class="editor-body">
      <div class="editor-controls">
        <label>Rows <input aria-label="Matrix ${name} rows" class="rows" type="number" min="1" max="100" value="2"></label>
        <label>Cols <input aria-label="Matrix ${name} columns" class="columns" type="number" min="1" max="100" value="2"></label>
        <button type="button" class="button compact resize">Resize</button>
      </div>
      <div class="editor-input"></div>
      <p class="editor-foot" role="status"></p>
    </div>`;
  const container = card.querySelector(".editor-input");
  const footer = card.querySelector(".editor-foot");
  const rowsInput = card.querySelector(".rows");
  const columnsInput = card.querySelector(".columns");
  const modeButtons = [...card.querySelectorAll("[data-mode]")];
  let mode = "grid";
  let control;

  function feedback(message, error = false) {
    footer.textContent = message;
    footer.classList.toggle("error", error);
  }

  function gridFits(rows) {
    return rows.length <= 8 && rows[0].length <= 6;
  }

  function value() {
    if (mode === "text") return control.value;
    const rows = [...control.rows].map((row) => [...row.cells].map((cell) => {
      const token = cell.firstElementChild.value.trim();
      if (!token || invalidCellCharacters.test(token)) {
        throw new Error(`Matrix ${name}: enter one number in each grid cell.`);
      }
      return token;
    }));
    return consoleMatrix(rows);
  }

  function updateDimensions(rows) {
    rowsInput.value = rows.length;
    columnsInput.value = rows[0].length;
  }

  function render(text, preferredMode) {
    const rows = matrixRows(text);
    mode = preferredMode === "grid" && rows && gridFits(rows) ? "grid" : "text";
    for (const button of modeButtons) button.setAttribute("aria-pressed", String(button.dataset.mode === mode));
    if (rows) updateDimensions(rows);
    container.replaceChildren();
    if (mode === "text") {
      control = element("textarea", "matrix-text");
      control.setAttribute("aria-label", `Matrix ${name} in console notation`);
      control.spellcheck = false;
      control.value = text;
      container.append(control);
      feedback("One line · [1 2;3 4]");
    } else {
      const surface = element("div", "matrix-surface");
      const bracket = element("div", "matrix-bracket");
      control = element("table", "matrix-table");
      const body = control.createTBody();
      rows.forEach((row, rowIndex) => {
        const tr = body.insertRow();
        row.forEach((token, columnIndex) => {
          const input = element("input", "matrix-cell");
          input.setAttribute("aria-label", `Matrix ${name} row ${rowIndex + 1} column ${columnIndex + 1}`);
          input.autocomplete = "off";
          input.spellcheck = false;
          input.value = token;
          tr.insertCell().append(input);
        });
      });
      bracket.append(control);
      surface.append(bracket);
      container.append(surface);
      feedback(`${rows.length} × ${rows[0].length} matrix`);
    }
  }

  card.querySelector(".resize").addEventListener("click", () => {
    const height = rowsInput.valueAsNumber;
    const width = columnsInput.valueAsNumber;
    if (![height, width].every((size) => Number.isInteger(size) && size >= 1 && size <= 100)) {
      feedback("Enter row and column counts from 1 to 100.", true);
      return;
    }
    try {
      const before = matrixRows(value());
      if (!before) throw new Error("Correct the matrix notation before resizing.");
      const next = Array.from({ length: height }, (_, row) =>
        Array.from({ length: width }, (_, column) => before[row]?.[column] ?? "0"));
      render(consoleMatrix(next), mode);
      changed();
    } catch (error) {
      feedback(error.message, true);
    }
  });

  for (const button of modeButtons) button.addEventListener("click", () => {
    if (mode === button.dataset.mode) return;
    try {
      const text = value();
      const rows = matrixRows(text);
      if (mode === "text" && !rows) throw new Error("Correct the matrix notation before switching to grid view.");
      if (mode === "text" && !gridFits(rows)) throw new Error("Use text mode for matrices larger than 8 × 6.");
      render(text, button.dataset.mode);
    } catch (error) {
      feedback(error.message, true);
    }
  });
  container.addEventListener("input", () => {
    if (mode === "text") {
      const rows = matrixRows(control.value);
      if (rows) updateDimensions(rows);
      feedback(rows ? `${rows.length} × ${rows[0].length} matrix · Text mode` : "One line · [1 2;3 4]");
    }
    changed();
  });
  return { value, load: (text) => render(text, "grid") };
}

let operation = defaultRequest.operation;
let revision = 0;
let calculationId = 0;
let lastOutput = null;
const editorA = editMatrix("matrix-a", "A");
const editorB = editMatrix("matrix-b", "B");
const operationButtons = [...document.querySelectorAll("[data-op]")];

function status(message, tone = "") {
  $("result-status").textContent = message;
  $("result-status").dataset.tone = tone;
}

function changed() {
  revision += 1;
  if (lastOutput !== null || $("calculator").querySelector(".result-panel").getAttribute("aria-busy") === "true") {
    $("copy-result").disabled = true;
    status("Inputs changed. Calculate to refresh the result.");
  }
}

function setOperation(next) {
  operation = next;
  for (const button of operationButtons) button.setAttribute("aria-pressed", String(button.dataset.op === operation));
  $("matrix-b").hidden = !binaryOperators.includes(operation);
  $("matrix-pair").dataset.single = String($("matrix-b").hidden);
  $("power-panel").hidden = operation !== "^";
  $("operation-title").textContent = operations[operation][0];
  $("operation-hint").textContent = operations[operation][1];
  changed();
}

function loadWorkspace(request) {
  editorA.load(request.a);
  editorB.load(request.b ?? defaultRequest.b);
  $("exponent").value = request.exponent ?? defaultRequest.exponent;
  setOperation(request.operation);
}

function explainError(request) {
  const a = matrixRows(request.a);
  if (!a) return "Use brackets, single spaces between entries, and equal row lengths in matrix A. Each dimension must be 1–100.";
  if (binaryOperators.includes(operation)) {
    const b = matrixRows(request.b);
    if (!b) return "Use brackets, single spaces between entries, and equal row lengths in matrix B. Each dimension must be 1–100.";
    if ("+-".includes(operation) && (a.length !== b.length || a[0].length !== b[0].length)) {
      return "Matrix A and matrix B must have the same dimensions.";
    }
    if ("*/".includes(operation) && a[0].length !== b.length) {
      return "The columns of matrix A must match the rows of matrix B.";
    }
    if (operation === "/" && b.length !== b[0].length) return "Matrix B must be square for division.";
  }
  if ("^DI".includes(operation) && a.length !== a[0].length) return "Matrix A must be square for this operation.";
  if (operation === "^" &&
      (!/^\+?\d+$/.test(request.exponent) || !/[1-9]/.test(request.exponent))) {
    return "Enter a positive integer exponent.";
  }
  return {
    I: "Check the numeric entries and confirm matrix A is invertible and its inverse fits in float range.",
    "/": "Check the numeric entries and confirm matrix B is invertible and the arithmetic fits in float range.",
    "^": "Check the numeric entries, exponent range, and whether the power fits in float range.",
  }[operation] || "Check the numeric entries and whether the result fits in float range.";
}

function showOutput(output, message) {
  lastOutput = output;
  const view = $("result-view");
  view.replaceChildren();
  $("console-output").textContent = output;
  $("copy-result").disabled = false;
  if (output === "ERROR") {
    view.append(element("p", "fail", message));
    $("result-shape").textContent = "ERROR";
    status("Request rejected", "error");
    return;
  }
  const rows = matrixRows(output);
  if (rows) {
    if (rows.length <= 8 && rows[0].length <= 6) {
      view.append(displayTable(rows));
    } else {
      view.append(element("p", "muted", "Large matrix. View or copy the full result below."));
    }
    $("result-shape").textContent = `${rows.length} × ${rows[0].length}`;
  } else {
    view.append(element("div", "scalar-result", output));
    $("result-shape").textContent = "Scalar";
  }
  status("Calculation complete", "ok");
}

async function calculate(event) {
  event?.preventDefault();
  const requestRevision = revision;
  const id = ++calculationId;
  const result = document.querySelector(".result-panel");
  result.setAttribute("aria-busy", "true");
  $("calculate").disabled = true;
  $("copy-result").disabled = true;
  status("Calculating…");
  try {
    const request = { operation, a: editorA.value() };
    if (binaryOperators.includes(operation)) request.b = editorB.value();
    if (operation === "^") request.exponent = $("exponent").value;
    const data = await api("/api/calculate", request);
    if (id !== calculationId || requestRevision !== revision) return;
    showOutput(data.output, data.output === "ERROR" ? explainError(request) : "");
  } catch (error) {
    if (id !== calculationId || requestRevision !== revision) return;
    lastOutput = null;
    $("result-view").replaceChildren(element("p", "fail", error.message));
    $("result-shape").textContent = "—";
    $("console-output").textContent = "—";
    status("Calculation unavailable", "error");
  } finally {
    if (id === calculationId) {
      result.setAttribute("aria-busy", "false");
      $("calculate").disabled = false;
    }
  }
}

for (const button of operationButtons) button.addEventListener("click", () => setOperation(button.dataset.op));
$("calculator").addEventListener("submit", calculate);
$("exponent").addEventListener("input", changed);
$("reset-workspace").addEventListener("click", () => {
  $("presets").value = "";
  loadWorkspace(defaultRequest);
  calculate();
});
$("workspace").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey) && !$("calculate").disabled) {
    event.preventDefault();
    calculate();
  }
});
$("copy-result").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(lastOutput);
    status("Console output copied", "ok");
  } catch {
    status("Clipboard unavailable. Select and copy the console output manually.", "error");
  }
});

// A top-view vehicle. Points are columns of P = [x positions; y positions].
const outline = [
  [-3.3, -0.75], [-2.9, -1.25], [-1.8, -1.42], [1.9, -1.42],
  [2.9, -1.18], [3.4, -0.69], [3.4, 0.69], [2.9, 1.18],
  [1.9, 1.42], [-1.8, 1.42], [-2.9, 1.25], [-3.3, 0.75],
];
const details = [
  [[-1.6, -1.04], [0.85, -1.04], [1.58, -0.77], [1.58, 0.77], [0.85, 1.04], [-1.6, 1.04], [-2.1, 0.69], [-2.1, -0.69], [-1.6, -1.04]],
  [[0.65, -1.04], [0.88, -0.74], [0.88, 0.74], [0.65, 1.04]],
  [[-1.42, -1.04], [-1.67, -0.74], [-1.67, 0.74], [-1.42, 1.04]],
  [[2.71, -0.95], [3.12, -0.68], [3.21, -0.40]],
  [[2.71, 0.95], [3.12, 0.68], [3.21, 0.40]],
  [[-2.84, -0.95], [-3.0, -0.64]],
  [[-2.84, 0.95], [-3.0, 0.64]],
];
const parts = [outline, ...details];
const vehiclePoints = parts.flat();
const pointMatrix = consoleMatrix([vehiclePoints.map(([x]) => x), vehiclePoints.map(([, y]) => y)]);
const svgNamespace = "http://www.w3.org/2000/svg";
const plotOrigin = [360, 220];
const units = 27;
const toPlot = ([x, y]) => [plotOrigin[0] + x * units, plotOrigin[1] - y * units];

function svg(tag, attributes) {
  const node = document.createElementNS(svgNamespace, tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

function plotAxes() {
  const axes = $("plot-axes");
  for (let x = -12; x <= 12; x += 2) {
    const [position] = toPlot([x, 0]);
    axes.append(svg("line", { x1: position, y1: 0, x2: position, y2: 440, class: x ? "plot-grid" : "plot-axis" }));
    if (x) addLabel(position, 237, String(x));
  }
  for (let y = -8; y <= 8; y += 2) {
    const [, position] = toPlot([0, y]);
    axes.append(svg("line", { x1: 0, y1: position, x2: 720, y2: position, class: y ? "plot-grid" : "plot-axis" }));
    if (y && Math.abs(y) < 8) addLabel(348, position + 4, String(y));
  }
  addLabel(704, 210, "X");
  addLabel(374, 17, "Y");
  addLabel(348, 237, "0");
  function addLabel(x, y, text) {
    const label = svg("text", { x, y, "text-anchor": "middle", class: "plot-label" });
    label.textContent = text;
    axes.append(label);
  }
}

function outlineElements(group) {
  return parts.map((_, index) => {
    const shape = svg(index === 0 ? "polygon" : "polyline", {});
    group.append(shape);
    return shape;
  });
}

function drawVehicle(shapes, points) {
  let start = 0;
  shapes.forEach((shape, index) => {
    const end = start + parts[index].length;
    shape.setAttribute("points", points.slice(start, end).map((point) => toPlot(point).join(",")).join(" "));
    start = end;
  });
}

plotAxes();
drawVehicle(outlineElements($("original-outline")), vehiclePoints);
const transformedShapes = outlineElements($("transformed-outline"));
let displayedPoints = vehiclePoints;
let animation = 0;
let transformRevision = 0;
let transformTimer;
let transformStarted = false;

function animateVehicle(target) {
  cancelAnimationFrame(animation);
  const start = displayedPoints;
  const duration = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 160;
  const begin = performance.now();
  function frame(now) {
    const amount = duration ? Math.min(Math.max((now - begin) / duration, 0), 1) : 1;
    const blend = amount * (2 - amount);
    displayedPoints = start.map(([x, y], index) =>
      [x + (target[index][0] - x) * blend, y + (target[index][1] - y) * blend]);
    drawVehicle(transformedShapes, displayedPoints);
    if (amount < 1) animation = requestAnimationFrame(frame);
  }
  animation = requestAnimationFrame(frame);
}

function writeCoordinates(target) {
  const rows = outline.map(([x, y], index) => {
    const tr = element("tr");
    const label = element("th", "", `P${index + 1}`);
    label.scope = "row";
    tr.append(label);
    [x, y, ...(target[index] ?? [null, null])].forEach((value) => {
      tr.append(element("td", "", value === null ? "—" : value.toFixed(3)));
    });
    return tr;
  });
  $("coordinates").replaceChildren(...rows);
}

writeCoordinates([]);
function transform() {
  const degrees = $("rotation").valueAsNumber;
  const scale = $("scale").valueAsNumber;
  $("rotation-value").textContent = `${degrees}°`;
  $("scale-value").textContent = `${scale.toFixed(2)}×`;
  const theta = degrees * Math.PI / 180;
  const cosine = scale * Math.cos(theta);
  const sine = scale * Math.sin(theta);
  const coefficient = (value) => Math.abs(value) < 1e-12 ? "0" : String(Number(value.toPrecision(9)));
  const matrix = consoleMatrix([[cosine, -sine], [sine, cosine]].map((row) => row.map(coefficient)));
  $("transform-matrix").textContent = matrix;
  const revision = ++transformRevision;
  const status = $("transform-status");
  status.textContent = "Calculating M × P…";
  status.dataset.tone = "";
  clearTimeout(transformTimer);
  transformTimer = setTimeout(async () => {
    try {
      const { output } = await api("/api/calculate", { operation: "*", a: matrix, b: pointMatrix });
      if (revision !== transformRevision) return;
      const rows = matrixRows(output);
      if (!rows || rows.length !== 2 || rows[0].length !== vehiclePoints.length) {
        throw new Error("The C++ engine did not return a coordinate matrix.");
      }
      const coordinates = rows[0].map((x, index) => [Number(x), Number(rows[1][index])]);
      if (coordinates.some((point) => point.some((value) => !Number.isFinite(value)))) {
        throw new Error("The C++ engine returned invalid coordinates.");
      }
      writeCoordinates(coordinates);
      animateVehicle(coordinates);
      status.textContent = "Coordinates calculated by the C++ engine";
      status.dataset.tone = "ok";
    } catch (error) {
      if (revision !== transformRevision) return;
      status.textContent = error.message;
      status.dataset.tone = "error";
    }
  }, 90);
}

for (const item of [$("rotation"), $("scale")]) item.addEventListener("input", transform);
$("reset-transform").addEventListener("click", () => {
  $("rotation").value = "0";
  $("scale").value = "1";
  transform();
});

let demonstrations = [];
let demoRevision = 0;
const coverageLabels = {
  total: "Regression suite", official: "Official examples", complex: "Complex operations",
  invalid: "Invalid input", maximum: "Maximum size", independent: "Independent numerical checks",
  probes: "Focused probes", real: "Real operations", edge: "Edge cases",
};
let verificationLoading = false;
async function loadVerification() {
  if (verificationLoading) return;
  verificationLoading = true;
  $("verification-status").textContent = "Running tests…";
  try {
    const evidence = await api("/api/verification");
    const byName = new Map(evidence.coverage.map((entry) => [entry.name, entry]));
    $("coverage").replaceChildren(...Object.entries(coverageLabels).map(([name, label]) => {
      const coverage = byName.get(name);
      const card = element("div", "panel coverage-card");
      card.append(element("span", "section-label", label));
      card.append(element("strong", coverage?.passed === coverage?.total && coverage ? "pass" : "",
        coverage ? `${coverage.passed}/${coverage.total}` : "—"));
      return card;
    }));
    const passed = evidence.reports.length > 0 && evidence.reports.every((report) => report.exitCode === 0);
    $("verification-status").textContent = passed ? "Runners passed" : "Review runner output";
    $("evidence").replaceChildren(...evidence.reports.map((report) => {
      const details = element("details");
      details.open = report.exitCode !== 0;
      details.append(element("summary", "", `${report.label} · ${report.exitCode === 0 ? "Passed" : "Check output"}`));
      const log = element("pre", "", [report.output.trim(), report.stderr.trim()].filter(Boolean).join("\n"));
      log.tabIndex = 0;
      details.append(log);
      return details;
    }));
  } catch (error) {
    verificationLoading = false;
    $("verification-status").textContent = "Verification unavailable";
    $("evidence").replaceChildren(element("p", "fail", error.message));
  }
}

function demoRequestText(request) {
  return [request.a, request.operation, request.b ?? request.exponent].filter((line) => line !== undefined).join("\n");
}

function fillOptions(select, entries) {
  for (const [category, label] of [["official", "Official examples"], ["complex", "Complex examples"], ["invalid", "Error cases"]]) {
    const group = element("optgroup");
    group.label = label;
    entries.forEach((demo, index) => {
      if (demo.category !== category) return;
      const option = element("option", "", demo.name);
      option.value = String(index);
      group.append(option);
    });
    if (group.children.length) select.append(group);
  }
}

function selectDemo() {
  demoRevision += 1;
  const demo = demonstrations[$("demos").value];
  $("demo-input").textContent = demo ? demoRequestText(demo.request) : "";
  $("demo-expected").textContent = demo?.expected ?? "—";
  $("demo-actual").textContent = "—";
  $("demo-status").textContent = "";
  $("run-demo").disabled = !demo;
  $("load-demo").disabled = !demo;
}

$("demos").addEventListener("change", selectDemo);
$("run-demo").addEventListener("click", async () => {
  const demo = demonstrations[$("demos").value];
  if (!demo) return;
  const revision = ++demoRevision;
  $("run-demo").disabled = true;
  const status = $("demo-status");
  status.textContent = "Running…";
  status.className = "";
  try {
    const { output } = await api("/api/calculate", demo.request);
    if (revision !== demoRevision) return;
    $("demo-actual").textContent = output;
    const matches = output === demo.expected;
    status.textContent = matches ? "Exact match" : "Output differs";
    status.className = matches ? "pass" : "fail";
  } catch (error) {
    if (revision !== demoRevision) return;
    status.textContent = error.message;
    status.className = "fail";
  } finally {
    if (revision === demoRevision) $("run-demo").disabled = false;
  }
});
$("load-demo").addEventListener("click", () => {
  const demo = demonstrations[$("demos").value];
  if (!demo) return;
  $("presets").value = $("demos").value;
  loadWorkspace(demo.request);
  location.hash = "workspace";
  calculate();
});
$("presets").addEventListener("change", () => {
  const demo = demonstrations[$("presets").value];
  if (demo) {
    loadWorkspace(demo.request);
    calculate();
  }
});

async function initialize() {
  try {
    await api("/api/status");
    const status = $("engine-status");
    status.dataset.ready = "true";
    status.lastElementChild.textContent = "Local C++ engine";
    demonstrations = await api("/api/demos");
    fillOptions($("presets"), demonstrations);
    fillOptions($("demos"), demonstrations);
    $("demos").value = "0";
    selectDemo();
  } catch {
    $("engine-status").lastElementChild.textContent = "Engine unavailable";
  }
}

function route() {
  const name = location.hash.slice(1);
  const active = ["workspace", "transform", "verification"].includes(name) ? name : "workspace";
  document.querySelectorAll(".page").forEach((page) => { page.hidden = page.id !== active; });
  for (const link of document.querySelectorAll("[data-route]")) {
    if (link.dataset.route === active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (active === "transform" && !transformStarted) {
    transformStarted = true;
    transform();
  }
  if (active === "verification") loadVerification();
}

window.addEventListener("hashchange", route);
loadWorkspace(defaultRequest);
route();
initialize();
calculate();
