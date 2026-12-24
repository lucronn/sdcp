"use strict";

async function start() {
  const response = await fetch("regions.json");
  if (!response.ok) throw new Error("The measured regions could not be loaded.");
  const data = await response.json();
  const mask = new Image();
  mask.src = "mask.png";
  await mask.decode();
  const [width, height] = data.small;
  const names = ["Title fragment", "Upper-left pad", "Upper-right pad", "Lower-left pad", "Lower-right pad"];
  const controls = [...document.querySelectorAll("#controls button")];
  let mode = "previous";
  let index = 0;
  const regions = data.regions.map((region, i) => {
    const [l, t, r, b] = region.box;
    const button = document.createElement("button");
    button.className = "region";
    button.setAttribute("aria-label", names[i]);
    Object.assign(button.style, {left: l/width*100+"%", top: t/height*100+"%",
      width: (r-l)/width*100+"%", height: (b-t)/height*100+"%"});
    button.addEventListener("click", () => {index = i; render();});
    document.querySelector("#regions").append(button);
    const center = [Math.floor((l+r-1)/2), Math.floor((t+b-1)/2)];
    const accepted = data.accepted.some(([x,y]) => x === center[0] && y === center[1]);
    return {button, accepted};
  });

  function render() {
    controls.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.mode===mode)));
    regions.forEach(({button, accepted}, i) => {
      button.setAttribute("aria-pressed", String(i===index));
      button.dataset.rejected = String(mode==="trial" && !accepted);
    });
    document.querySelector("#answer").textContent = mode==="previous" ?
      "Five candidate boxes. The player waits for a four-pad board." :
      "Four painted pads. The player can read the start button.";
    const selected = data.regions[index];
    document.querySelector("#name").textContent = names[index];
    document.querySelector("#fill").textContent = selected.foreground+" / "+selected.full_area+" pixels";
    document.querySelector("#connected").textContent = selected.center_connected+" pixels";
    document.querySelector("#decision").textContent = mode==="previous" ?
      "The old reader included this box based on its dimensions." :
      regions[index].accepted ? "The center connects to a majority of the box and reaches all four sides." :
      "The sampled center is background. The new reader discards this box.";
    const canvas = document.querySelector("#mask");
    const ctx = canvas.getContext("2d");
    const [l,t,r,b] = selected.box;
    const w = r-l, h = b-t;
    const scale = Math.min(canvas.width/w, canvas.height/h);
    const ox = (canvas.width-w*scale)/2, oy = (canvas.height-h*scale)/2;
    ctx.fillStyle = "#102a3b";
    ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(mask,l,t,w,h,ox,oy,w*scale,h*scale);
    const x=ox+(Math.floor((w-1)/2)+.5)*scale, y=oy+(Math.floor((h-1)/2)+.5)*scale;
    ctx.strokeStyle = "#f28c32";
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(x-5,y); ctx.lineTo(x+5,y); ctx.moveTo(x,y-5); ctx.lineTo(x,y+5); ctx.stroke();
  }
  controls.forEach(button => button.addEventListener("click", () => {mode=button.dataset.mode; render();}));
  render();
}

start().catch(() => {
  document.querySelector("#answer").textContent = "The recorded pixel measurements could not be loaded. Reload to try again.";
});
