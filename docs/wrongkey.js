// Mirrors wrongkey/core.py exactly (tests/ checks they agree). `data` is the parsed data.json.

export const WORD_BONUS = 2.0, FOREIGN = -6.0, OTHER_PRIOR = -0.5, MARGIN = 0.3;
export const PRIOR = { en: 0, ru: 0, kk: 0 };
const r4 = (x) => Math.floor(x * 10000 + 0.5) / 10000;

export function load(data) {
  const layouts = Object.fromEntries(data.layouts.map((l) => [l.id, l]));
  const order = data.layouts.map((l) => l.id);
  const keymaps = {};
  for (const l of data.layouts) {
    const m = new Map();
    [[0, l.normal], [1, l.shift]].forEach(([shift, chars]) =>
      [...chars].forEach((ch, i) => { if (!m.has(ch)) m.set(ch, [i, shift]); }));
    keymaps[l.id] = m;
  }
  const letters = new Set([...Object.values(data.languages).map((v) => v.alphabet).join("")]);
  const models = {};
  for (const [k, lang] of Object.entries(data.languages)) {
    const counts = new Map(), totals = new Map();
    for (const w of lang.words) {
      const seq = ["^", ...w, "$"];
      for (let i = 0; i < seq.length - 1; i++) {
        const bg = seq[i] + seq[i + 1];
        counts.set(bg, (counts.get(bg) || 0) + 1);
        totals.set(seq[i], (totals.get(seq[i]) || 0) + 1);
      }
    }
    models[k] = { counts, totals, v: [...lang.alphabet].length + 1, alphabet: new Set([...lang.alphabet]), words: new Set(lang.words) };
  }
  return { data, layouts, order, keymaps, letters, models };
}

export function convert(W, text, src, dst) {
  if (!W.layouts[src] || !W.layouts[dst]) throw new Error("unknown layout: " + (W.layouts[src] ? dst : src));
  const m = W.keymaps[src], out = W.layouts[dst];
  const outN = [...out.normal], outS = [...out.shift];
  return [...text].map((ch) => { const hit = m.get(ch); return hit ? (hit[1] ? outS : outN)[hit[0]] : ch; }).join("");
}

export function wordsOf(W, text) {
  const words = []; let cur = "";
  for (const ch of text.toLowerCase()) {
    if (W.letters.has(ch)) cur += ch;
    else if (cur) { words.push(cur); cur = ""; }
  }
  if (cur) words.push(cur);
  return words;
}

export function score(W, text, lang) {
  const m = W.models[lang];
  let total = 0, n = 0;
  for (const w of wordsOf(W, text)) {
    const seq = ["^", ...w, "$"];
    for (let i = 0; i < seq.length - 1; i++)
      total += Math.log(((m.counts.get(seq[i] + seq[i + 1]) || 0) + 1) / ((m.totals.get(seq[i]) || 0) + m.v));
    const chars = [...w];
    for (const ch of chars) if (!m.alphabet.has(ch)) total += FOREIGN;
    if (m.words.has(w)) total += WORD_BONUS * chars.length;
    n += chars.length;
  }
  return n === 0 ? -99 : r4(total / n);
}

export function coverage(W, text, layout) {
  const letters = [...text].filter((ch) => W.letters.has(ch.toLowerCase()));
  if (!letters.length) return 0;
  const m = W.keymaps[layout];
  return letters.filter((ch) => m.has(ch)).length / letters.length;
}

export function crack(W, text, minCoverage = 0.8) {
  const out = [], seen = new Set();
  for (const src of W.order) {
    if (coverage(W, text, src) < minCoverage) continue;
    for (const dst of W.order) {
      const t = dst === src ? text : convert(W, text, src, dst);
      const lang = W.layouts[dst].lang;
      const key = t + "\u0000" + lang;
      if (seen.has(key)) continue;
      seen.add(key);
      const sc = score(W, t, lang) + (lang in PRIOR ? PRIOR[lang] : OTHER_PRIOR);
      out.push({ src: t === text ? dst : src, dst, text: t, score: r4(sc), unchanged: t === text });
    }
  }
  return out.sort((a, b) => b.score - a.score); // stable
}

export function detect(W, text) {
  const res = crack(W, text);
  if (!res.length) return null;
  const best = res[0];
  if (best.unchanged) return best;
  const asTyped = res.find((c) => c.unchanged);
  if (asTyped && best.score < asTyped.score + MARGIN) return asTyped;
  return best;
}

export function pairsTried(W, text) {
  return W.order.filter((s) => coverage(W, text, s) >= 0.8).length * W.order.length;
}
