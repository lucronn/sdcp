import {appendFileSync, existsSync, mkdirSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';

const dest = process.argv[2];
const frames = join(dest, 'viewer');
mkdirSync(frames);
const socket = new WebSocket('wss://vps398.pomelohost.com/desktop/video');
socket.binaryType = 'arraybuffer';
let previous = null;
let count = 0;
const limit = setTimeout(() => socket.close(), 60000);
socket.addEventListener('message', event => {
  if (typeof event.data === 'string') return;
  const bytes = Buffer.from(event.data);
  const size = bytes.readUInt32BE(0);
  if (size > 2048 || 4 + size >= bytes.length) throw Error('Invalid video packet');
  const meta = JSON.parse(bytes.subarray(4, 4 + size));
  const jpeg = bytes.subarray(4 + size);
  if (meta.v !== 1 || meta.type !== 'frame' || meta.encoding !== 'jpeg' || jpeg.readUInt16BE(0) !== 0xffd8) throw Error('Bad viewer frame');
  if (previous && (meta.run_id !== previous.run_id || meta.seq <= previous.seq || BigInt(meta.captured_ns) <= BigInt(previous.captured_ns))) throw Error('Video sequence changed');
  const file = String(count++).padStart(4, '0') + '.jpg';
  writeFileSync(join(frames, file), jpeg);
  appendFileSync(join(frames, 'frames.jsonl'), JSON.stringify({file, ...meta}) + '\n');
  if (count === 1) writeFileSync(join(dest, 'viewer-ready'), '1\n');
  previous = meta;
  if (existsSync(join(dest, 'viewer-done'))) socket.close();
});
socket.addEventListener('error', () => { console.error('Public viewer connection failed'); process.exitCode = 1; });
socket.addEventListener('close', () => {
  clearTimeout(limit);
  if (count < 2) process.exitCode = 1;
  console.log(count + ' public viewer frames');
});
