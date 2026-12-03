import { load, convert, detect, crack, pairsTried } from "./wrongkey.js";

const $ = (id) => document.getElementById(id);
let W = null;
let lastSrc = "en"; // the layout auto-detect settled on
const EXAMPLES = ["ghbdtn rfr ltkf", "руддщ цщкдв", "c2ktv", "Ghbdtn? rfr ltkf&", "יקךךם", "vjq gfhjkm"];

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

function render() {
  const text = $("in").value;
  let src = $("src").value, dst = $("dst").value, out = "", info = "";
  if (!text) { $("out").textContent = ""; $("info").textContent = ""; drawKeyboard(src === "auto" ? "en" : src, dst, ""); return; }
  if (src === "auto") {
    const best = detect(W, text);
    if (!best) { out = text; info = "No letters to work with."; }
    else if (best.unchanged) { out = text; info = `Looks fine as typed (${W.layouts[best.dst].name}).`; src = best.dst; dst = best.dst; }
    else {
      out = best.text; src = best.src; dst = best.dst;
      info = `Detected: typed on <b>${W.layouts[src].name}</b>, meant for <b>${W.layouts[dst].name}</b>.`;
      $("dst").value = dst;
    }
  } else {
    out = convert(W, text, src, dst);
  }
  $("out").textContent = out;
  $("info").innerHTML = info;
  lastSrc = src;
  drawKeyboard(src, dst, text);
}

function drawKeyboard(src, dst, text) {
  const S = W.layouts[src], D = W.layouts[dst];
  const used = new Set([...text]);
  const n = [...S.normal], dn = [...D.normal], sh = [...S.shift];
  const rows = [[0, 13], [13, 26], [26, 37], [37, 47]];
  const kbd = $("kbd");
  kbd.innerHTML = "";
  for (const [a, b] of rows) {
    const row = el("div", "row");
    for (let i = a; i < b; i++) {
      const k = el("div", "key" + (n[i] === dn[i] ? " same" : "") + (used.has(n[i]) || used.has(sh[i]) ? " hit" : ""));
      k.append(el("span", "m", dn[i]), el("span", "t", n[i]));
      k.title = `${S.name}: ${n[i]}  →  ${D.name}: ${dn[i]}`;
      row.append(k);
    }
    kbd.append(row);
  }
}

function runCrack() {
  const text = $("in").value;
  const box = $("crackout");
  box.innerHTML = "";
  if (!text.trim()) { box.append(el("p", "muted", "Type or paste something first.")); return; }
  const t0 = performance.now();
  const res = crack(W, text);
  const ms = performance.now() - t0;
  if (!res.length) { box.append(el("p", "muted", "No letters to work with.")); return; }
  const top = res.slice(0, 8), hi = top[0].score, lo = top[top.length - 1].score;
  const table = el("table");
  const head = el("tr");
  ["#", "Result", "Layouts", "Fit"].forEach((h) => head.append(el("th", null, h)));
  table.append(head);
  top.forEach((r, i) => {
    const tr = el("tr", i === 0 ? "best" : null);
    tr.append(el("td", null, String(i + 1)), el("td", "txt", r.text),
      el("td", null, r.unchanged ? `as typed (${W.layouts[r.dst].name})` : `${W.layouts[r.src].name} → ${W.layouts[r.dst].name}`));
    const bar = el("div", "barc"), fill = el("i");
    fill.style.width = (hi === lo ? 100 : 15 + 85 * (r.score - lo) / (hi - lo)) + "%";
    bar.append(fill);
    const td = el("td"); td.append(bar); tr.append(td);
    table.append(tr);
  });
  box.append(table);
  box.append(el("p", "stat", `Tried ${pairsTried(W, text)} layout pairs in ${ms.toFixed(1)} ms. Every possible key fits on one screen. That's why a layout swap hides text from a glance, but not from anyone who tries.`));
}

(async () => {
  W = load(await fetch("data.json").then((r) => r.json()));
  for (const id of W.order) {
    $("src").append(new Option(W.layouts[id].name, id));
    $("dst").append(new Option(W.layouts[id].name, id));
  }
  $("dst").value = "ru";
  for (const ex of EXAMPLES) {
    const b = el("button", null, ex);
    b.addEventListener("click", () => { $("in").value = ex; $("src").value = "auto"; render(); });
    $("examples").append(b);
  }
  $("in").addEventListener("input", render);
  $("src").addEventListener("change", render);
  $("dst").addEventListener("change", () => { if ($("src").value === "auto") $("src").value = lastSrc; render(); });
  $("swap").addEventListener("click", () => {
    const s = $("src").value === "auto" ? lastSrc : $("src").value;
    $("src").value = $("dst").value; $("dst").value = s;
    $("in").value = $("out").textContent || $("in").value;
    render();
  });
  $("copy").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText($("out").textContent); $("copy").textContent = "Copied"; }
    catch { $("copy").textContent = "Copy failed"; }
    setTimeout(() => ($("copy").textContent = "Copy"), 1200);
  });
  $("crack").addEventListener("click", runCrack);
  render();
})();
