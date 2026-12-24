// Run the Linux reader's C matcher on the native, opaque pixels of a selected field.
export async function loadMatcher(base = new URL("./", import.meta.url)) {
  const response = await fetch(new URL("reading.wasm", base));
  if (!response.ok) throw new Error("The desktop matcher is unavailable.");
  const {instance} = await WebAssembly.instantiate(await response.arrayBuffer(), {});
  const machine = instance.exports;
  machine._initialize();
  const fieldAt = machine.field_pixels(), patternAt = machine.word_pattern();
  const fields = new Map(), patterns = new Map();

  async function readField(recording, shot) {
    const file = await fetch(new URL("frames/"+shot.image+".png",base));
    if (!file.ok) throw new Error("The camera picture is unavailable.");
    const image = await createImageBitmap(await file.blob(), {colorSpaceConversion:"none"});
    try {
      const [x,y,w,h] = recording.field;
      if (![x,y,w,h].every(Number.isInteger) || x<0 || y<0 || w<1 || h<1 || w*h>4096 ||
          x+w>image.width || y+h>image.height) throw new Error("Invalid selected field.");
      const canvas = new OffscreenCanvas(w,h);
      const ctx = canvas.getContext("2d",{willReadFrequently:true});
      ctx.drawImage(image,x,y,w,h,0,0,w,h);
      const pixels = ctx.getImageData(0,0,w,h).data;
      const digest = new Uint8Array(await crypto.subtle.digest("SHA-256",pixels));
      const hex = Array.from(digest,b=>b.toString(16).padStart(2,"0")).join("");
      if (hex !== shot.field_sha256) throw new Error("The decoded pixels differ from the camera record.");
      return pixels;
    } finally {
      image.close();
    }
  }

  return async function match(recording, shot, target) {
    const key = shot.image+"/"+recording.field.join(",");
    if (!fields.has(key)) fields.set(key,readField(recording,shot));
    let pixels;
    try { pixels = await fields.get(key); }
    catch (err) { fields.delete(key); throw err; }
    if (!patterns.has(target.labels)) {
      patterns.set(target.labels,Uint8Array.from(atob(target.labels),c=>c.charCodeAt(0)));
    }
    const labels = patterns.get(target.labels);
    const [sw,sh] = target.pattern_size;
    if (![sw,sh].every(Number.isInteger) || sw<1 || sh<1 || labels.length!==sw*sh || labels.length>4096)
      throw new Error("Invalid enrolled letter shapes.");
    const memory = new Uint8Array(machine.memory.buffer);
    memory.set(pixels,fieldAt);
    memory.set(labels,patternAt);
    return machine.match_word(recording.field[2],recording.field[3],sw,sh) === 1;
  };
}
