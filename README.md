# wrongkey

Typed `ghbdtn` when you meant **привет**? wrongkey works out which keyboard layouts got mixed
up and fixes the text. It also shows why swapping layouts is a weak way to hide text.

**Live page:** https://zetatg.github.io/wrongkey/ (runs in your browser)

![wrongkey fixing text typed on the wrong layout, with the key-by-key keyboard and the crack table](docs/screenshot.png)

## What it does

- **Fix:** paste text typed on the wrong layout. Auto-detect finds both the layout it was
  typed on and the one it was meant for, so the fix works in either direction (EN→RU, RU→EN,
  KZ→EN and so on). You can also pick both layouts yourself.
- **See it:** an on-screen keyboard shows, key by key, what you typed and what you meant.
- **Crack it:** tries every layout pair and ranks the results by how much they read like a
  real language.

## Supported layouts

| id | layout | id | layout |
|---|---|---|---|
| `en` | English (US QWERTY) | `fr` | French (AZERTY) |
| `ru` | Russian (ЙЦУКЕН) | `es` | Spanish |
| `kk` | Kazakh | `tr` | Turkish (Q) |
| `uk` | Ukrainian | `el` | Greek |
| `be` | Belarusian | `he` | Hebrew |
| `de` | German (QWERTZ) | `dvorak` | English (Dvorak) |
| | | `colemak` | English (Colemak) |

These are the standard Windows layouts. Mac variants move a few symbols around. Chinese,
Japanese and Korean are typed through input-method editors rather than a fixed letter on each
key, so they can't be swapped this way. Arabic is left out because some of its keys type two
letters.

## Command line

```
$ wrongkey ghbdtn rfr ltkf
привет как дела
  (typed on English (US QWERTY), meant for Russian (ЙЦУКЕН))

$ wrongkey -f ru -t en руддщ цщкдв
hello world

$ wrongkey --crack "vjq gfhjkm"
Tried 91 layout pairs in 0.9 ms. Best guesses:

   1.   -1.095  мой пароль   [English (US QWERTY) -> Russian (ЙЦУКЕН)]
   2.   -2.525  мой пароль   [English (US QWERTY) -> Ukrainian]
   3.   -3.895  моф паролж   [French (AZERTY) -> Russian (ЙЦУКЕН)]
   ...
```

```
pip install .              # or: python -m wrongkey ...
wrongkey --layouts         # list layout ids
echo c2ktv | wrongkey      # reads stdin -> сәлем
wrongkey ghbdtn --json
```

## How it works

A layout is 47 physical keys, each with a normal and a shifted character. To convert from
layout A to layout B, wrongkey finds the key that produced each character on A and outputs
what that same key produces on B. Characters that aren't on A (spaces, emoji) pass through
unchanged.

To guess the right pair, wrongkey:

1. Keeps only the layouts that could have typed the input, i.e. those that contain at least
   80% of its letters.
2. Converts the input into every other layout.
3. Scores each result with a small letter-pair model for its language, plus a bonus for
   common words.

A fix is only suggested if it clearly beats the text as typed, so normal text is left
alone. Ties go to English, Russian and Kazakh first.

## Why it's not encryption

Swapping layouts is a **substitution cipher**: every letter is always replaced by the same
other letter. Its "key" is just a choice of two layouts, and with 13 layouts there are only
169 pairs. A computer tries them all in about a millisecond and picks the one that reads like
a language. Even without knowing the layouts, letter-frequency analysis breaks any simple
substitution cipher. It hides text from a quick glance, not from anyone who looks closely.
Real encryption (AES, for example) has a key space of 2¹²⁸ and leaves no letter patterns behind.

## Code

```
wrongkey/data.json     layouts (47 keys × normal/shift) and per-language word lists, the one source of truth
wrongkey/core.py       convert, score, detect, crack
wrongkey/__main__.py   the CLI
docs/                  the web page; wrongkey.js mirrors core.py, data.json is copied from above
tests/                 Python + Node tests, incl. a Python↔JS parity check (make_parity.py regenerates it)
```

```
python -m unittest discover -s tests -v
node --test "tests/*.test.mjs"
```

## License

MIT
