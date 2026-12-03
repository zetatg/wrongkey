import io
import json
import sys
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wrongkey import core  # noqa: E402
from wrongkey.__main__ import main  # noqa: E402


class Data(unittest.TestCase):
    def test_layouts_are_complete(self):
        self.assertEqual(len(core.DATA["keys"]), 47)
        ids = [l["id"] for l in core.DATA["layouts"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 13)
        for l in core.DATA["layouts"]:
            self.assertEqual(len(l["normal"]), 47, l["id"])
            self.assertEqual(len(l["shift"]), 47, l["id"])
            self.assertIn(l["lang"], core.LANGS)

    def test_letters_are_unique_per_layout(self):
        # every letter key must be reversible, or conversion would be ambiguous
        for l in core.DATA["layouts"]:
            alpha = set(core.LANGS[l["lang"]]["alphabet"])
            letters = [ch for ch in l["normal"] if ch in alpha]
            self.assertEqual(len(letters), len(set(letters)), l["id"])

    def test_words_use_their_alphabet(self):
        for code, lang in core.LANGS.items():
            alpha = set(lang["alphabet"])
            for w in lang["words"]:
                self.assertTrue(set(w) <= alpha, f"{code}: {w}")

    def test_docs_copy_identical(self):
        self.assertEqual((ROOT / "docs/data.json").read_bytes(), (ROOT / "wrongkey/data.json").read_bytes())


class Convert(unittest.TestCase):
    def test_known(self):
        self.assertEqual(core.convert("ghbdtn rfr ltkf", "en", "ru"), "привет как дела")
        self.assertEqual(core.convert("руддщ цщкдв", "ru", "en"), "hello world")
        self.assertEqual(core.convert("сәлем", "kk", "en"), "c2ktv")
        self.assertEqual(core.convert("Привет, как дела?", "ru", "en"), "Ghbdtn? rfr ltkf&")
        self.assertEqual(core.convert("hello", "en", "he"), "יקךךם")
        self.assertEqual(core.convert("geia", "en", "el"), "γεια")
        self.assertEqual(core.convert("zug", "de", "en"), "yug")        # QWERTZ swaps y/z
        self.assertEqual(core.convert("azerty", "fr", "en"), "qwerty")  # AZERTY
        self.assertEqual(core.convert("ı", "tr", "en"), "i")            # Turkish dotless i
        self.assertEqual(core.convert("hello", "en", "dvorak"), "d.nnr")

    def test_round_trip_letters(self):
        for s in core.ORDER:
            for d in core.ORDER:
                txt = core.LAYOUTS[s]["normal"][13:23] + core.LAYOUTS[s]["shift"][26:35]
                self.assertEqual(core.convert(core.convert(txt, s, d), d, s), txt, f"{s}<->{d}")

    def test_passes_through_unknown(self):
        self.assertEqual(core.convert("a b\n😀", "en", "ru"), "ф и\n😀")

    def test_unknown_layout(self):
        with self.assertRaises(KeyError):
            core.convert("x", "en", "klingon")


class Detect(unittest.TestCase):
    CASES = [
        ("ghbdtn rfr ltkf", "en", "ru", "привет как дела"),
        ("Ghbdtn? rfr ltkf&", "en", "ru", "Привет, как дела?"),
        ("руддщ цщкдв", "ru", "en", "hello world"),
        ("c2ktv", "en", "kk", "сәлем"),
        ("vtrntg", "en", "kk", "мектеп"),
        ("Ghbdsn", "en", "uk", "Привіт"),
        ("יקךךם", "he", "en", "hello"),
        ("vjq gfhjkm", "en", "ru", "мой пароль"),
    ]

    def test_fixes(self):
        for text, src, dst, want in self.CASES:
            r = core.detect(text)
            self.assertEqual((r.src, r.dst, r.text), (src, dst, want), text)

    def test_leaves_good_text_alone(self):
        for t in ("hello world", "привет", "сәлем", "Hallo Welt", "ok"):
            self.assertTrue(core.detect(t).unchanged, t)

    def test_no_letters(self):
        self.assertIsNone(core.detect("123 !!!"))

    def test_crack_contains_answer_first(self):
        res = core.crack("ckjdj")
        self.assertEqual(res[0].text, "слово")
        self.assertEqual(len({(r.text, core.LAYOUTS[r.dst]["lang"]) for r in res}), len(res))  # deduped


class Cli(unittest.TestCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_auto(self):
        self.assertEqual(self.run_cli("ghbdtn")[1].strip(), "привет")

    def test_explicit(self):
        self.assertEqual(self.run_cli("-f", "ru", "-t", "en", "руддщ")[1].strip(), "hello")

    def test_half_explicit_is_error(self):
        code, _, err = self.run_cli("-f", "ru", "x")
        self.assertEqual(code, 2)
        self.assertIn("both", err)

    def test_json(self):
        d = json.loads(self.run_cli("c2ktv", "--json")[1])
        self.assertEqual(d, {"from": "en", "to": "kk", "text": "сәлем", "changed": True})

    def test_crack(self):
        code, out, _ = self.run_cli("--crack", "vjq gfhjkm", "-n", "3")
        self.assertIn("мой пароль", out)
        self.assertIn("layout pairs", out)

    def test_layouts(self):
        out = self.run_cli("--layouts")[1]
        for lid in ("en", "ru", "kk", "he", "dvorak"):
            self.assertIn(lid, out)


if __name__ == "__main__":
    unittest.main()
