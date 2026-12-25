const get = (id) => document.getElementById(id);
const number = new Intl.NumberFormat("en-US");

function drawReading(reading) {
  const ctx = get("measure").getContext("2d");
  ctx.setTransform(2, 0, 0, 2, 0, 0);
  ctx.fillStyle = "#f5f6eb";
  ctx.fillRect(0, 0, 256, 256);
  ctx.fillStyle = "#557b54";
  for (const [y, spans] of reading.stripe) {
    for (const [left, right] of spans)
      ctx.fillRect(left, y, right - left + 1, 1);
  }
  for (const [name, color] of [
    ["orange", "#ad530b"],
    ["blue", "#296c99"],
  ]) {
    ctx.fillStyle = color;
    for (const [left, top, right, bottom] of reading[name])
      ctx.fillRect(left, top, right - left, bottom - top);
  }
  if (reading.car) {
    const [x, y] = reading.car;
    ctx.strokeStyle = "#142d2b";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(x, y, 4, 0, 2 * Math.PI);
    ctx.moveTo(x - 7, y);
    ctx.lineTo(x + 7, y);
    ctx.moveTo(x, y - 7);
    ctx.lineTo(x, y + 7);
    ctx.stroke();
  }
}

function describeAction([tool, args]) {
  if (tool === "skip") return "Keep the existing controls.";
  const arrows = { ArrowLeft: "Left", ArrowRight: "Right" };
  return args.steps.map(({keys, duration_frames: frames}) => {
    const held = keys.map((key) => arrows[key] || key).join(" + ");
    if (frames === 0) return held ? "Leave " + held + " held" : "Leave keys up";
    return (held || "Coast") + " for " + frames + (frames === 1 ? " frame" : " frames");
  }).join(" → ") + ".";
}

async function start() {
  const fresh = new URLSearchParams(location.search).get("sample") === "fresh";
  const response = await fetch(fresh ? "held-out/turns.json" : "turns.json?v=2");
  if (!response.ok) throw Error("Could not open the original receipts");
  const turns = await response.json();
  if (fresh) {
    get("sample-description").textContent =
      "GPT-6.2 Sol saw nine previously unseen turns from one course. Each time it received the same instructions and either the screenshot or the positions SDCP measured from it.";
    get("other-sample").textContent = "See the original twelve turns.";
    get("other-sample").href = location.pathname;
    get("timings").href = "https://github.com/lucronn/sdcp/tree/main/benchmarks/held-out-racing/fresh";
    get("timing-note").textContent =
      "Slide the deadline to recount the 18 replies. The clock starts when the picture is available and stops when the model’s move is ready. Median time was 2.12 seconds with screenshots and 1.19 seconds with measurements.";
    get("earlier-races").hidden = true;
  }
  const deadline = get("deadline");
  function countReplies() {
    const limit = deadline.valueAsNumber;
    const seconds = (limit / 1000).toFixed(1) + " s";
    get("seconds").value = seconds;
    deadline.setAttribute("aria-valuetext", seconds);
    for (const lane of ["screenshot", "measurements"]) {
      const count = turns.filter((row) => row[lane].ms <= limit).length;
      get("meter-" + lane).max = turns.length;
      get("meter-" + lane).value = count;
      get("count-" + lane).textContent = count + " of " + turns.length;
    }
  }
  countReplies();
  deadline.addEventListener("input", countReplies);
  deadline.disabled = false;
  const buttons = turns.map((row, i) => {
    const button = document.createElement("button");
    button.textContent = i + 1;
    button.setAttribute(
      "aria-label",
      "Turn " + (i + 1) + ", frame " + row.frame,
    );
    button.addEventListener("click", () => {
      location.hash = "turn-" + (i + 1);
    });
    get("buttons").appendChild(button);
    return button;
  });
  function show() {
    const match = /^#turn-(\d+)$/.exec(location.hash);
    const i =
      match && +match[1] >= 1 && +match[1] <= turns.length ? +match[1] - 1 : 0;
    const row = turns[i],
      reading = JSON.parse(row.payload);
    buttons.forEach((button, n) =>
      button.setAttribute("aria-pressed", n === i ? "true" : "false"),
    );
    get("frame").textContent =
      "Turn " +
      (i + 1) +
      " of " +
      turns.length +
      "  ·  Game frame " +
      row.frame;
    get("photo").src = row.photo;
    get("photo").alt = "Original screenshot for racing frame " + row.frame;
    for (const [key, target] of [
      ["screenshot", "photo"],
      ["measurements", "measure"],
    ]) {
      get("time-" + target).textContent =
        (row[key].ms / 1000).toFixed(2) + " s";
      get("bytes-" + target).textContent =
        number.format(row[key].bytes) + " bytes sent";
      get("action-" + target).textContent = describeAction(row[key].action);
    }
    const equal = JSON.stringify(row.screenshot.action) === JSON.stringify(row.measurements.action);
    get("agreement").textContent = equal ? "Both replies requested the exact same controls."
      : "The two replies requested different controls.";
    drawReading(reading);
    const obstacles = reading.orange.length,
      pickups = reading.blue.length;
    const car = reading.car
      ? "The car is at (" + reading.car[0] + ", " + reading.car[1] + "). "
      : "";
    get("reading").textContent =
      car +
      "SDCP measured " +
      obstacles +
      " orange obstacle" +
      (obstacles === 1 ? "" : "s") +
      " and " +
      pickups +
      " blue pickup" +
      (pickups === 1 ? "" : "s") +
      ". The diagram marks the car with a cross and the sampled lane stripe in green.";
    get("payload").textContent = row.payload;
  }
  window.addEventListener("hashchange", show);
  show();
}

start().catch(() => {
  get("frame").textContent =
    "The recorded turns could not be loaded. Reload to try again.";
});
