const get = id => document.getElementById(id);
const state = get("state");
const slider = get("frame");
const play = get("play");
const elements = [play, get("back"), get("next"), slider];

async function fetchChecked(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error("Could not load " + path);
  return response;
}

async function start() {
  const camera = await (await fetchChecked("camera.json")).json();
  const {width, height, frames} = camera;
  const n = width * height;
  const rgb = new Uint8Array(3 * n);
  const marked = new Uint8Array(n);
  const full = get("picture").getContext("2d");
  const delta = get("changes").getContext("2d");
  const picture = full.createImageData(width, height);
  const overlay = delta.createImageData(width, height);
  const cache = new Map();
  let current = -1;
  let target = 0;
  let busy = false;
  let playing = false;
  let timer = 0;
  slider.max = frames.length - 1;

  function payload(index) {
    if (!cache.has(index)) {
      cache.set(index, (async () => {
        const response = await fetchChecked("updates/" + frames[index].frame + ".bin");
        const stream = response.body.pipeThrough(new DecompressionStream("deflate"));
        return new Uint8Array(await new Response(stream).arrayBuffer());
      })());
    }
    return cache.get(index);
  }

  let header;
  let blocks = [];
  const decoder = document.createElement("canvas");
  decoder.width = width;
  decoder.height = height;
  const source = decoder.getContext("2d", {willReadFrequently: true});
  async function digest(data) {
    const bytes = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
    return Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("");
  }

  async function apply(index) {
    const data = await payload(index);
    const view = new DataView(data.buffer, data.byteOffset, data.byteLength);
    const headSize = view.getUint32(0, true);
    const count = view.getUint32(4, true);
    const replacements = view.getUint32(8, true);
    const columns = Math.ceil(width / 16);
    if (count !== columns * Math.ceil(height / 16)) throw new Error("Invalid block grid");
    let pos = 12;
    if (headSize) {
      if (replacements !== count || pos + headSize > data.length) throw new Error("Incomplete keyframe");
      header = data.slice(pos, pos + headSize);
      pos += headSize;
      blocks = new Array(count);
    }
    marked.fill(0);
    let last = -1;
    for (let i = 0; i < replacements; i++) {
      const unit = view.getUint16(pos, true);
      const size = view.getUint32(pos + 2, true);
      pos += 6;
      if (unit <= last || unit >= count || !size || pos + size > data.length) throw new Error("Invalid photo block");
      blocks[unit] = data.subarray(pos, pos + size);
      pos += size;
      last = unit;
      const x = (unit % columns) * 16;
      const y = Math.floor(unit / columns) * 16;
      for (let row = Math.max(0, y - 1); row < Math.min(height, y + 17); row++) {
        marked.fill(1, row * width + Math.max(0, x - 1), row * width + Math.min(width, x + 17));
      }
    }
    if (pos !== data.length || !header) throw new Error("Unexpected update bytes");
    const length = blocks.reduce((sum, block) => sum + block.length + 2, header.length);
    const jpeg = new Uint8Array(length);
    jpeg.set(header);
    pos = header.length;
    for (let i = 0; i < blocks.length; i++) {
      const block = blocks[i];
      jpeg.set(block, pos);
      pos += block.length;
      jpeg[pos++] = 255;
      jpeg[pos++] = i === blocks.length - 1 ? 217 : 208 + i % 8;
    }
    if (await digest(jpeg) !== frames[index].canonical) throw new Error("JPEG block check failed");
    const bitmap = await createImageBitmap(new Blob([jpeg], {type: "image/jpeg"}), {colorSpaceConversion: "none"});
    source.drawImage(bitmap, 0, 0);
    bitmap.close();
    const decoded = source.getImageData(0, 0, width, height).data;
    let countMarked = 0;
    for (let i = 0; i < n; i++) {
      rgb[i*3] = decoded[i*4];
      rgb[i*3+1] = decoded[i*4+1];
      rgb[i*3+2] = decoded[i*4+2];
      countMarked += marked[i];
    }
    if (countMarked !== frames[index].marked) throw new Error("Refresh area check failed");
    if (await digest(rgb) !== frames[index].rgb) throw new Error("Original RGB check failed");
    current = index;
  }

  function draw() {
    for (let i = 0; i < n; i++) {
      const at = 4 * i;
      picture.data[at] = rgb[3*i];
      picture.data[at+1] = rgb[3*i+1];
      picture.data[at+2] = rgb[3*i+2];
      picture.data[at+3] = overlay.data[at+3] = 255;
      overlay.data[at] = marked[i] ? rgb[3*i] : 19;
      overlay.data[at+1] = marked[i] ? rgb[3*i+1] : 27;
      overlay.data[at+2] = marked[i] ? rgb[3*i+2] : 32;
    }
    full.putImageData(picture, 0, 0);
    delta.putImageData(overlay, 0, 0);
    const record = frames[current];
    slider.value = current;
    state.dataset.frame = record.frame;
    state.textContent = (record.frame / camera.hz).toFixed(2) + " s   ·   " +
      record.control + "   ·   " + (100 - 100 * record.marked / n).toFixed(1) +
      "% reused   ·   Original RGB verified";
    get("back").disabled = current === 0;
    get("next").disabled = current === frames.length - 1;
  }

  function stop() {
    playing = false;
    clearTimeout(timer);
    play.textContent = "Play";
  }

  async function seek(index) {
    target = Math.max(0, Math.min(frames.length - 1, index));
    if (busy) return;
    busy = true;
    try {
      while (target !== current) {
        await apply(current < 0 || target < current ? 0 : current + 1);
      }
      draw();
      if (playing && current < frames.length - 1) {
        timer = setTimeout(() => seek(current + 1), 1000 / camera.hz);
      } else {
        stop();
      }
    } catch (error) {
      stop();
      elements.forEach(el => { el.disabled = true; });
      state.textContent = error.message;
    } finally {
      busy = false;
    }
  }

  slider.addEventListener("input", () => { stop(); seek(Number(slider.value)); });
  get("back").onclick = () => { stop(); seek(current - 1); };
  get("next").onclick = () => { stop(); seek(current + 1); };
  play.onclick = () => {
    if (playing) { stop(); return; }
    playing = true;
    play.textContent = "Pause";
    seek(current === frames.length - 1 ? 0 : current + 1);
  };
  const mb = count => (count / 1000000).toFixed(2) + " MB";
  get("size").textContent = "41 original JPEGs totaled " + mb(camera.original_bytes) +
    ". This replay’s opening picture and 40 updates total " + mb(camera.update_bytes) + ".";
  const initial = Number(location.hash.replace("#frame-", ""));
  const index = frames.findIndex(r => r.frame === initial);
  await seek(index >= 0 ? index : 6);
}

start().catch(error => { state.textContent = error.message; });
