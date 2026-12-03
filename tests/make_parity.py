"""Regenerate tests/parity.json from the Python implementation (run after changing logic)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from wrongkey import core  # noqa: E402

SAMPLES = ["ghbdtn rfr ltkf", "руддщ цщкдв", "c2ktv", "hello world", "יקךךם", "Ghbdtn? rfr ltkf&",
           "ckfdf", "Ghbdsn", "dtkbrbq", "Hallo Welt", "geia sas", "vjq gfhjkm 123", "ok", "Ыфдуь",
           "ΗΕΛΛΟ", "Straße", "ışık", "сәлем", "!!!", ""]
TEXT = "Hello, World! 123 [test] Привет Сәлем ğüşİı ßäö é àç ΑΒΓ שלום"
out = {
    "convert": {f"{s}>{d}": core.convert(TEXT, s, d) for s in core.ORDER for d in core.ORDER},
    "scores": {f"{t}|{lang}": core.score(t, lang) for t in SAMPLES for lang in core.LANGS},
    "detect": [None if (r := core.detect(t)) is None else [t, r.src, r.dst, r.text] for t in SAMPLES],
    "crack": {t: [[r.src, r.dst, r.text, r.score] for r in core.crack(t)[:6]] for t in SAMPLES},
}
for i, t in enumerate(SAMPLES):
    if out["detect"][i] is None:
        out["detect"][i] = [t, None, None, None]
(ROOT / "tests" / "parity.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote tests/parity.json")
