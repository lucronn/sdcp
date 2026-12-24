const node = id => document.getElementById(id);
let cases = [], active = 1;
const available = () => cases.filter(c => !node("miss").checked || !c.sdcp.found);
function show(id) {
  let list = available();
  const c = list.find(row => row.id === id) || list[0];
  active = c.id;
  node("case").replaceChildren(...list.map(row => new Option(
    row.id + " / 24 · " + row.editor + " · " + (row.edit === "append" ? "Type" : "Backspace"), row.id)));
  node("case").value = String(c.id);
  const index = list.indexOf(c);
  node("prev").disabled = index === 0;
  node("next").disabled = index === list.length - 1;
  node("target").textContent = "Expected word: “" + c.expected + "”";
  node("context").textContent = c.editor + " · " + (c.edit === "append" ? "One letter added" : "One letter deleted") +
    " · Previously “" + c.previous + "” · Frame " + c.frame;
  node("full-image").src = node("after").href = "images/" + c.id + "-after.png";
  node("before").href = "images/" + c.id + "-before.png";
  node("read-image").src = "images/" + c.id + "-read.png";
  node("read-image").style.width = Math.min(420, c.bounds[2] * 2) + "px";
  for (const name of ["full", "sdcp"]) {
    const read = c[name];
    node(name + "-meta").textContent = (read.found ? "Word found" : "Word missed") + " · " +
      read.ms.toFixed(1) + " ms · " + read.pixels.toLocaleString("en-US") + " pixels";
    node(name + "-text").textContent = read.text || "(empty reading)";
  }
  history.replaceState(null, "", "#edit-" + c.id);
}
function fromHash() {
  const match = /^#edit-(\d+)$/.exec(location.hash);
  const id = match ? Number(match[1]) : 1;
  if (node("miss").checked && !available().some(c => c.id === id)) node("miss").checked = false;
  show(id);
}
fetch("cases.json").then(r => { if (!r.ok) throw Error(); return r.json(); }).then(rows => {
  cases = rows;
  fromHash();
  node("comparison").hidden = false;
  node("status").textContent = "";
  node("case").onchange = () => show(Number(node("case").value));
  node("miss").onchange = () => show(active);
  for (const [id,dir] of [["prev",-1],["next",1]]) node(id).onclick = () => {
    const list = available();
    show(list[list.findIndex(c => c.id === active) + dir].id);
  };
  window.addEventListener("hashchange", fromHash);
}).catch(() => { node("status").textContent = "The recorded edits could not be loaded. Reload to try again."; });
