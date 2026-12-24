const byId = (id) => document.getElementById(id);
const loadImage = async (name) => {
  const image = new Image();
  image.src = 'frames/' + name;
  await image.decode();
  return image;
};
function raster(image) {
  const canvas = document.createElement('canvas');
  canvas.width = image.naturalWidth;
  canvas.height = image.naturalHeight;
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  ctx.drawImage(image, 0, 0);
  return ctx;
}
async function checkedPixels(ctx, width, height, expected) {
  const data = ctx.getImageData(0, 0, width, height).data;
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
  const actual = [...digest].map(v => v.toString(16).padStart(2, '0')).join('');
  if (actual !== expected) throw Error('The published pixels could not be verified.');
  return data;
}
export function unique(matches) {
  const indices = matches.flatMap((match, i) => match ? [i] : []);
  return indices.length === 1 ? indices[0] : null;
}
const data = await (await fetch('decisions.json')).json();
const apps = {'mousepad':'Mousepad', 'gnome-text-editor':'GNOME Text Editor'};
const cases = data.cases.filter(item => item.route === 'local');
let active = cases.find(c => c.word === location.hash.slice(1)) || cases[0];
let sequence = 0;
async function display() {
  const request = ++sequence;
  const pair = data.cases.filter(c => c.app === active.app && c.word === active.word);
  const record = pair.find(c => c.route === byId('route').value);
  byId('result').textContent = 'Checking the two reference images…';
  const current = await loadImage(record.image);
  const ctx = raster(current);
  await checkedPixels(ctx,current.width,current.height,record.pixel_sha256);
  const references = await Promise.all(record.before.map(async ref => {
    const image = await loadImage(ref.image);
    const [x,y,w,h] = ref.bounds;
    const expected = await checkedPixels(raster(image),w,h,ref.pixel_sha256);
    const actual = ctx.getImageData(x-record.query[0], y-record.query[1],w,h).data;
    return {image, same:expected.every((value, i) => value === actual[i])};
  }));
  if (request !== sequence) return;
  const winner = unique(references.map(r => r.same));
  byId('references').replaceChildren(...references.map(({image, same}, i) => {
    const box = document.createElement('div'), verdict = document.createElement('span');
    box.className = 'reference';
    image.alt = 'Earlier appearance of ' + record.before[i].word;
    verdict.textContent = same ? 'Pixels match' : 'Pixels changed';
    box.append(image, verdict);
    return box;
  }));
  const scene = byId('scene');
  scene.width = current.width*3;
  scene.height = current.height*3;
  const shown = scene.getContext('2d');
  shown.imageSmoothingEnabled = false;
  shown.drawImage(current, 0, 0, scene.width, scene.height);
  const [px,py] = record.point.map((v,i) => 3*(v-record.query[i]) + 1.5);
  shown.lineWidth = 2;
  shown.strokeStyle = '#9c300e';
  shown.beginPath(); shown.arc(px,py,9,0,Math.PI*2); shown.stroke();
  const result = winner === null ? 'No unique match' : record.before[winner].word;
  byId('result').textContent = result + ' · recorded landing (' + record.point.join(', ') + ')';
  const baseline = pair.find(r => r.route === 'native'), local = pair.find(r => r.route === 'local');
  const rows = [
    ['Round trips', r => r.exchanges],
    ['Image bytes sent', r => r.native_png_bytes_to_controller.toLocaleString('en-US')],
    ['Total bytes exchanged', r => (r.sender_wire_bytes + r.receiver_wire_bytes).toLocaleString('en-US')],
    ['Request to return', r => r.endpoint_ms.toFixed(1) + ' ms']
  ];
  byId('metrics').replaceChildren(...rows.map(([label, format]) => {
    const tr = document.createElement('tr');
    for (const value of [label, format(baseline), format(local)]) {
      const cell = document.createElement('td'); cell.textContent = value; tr.append(cell);
    }
    return tr;
  }));
  byId('frame').textContent = apps[record.app] + ' · decision frame ' + record.frame + ' · pointer confirmed on frame ' + record.landed + '. The circle marks the recorded destination.';
  for (const button of byId('choices').children) button.setAttribute('aria-pressed', String(button.value === record.word));
}
function refresh() { display().catch(error => { byId('result').textContent = error.message; }); }
for (const item of cases) {
  const button = document.createElement('button');
  button.type = 'button'; button.value = item.word;
  button.textContent = apps[item.app] + ' · ' + item.word;
  button.addEventListener('click', () => { active = item; history.replaceState(null,'','#'+item.word); refresh(); });
  byId('choices').append(button);
}
byId('route').addEventListener('change', refresh);
refresh();
