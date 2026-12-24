const byId = id => document.getElementById(id);

async function openRecording() {
  const response = await fetch("example.json");
  if (!response.ok) throw new Error("Recording unavailable.");
  const data = await response.json();
  const {frames, old, new: edges} = data;
  const first = frames[0];
  const slider = byId("scrub");
  byId("original").src = first.image;
  byId("first").textContent = first.frame;
  byId("old-count").textContent = `${old.length/2} return`;
  byId("new-count").textContent = `${edges.length/2} returns`;
  byId("old-frames").textContent = `Frames ${old.join(" → ")}. The watch ended here.`;
  byId("new-frames").textContent = `Frames ${edges.slice(0,2).join(" → ")} and ${edges.slice(2).join(" → ")}.`;
  byId("wire").textContent = `The guest compared the pixels locally. Its revised reply was ${data.receipt_bytes} bytes and contained ${data.image_bytes} image bytes. The pictures above come from the independent recording.`;
  slider.max = frames.length-1;

  function show(index) {
    const frame = frames[index];
    slider.value = index;
    slider.setAttribute("aria-valuetext", `Frame ${frame.frame}, ${frame.ms} milliseconds`);
    byId("current").src = frame.image;
    byId("number").textContent = frame.frame;
    byId("clock").textContent = `${frame.ms} ms`;
    byId("match").textContent = frame.image === first.image
      ? `All ${data.width*data.height} selected pixels match the first frame.`
      : "The selected pixels differ from the first frame.";
  }
  slider.addEventListener("input", () => show(Number(slider.value)));
  const jumps = {first: edges[0], second: edges[2], last: frames.at(-1).frame};
  document.querySelectorAll("[data-show]").forEach(button => {
    button.addEventListener("click", () => show(frames.findIndex(f => f.frame === jumps[button.dataset.show])));
  });
  show(frames.length-1);
}

openRecording().catch(() => {
  byId("match").textContent = "The recording could not be loaded. Reload the page to try again.";
});
