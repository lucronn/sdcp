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
  const params = new URL(location.href).searchParams;
  const selectedGame = params.get("game");
  const game = ["columns", "paddle"].includes(selectedGame) ? selectedGame : "river";
  get("game").value = game;
  const directory = game === "river" ? "" : game + "/";
  const camera = await (await fetchChecked(directory + "camera.json?v=3")).json();
  const {width, height, frames} = camera;
  const n = width * height;
  const rgb = new Uint8Array(3 * n);
  const marked = new Uint8Array(n);
  for (const canvas of [get("picture"), get("changes")]) {
    canvas.width = width;
    canvas.height = height;
  }
  const full = get("picture").getContext("2d");
  const delta = get("changes").getContext("2d");
  const picture = full.createImageData(width, height);
  const overlay = delta.createImageData(width, height);
  const cache = new Map();
  const wholePicture = new URL(location.href).searchParams.get("decode") === "full";
  get("decode").value = wholePicture ? "full" : "changed";
  let current = -1;
  let target = 0;
  let busy = false;
  let playing = false;
  let timer = 0;
  slider.max = frames.length - 1;

  function payload(index) {
    if (!cache.has(index)) {
      cache.set(index, (async () => {
        const record = frames[index];
        const response = await fetchChecked(directory + "updates/" + record.frame + ".bin?v=" + record.wire_sha256.slice(0, 16));
        const bytes = new Uint8Array(await response.arrayBuffer());
        if (bytes.length !== frames[index].bytes || await digest(bytes) !== frames[index].wire_sha256) {
          throw new Error("Update payload check failed");
        }
        const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
        return new Uint8Array(await new Response(stream).arrayBuffer());
      })());
    }
    return cache.get(index);
  }

  let header;
  let heightField;
  let blocks = [];
  let decodedRows = 0;
  let decodeMs = 0;
  const decoder = document.createElement("canvas");
  decoder.width = width;
  decoder.height = height;
  const source = decoder.getContext("2d", {willReadFrequently: true});
  async function digest(data) {
    const bytes = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
    return Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("");
  }

  function startOfFrame(bytes) {
    for (let pos = 2; pos + 9 < bytes.length && bytes[pos] === 255;) {
      if (bytes[pos + 1] === 192) return pos + 5;
      const length = 256 * bytes[pos + 2] + bytes[pos + 3];
      if (length < 2) break;
      pos += 2 + length;
    }
    throw new Error("Unsupported camera header");
  }

  function assemble(rows, columns, selectedHeight) {
    let length = header.length;
    for (const row of rows) {
      for (let col = 0; col < columns; col++) length += blocks[row * columns + col].length + 2;
    }
    const jpeg = new Uint8Array(length);
    jpeg.set(header);
    new DataView(jpeg.buffer).setUint16(heightField, selectedHeight);
    let pos = header.length;
    let ordinal = 0;
    for (const row of rows) {
      for (let col = 0; col < columns; col++) {
        const block = blocks[row * columns + col];
        jpeg.set(block, pos);
        pos += block.length;
        jpeg[pos++] = 255;
        jpeg[pos++] = ++ordinal === rows.length * columns ? 217 : 208 + (ordinal - 1) % 8;
      }
    }
    return jpeg;
  }

  async function apply(index) {
    const record = frames[index];
    if (record.repeat_previous) {
      const previous = frames[index - 1];
      if (!previous || current !== index - 1 || record.bytes || record.marked ||
          record.jpeg !== previous.jpeg || record.rgb !== previous.rgb || record.canonical !== previous.canonical) {
        throw new Error("Repeated picture check failed");
      }
      marked.fill(0);
      decodedRows = 0;
      decodeMs = 0;
      current = index;
      return;
    }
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
      heightField = startOfFrame(header);
      pos += headSize;
      blocks = new Array(count);
    }
    marked.fill(0);
    const selected = new Uint8Array(Math.ceil(height / 16));
    if (wholePicture || headSize) selected.fill(1);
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
      // A 4:2:0 chroma sample can influence pixels in an adjacent row.
      const blockRow = Math.floor(unit / columns);
      selected.fill(1, Math.max(0, blockRow - 1), Math.min(selected.length, blockRow + 2));
      for (let row = Math.max(0, y - 1); row < Math.min(height, y + 17); row++) {
        marked.fill(1, row * width + Math.max(0, x - 1), row * width + Math.min(width, x + 17));
      }
    }
    if (pos !== data.length || !header) throw new Error("Unexpected update bytes");
    const rows = Array.from(selected.keys()).filter(row => selected[row]);
    decodedRows = rows.reduce((sum, row) => sum + Math.min(16, height - 16 * row), 0);
    const started = performance.now();
    if (decodedRows) {
      const jpeg = assemble(rows, columns, decodedRows);
      const bitmap = await createImageBitmap(new Blob([jpeg], {type: "image/jpeg"}), {colorSpaceConversion: "none"});
      if (bitmap.height !== decodedRows || bitmap.width !== width) throw new Error("Decoded size check failed");
      source.drawImage(bitmap, 0, 0);
      bitmap.close();
      const decoded = source.getImageData(0, 0, width, decodedRows).data;
      let offset = 0;
      for (const row of rows) {
        const from = row * 16 * width;
        const end = Math.min(n, from + 16 * width);
        for (let i = from; i < end; i++, offset += 4) {
          if (!wholePicture && !marked[i]) continue;
          rgb[i*3] = decoded[offset];
          rgb[i*3+1] = decoded[offset+1];
          rgb[i*3+2] = decoded[offset+2];
        }
      }
    }
    decodeMs = performance.now() - started;
    if (marked.reduce((a, b) => a + b, 0) !== frames[index].marked) throw new Error("Refresh area check failed");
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
    state.dataset.rows = decodedRows;
    state.dataset.decodeMs = decodeMs;
    state.textContent = (record.frame / camera.hz).toFixed(2) + " s   ·   " +
      record.control + "   ·   " + (100 - 100 * record.marked / n).toFixed(1) +
      "% reused   ·   " + decodedRows + "/" + height + " rows decoded   ·   Original RGB verified";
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
  get("decode").onchange = () => {
    const url = new URL(location.href);
    url.searchParams.set("decode", get("decode").value);
    if (current >= 0) url.hash = "frame-" + frames[current].frame;
    location.href = url;
  };
  get("game").onchange = () => {
    const url = new URL(location.href);
    url.searchParams.set("game", get("game").value);
    url.hash = "";
    location.href = url;
  };
  get("back").onclick = () => { stop(); seek(current - 1); };
  get("next").onclick = () => { stop(); seek(current + 1); };
  play.onclick = () => {
    if (playing) { stop(); return; }
    playing = true;
    play.textContent = "Pause";
    seek(current === frames.length - 1 ? 0 : current + 1);
  };
  const size = count => count >= 1000000 ? (count / 1000000).toFixed(2) + " MB" : (count / 1000).toFixed(1) + " kB";
  let sizes = frames.length + " original JPEGs totaled " + size(camera.original_bytes) +
    ". This replay’s opening picture and " + (frames.length - 1) + " updates total " + size(camera.update_bytes) + ".";
  if (camera.distinct_jpegs === 1) sizes = "All " + frames.length + " original pictures were identical. Your browser fetches one " + size(camera.update_bytes) + " opening picture. Keeping one original JPEG costs " + size(camera.distinct_jpeg_bytes) + ".";
  get("size").textContent = sizes;
  const initial = Number(location.hash.replace("#frame-", ""));
  const index = frames.findIndex(r => r.frame === initial);
  await seek(index >= 0 ? index : 6);
}

start().catch(error => { state.textContent = error.message; });
