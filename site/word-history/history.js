import {loadMatcher} from "./matcher.js";
const el = id => document.getElementById(id);
let cases, current, index, match, request = 0;
const names = {"mousepad":"Mousepad", "gnome-text-editor":"GNOME Text Editor"};

function picture(image, key, width) {
  image.src = "frames/" + key + ".png";
  image.style.width = (width*3) + "px";
}

async function checkPixels(shot) {
  const turn = ++request;
  const target = cases.find(c=>c.word===el("target").value);
  el("answer").textContent = "Checking the original pixels…";
  try {
    const accepted = await match(current,shot,target);
    if (turn !== request) return;
    el("answer").textContent = accepted ? "Confirmed “"+target.word+"”" : "No match for “"+target.word+"”";
  } catch {
    if (turn === request) el("answer").textContent = "Could not verify the camera pixels.";
  }
}

function showFrame(i) {
  index = i;
  const s = current.sequence[i];
  picture(el("middleImage"),s.image,current.context_bounds[2]);
  const good = s.state === "present";
  el("detail").textContent = good ? "Recorded on Linux: confirmed “"+current.word+"”." :
    "Recorded on Linux: previous reading interrupted.";
  checkPixels(s);
  el("clock").textContent = "Frame "+s.frame+" · "+((s.paint_ns-current.sequence[0].paint_ns)/1e9).toFixed(3)+" s";
  el("timeline").value = i;
  el("previous").disabled = i===0; el("next").disabled = i===current.sequence.length-1;
  if (!el("middle").hidden) history.replaceState(null,"","#"+current.word+"-"+s.frame);
}

function openMiddle(i) {
  el("middle").hidden = false;
  el("reveal").setAttribute("aria-expanded","true");
  el("reveal").textContent = "Hide the intervening pictures";
  showFrame(i);
}

function selectCase(word,frame) {
  current = cases.find(v=>v.word===word) || cases.find(v=>v.word==="orbit");
  ++request;
  el("case").value = current.word;
  el("target").value = current.word;
  const seq = current.sequence;
  picture(el("startImage"),current.endpoint_images[0],current.field[2]);
  picture(el("endImage"),current.endpoint_images[1],current.field[2]);
  el("startLabel").textContent = "“"+current.word+"” · Frame "+seq[0].frame;
  el("endLabel").textContent = "“"+current.word+"” · Frame "+current.query_frame;
  el("timeline").max = seq.length-1;
  el("measured").textContent = "The first interruption lasted "+Math.round(current.interruption_ms)+" ms. The agent received zero images when it asked again.";
  el("middle").hidden = true; el("reveal").setAttribute("aria-expanded","false");
  el("reveal").textContent = "Show what happened between checks";
  index = seq.findIndex(s=>s.frame===current.first_break);
  if (frame !== undefined) {
    const i = seq.findIndex(s=>s.frame===frame);
    if (i>=0) openMiddle(i);
  }
  if (el("middle").hidden) history.replaceState(null,"","#"+current.word);
}

async function init() {
  const response = await fetch("readings.json");
  if (!response.ok) throw Error();
  cases = (await response.json()).cases;
  match = await loadMatcher();
  for (const v of cases) {
    el("case").add(new Option(names[v.app]+" · "+v.word,v.word));
    el("target").add(new Option(v.word,v.word));
  }
  const [word,frame] = location.hash.slice(1).split("-");
  selectCase(word,frame ? Number(frame) : undefined);
  el("case").onchange = () => selectCase(el("case").value);
  el("target").onchange = () => checkPixels(current.sequence[index]);
  el("timeline").oninput = () => showFrame(Number(el("timeline").value));
  el("previous").onclick = () => showFrame(index-1);
  el("next").onclick = () => showFrame(index+1);
  el("reveal").onclick = () => {
    if (el("middle").hidden) openMiddle(index);
    else selectCase(current.word);
  };
  el("study").hidden = false; el("status").hidden = true;
}
init().catch(()=>{el("status").textContent="The recorded pictures could not be loaded.";});
