import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { load, convert, score, detect, crack, pairsTried } from "../docs/wrongkey.js";

const ROOT = new URL("..", import.meta.url).pathname;
const DATA = JSON.parse(readFileSync(ROOT + "docs/data.json", "utf8"));
const CANON = JSON.parse(readFileSync(ROOT + "wrongkey/data.json", "utf8"));
const PAR = JSON.parse(readFileSync(ROOT + "tests/parity.json", "utf8"));
const W = load(DATA);
const TEXT = "Hello, World! 123 [test] Привет Сәлем ğüşİı ßäö é àç ΑΒΓ שלום";

test("docs/data.json matches the canonical wrongkey/data.json", () => assert.deepEqual(DATA, CANON));

test("conversion matches Python for every layout pair", () => {
  for (const [k, v] of Object.entries(PAR.convert)) {
    const [s, d] = k.split(">");
    assert.equal(convert(W, TEXT, s, d), v, k);
  }
});

test("language scores match Python", () => {
  for (const [k, v] of Object.entries(PAR.scores)) {
    const i = k.lastIndexOf("|");
    assert.equal(score(W, k.slice(0, i), k.slice(i + 1)), v, k);
  }
});

test("auto-detect matches Python", () => {
  for (const [t, src, dst, text] of PAR.detect) {
    const r = detect(W, t);
    assert.deepEqual(r ? [r.src, r.dst, r.text] : [null, null, null], [src, dst, text], t);
  }
});

test("crack ranking matches Python", () => {
  for (const [t, rows] of Object.entries(PAR.crack))
    assert.deepEqual(crack(W, t).slice(0, 6).map((r) => [r.src, r.dst, r.text, r.score]), rows, t);
});

test("everyday fixes", () => {
  assert.equal(detect(W, "ghbdtn").text, "привет");
  assert.equal(detect(W, "руддщ").text, "hello");
  assert.equal(detect(W, "c2ktv").text, "сәлем");
  assert.ok(detect(W, "hello world").unchanged);
  assert.equal(pairsTried(W, "ghbdtn"), W.order.length * W.order.filter((s) => /[a-z]/.test(W.layouts[s].normal.slice(13, 23))).length);
});
