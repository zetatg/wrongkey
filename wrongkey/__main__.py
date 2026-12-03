"""wrongkey — fix text typed on the wrong keyboard layout, or see why layout "ciphers" break.

  wrongkey ghbdtn                     auto-detect and fix  ->  привет
  wrongkey -f ru -t en руддщ          explicit layouts     ->  hello
  wrongkey --crack "vjq gfhjkm"       try every layout pair, ranked
  wrongkey --layouts                  list supported layouts
  echo ghbdtn | wrongkey              reads stdin too
"""
import argparse
import json
import sys

from . import __version__
from . import core


def c(text, code):
    return text if not sys.stdout.isatty() else f"\033[{code}m{text}\033[0m"


def name(lid):
    return core.LAYOUTS[lid]["name"]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wrongkey", description="Fix text typed on the wrong keyboard layout.")
    ap.add_argument("text", nargs="*", help="text to fix (or pipe it on stdin)")
    ap.add_argument("-f", "--from", dest="src", choices=core.ORDER, help="layout it was typed on")
    ap.add_argument("-t", "--to", dest="dst", choices=core.ORDER, help="layout it was meant for")
    ap.add_argument("--crack", action="store_true", help="brute-force every layout pair and rank them")
    ap.add_argument("-n", type=int, default=8, help="how many results --crack shows (default 8)")
    ap.add_argument("--layouts", action="store_true", help="list supported layouts")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)

    if a.layouts:
        for lid in core.ORDER:
            print(f"  {lid:8} {name(lid)}")
        return 0

    text = " ".join(a.text) if a.text else ("" if sys.stdin.isatty() else sys.stdin.read().rstrip("\n"))
    if not text:
        ap.print_help()
        return 0

    if a.src or a.dst:
        if not (a.src and a.dst):
            print("wrongkey: give both --from and --to (or neither, to auto-detect)", file=sys.stderr)
            return 2
        out = core.convert(text, a.src, a.dst)
        print(json.dumps({"from": a.src, "to": a.dst, "text": out}, ensure_ascii=False) if a.json else out)
        return 0

    if a.crack:
        res, pairs, ms = core.timed_crack(text)
        if a.json:
            print(json.dumps({"pairs_tried": pairs, "ms": round(ms, 2),
                              "results": [vars(r) for r in res[:a.n]]}, ensure_ascii=False, indent=2))
            return 0
        print(f"Tried {pairs} layout pairs in {ms:.1f} ms. Best guesses:\n")
        for i, r in enumerate(res[:a.n]):
            how = f"as typed ({name(r.dst)})" if r.unchanged else f"{name(r.src)} -> {name(r.dst)}"
            line = f"  {i + 1:>2}. {r.score:8.3f}  {r.text}   [{how}]"
            print(c(line, "1;33") if i == 0 else line)
        print("\nA keyboard-layout swap is a substitution cipher with a tiny key space —"
              "\nevery possible key fits in the list above. It hides text from a glance, not from anyone trying.")
        return 0

    best = core.detect(text)
    if best is None:
        print("wrongkey: no letters to work with", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps({"from": best.src, "to": best.dst, "text": best.text,
                          "changed": not best.unchanged}, ensure_ascii=False))
        return 0
    print(best.text)
    if not best.unchanged and sys.stderr.isatty():
        print(c(f"  (typed on {name(best.src)}, meant for {name(best.dst)})", "2"), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
