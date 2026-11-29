# Krubit Glyph Voice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give every Krubit Discord embed and membership post a fixed Wingdings-glyph "voice line" headline, with no translation anywhere, while every operational fact stays plain text.

**Architecture:** A pure `krubit.voice` package (encoder + fixed templates) with no Discord import. The Discord renderers (`krubit/discord/cards.py`, `live_signals.py`, `membership_announcements.py`) call `voice_line(key)` and put the result in the embed author line, or as the first line of plain content. HTTP and JSON contracts never touch `krubit.voice`.

**Tech Stack:** Python 3.13, discord.py 2.7.1, pytest + pytest-asyncio, ruff, pyright strict, `uv`.

**Spec:** `docs/superpowers/specs/2026-11-28-krubit-glyph-voice-design.md`

## Global Constraints

- Python `>=3.13,<3.14`; no new dependencies.
- Run everything through `uv run` (`uv run pytest`, `uv run ruff check`, `uv run pyright`).
- `pyright` strict must stay at 0 errors; `ruff` line length 100.
- No spoilers and no translation text anywhere (no `||`, no "translation" field).
- Voice lines carry no data: no names, IDs, digits, `#`, `<@`, URLs.
- Do not change: titles, descriptions, fields, footers, buttons, URLs, `allowed_mentions`,
  `render_live_content`, creator content cards, ephemeral error strings, anything under
  `krubit/web/` or `krubit/contracts/`.
- Each glyph is followed by U+FE0E. Encoded voice lines must be ≤ 256 characters.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

---

### Task 1: Glyph encoder and the voice-package boundary

**Files:**
- Create: `src/krubit/voice/__init__.py`
- Create: `src/krubit/voice/glyphs.py`
- Test: `tests/test_voice_glyphs.py`

**Interfaces:**
- Produces: `krubit.voice.glyphs.encode(text: str) -> str`, `decode(text: str) -> str`,
  `GLYPHS: Mapping[str, str]` (ASCII char → bare glyph, no selector), `TEXT_SELECTOR = "︎"`.

- [ ] **Step 1: Write the failing tests**

`tests/test_voice_glyphs.py`:

```python
from __future__ import annotations

import ast
from pathlib import Path

from krubit.voice.glyphs import GLYPHS, TEXT_SELECTOR, decode, encode

PRINTABLE = "".join(chr(code) for code in range(0x21, 0x7F))
SRC = Path(__file__).resolve().parents[1] / "src" / "krubit"


def test_table_covers_exactly_printable_ascii_and_is_injective() -> None:
    assert set(GLYPHS) == set(PRINTABLE)
    assert len(set(GLYPHS.values())) == len(GLYPHS) == 94


def test_encode_matches_the_owner_example() -> None:
    assert encode("Arf!") == "✌︎❒︎♐︎✏︎"


def test_every_glyph_is_followed_by_the_text_selector() -> None:
    encoded = encode(PRINTABLE)
    assert encoded == "".join(GLYPHS[char] + TEXT_SELECTOR for char in PRINTABLE)


def test_round_trip_for_all_printable_ascii_and_sentences() -> None:
    for sample in (PRINTABLE, "Arf! Evidence filed for review.", "a b  c", ""):
        assert decode(encode(sample)) == sample


def test_spaces_newlines_and_non_ascii_pass_through() -> None:
    assert encode(" \n") == " \n"
    assert encode("é🦴") == "é🦴"
    assert encode("a b") == f"{GLYPHS['a']}{TEXT_SELECTOR} {GLYPHS['b']}{TEXT_SELECTOR}"


def test_encode_is_deterministic() -> None:
    assert encode("Sniff sniff.") == encode("Sniff sniff.")


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
        elif isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
    return names


def test_wire_contract_packages_never_import_the_voice() -> None:
    for package in ("web", "contracts"):
        for path in (SRC / package).rglob("*.py"):
            assert not any(name.startswith("krubit.voice") for name in _imports(path)), path


def test_voice_package_has_no_discord_dependency() -> None:
    for path in (SRC / "voice").rglob("*.py"):
        assert not any(name.split(".")[0] == "discord" for name in _imports(path)), path
```

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/test_voice_glyphs.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'krubit.voice'`.

- [ ] **Step 3: Implement**

`src/krubit/voice/__init__.py`:

```python
"""Krubit's Wingdings droid voice: pure text helpers with no Discord dependency."""
```

`src/krubit/voice/glyphs.py`:

```python
"""Fixed, reversible ASCII -> Unicode Wingdings encoder (lingojam-compatible table)."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType

TEXT_SELECTOR = "︎"

GLYPHS: Mapping[str, str] = MappingProxyType(
    {
        "!": "✏", '"': "✂", "#": "✁", "$": "\U0001f453",
        "%": "\U0001f56d", "&": "\U0001f56e", "'": "\U0001f56f", "(": "\U0001f57f",
        ")": "✆", "*": "\U0001f582", "+": "\U0001f583", ",": "\U0001f4ea",
        "-": "\U0001f4eb", ".": "\U0001f4ec", "/": "\U0001f4ed",
        "0": "\U0001f4c1", "1": "\U0001f4c2", "2": "\U0001f4c4", "3": "\U0001f5cf",
        "4": "\U0001f5d0", "5": "\U0001f5c4", "6": "⌛", "7": "\U0001f5ae",
        "8": "\U0001f5b0", "9": "\U0001f5b2",
        ":": "\U0001f5b3", ";": "\U0001f5b4", "<": "\U0001f5ab", "=": "\U0001f5ac",
        ">": "✇", "?": "✍", "@": "\U0001f58e",
        "A": "✌", "B": "\U0001f44c", "C": "\U0001f44d", "D": "\U0001f44e",
        "E": "☜", "F": "☞", "G": "☝", "H": "☟", "I": "✋",
        "J": "☺", "K": "\U0001f610", "L": "☹", "M": "\U0001f4a3", "N": "☠",
        "O": "⚐", "P": "\U0001f3f1", "Q": "✈", "R": "☼", "S": "\U0001f4a7",
        "T": "❄", "U": "\U0001f546", "V": "✞", "W": "\U0001f548", "X": "✠",
        "Y": "✡", "Z": "☪",
        "[": "☯", "\\": "ॐ", "]": "☸", "^": "♈", "_": "♉",
        "`": "♊",
        "a": "♋", "b": "♌", "c": "♍", "d": "♎", "e": "♏",
        "f": "♐", "g": "♑", "h": "♒", "i": "♓", "j": "\U0001f670",
        "k": "\U0001f675", "l": "●", "m": "❍", "n": "■", "o": "□",
        "p": "◻", "q": "❑", "r": "❒", "s": "⬧", "t": "⧫",
        "u": "◆", "v": "❖", "w": "⬥", "x": "⌧", "y": "⍓",
        "z": "⌘", "{": "❀", "|": "✿", "}": "❝", "~": "❞",
    }
)

_REVERSE: Mapping[str, str] = MappingProxyType({glyph: char for char, glyph in GLYPHS.items()})


def encode(text: str) -> str:
    """Encode printable ASCII as Wingdings glyphs; everything else passes through."""
    return "".join(
        GLYPHS[char] + TEXT_SELECTOR if char in GLYPHS else char for char in text
    )


def decode(text: str) -> str:
    """Exact inverse of `encode`. Used by tests only."""
    return "".join(_REVERSE.get(char, char) for char in text.replace(TEXT_SELECTOR, ""))
```

If `ruff format`/`ruff check` objects to the dict layout, keep the entries and let `uv run ruff format src/krubit/voice/glyphs.py` reflow them.

- [ ] **Step 4: Run to verify pass**

Run: `uv run pytest tests/test_voice_glyphs.py -q && uv run ruff check src/krubit/voice tests/test_voice_glyphs.py && uv run pyright src/krubit/voice tests/test_voice_glyphs.py`
Expected: all tests PASS, ruff clean, pyright `0 errors`.

- [ ] **Step 5: Commit**

```bash
git add src/krubit/voice tests/test_voice_glyphs.py
git commit -m "feat: add Krubit's Wingdings glyph encoder" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Voice-line templates

**Files:**
- Create: `src/krubit/voice/lines.py`
- Test: `tests/test_voice_lines.py`

**Interfaces:**
- Consumes: `krubit.voice.glyphs.encode`
- Produces: `krubit.voice.lines.voice_line(key: str) -> str` (encoded), `LINES: Mapping[str, str]`
  (plain templates), `DEFAULT_KEY = "default"`. Keys: `fetched`, `failed`, `health`, `diff`,
  `live_signal`, `watchdog_incident`, `moderation_pending_review`, `moderation_outcome`,
  `membership_welcome`, `membership_note`, `foundation_test`, `default`.

- [ ] **Step 1: Write the failing tests**

`tests/test_voice_lines.py`:

```python
from __future__ import annotations

import re

from krubit.voice.glyphs import decode, encode
from krubit.voice.lines import DEFAULT_KEY, LINES, voice_line

EXPECTED = {
    "fetched": "Arf! Fetched.",
    "failed": "Whine. Task failed.",
    "health": "Arf! Systems sniffed.",
    "diff": "Arf! Changes logged.",
    "live_signal": "Arf! Live signal found!",
    "watchdog_incident": "Sniff sniff. Entry logged.",
    "moderation_pending_review": "Arf! Evidence filed for review.",
    "moderation_outcome": "Arf! Receipt logged.",
    "membership_welcome": "Arf! Welcome!",
    "membership_note": "Sniff. Noted.",
    "foundation_test": "Arf! Systems check.",
    "default": "Arf! Task complete.",
}


def test_templates_are_exactly_the_approved_lines() -> None:
    assert dict(LINES) == EXPECTED


def test_voice_line_returns_the_encoded_template() -> None:
    for key, plain in EXPECTED.items():
        assert voice_line(key) == encode(plain)
        assert decode(voice_line(key)) == plain


def test_unknown_key_falls_back_to_default() -> None:
    assert voice_line("no_such_kind") == voice_line(DEFAULT_KEY)


def test_lines_fit_the_embed_author_limit_and_carry_no_data() -> None:
    for plain in LINES.values():
        assert len(plain) <= 40
        assert len(encode(plain)) <= 256
        assert re.search(r"[0-9#<@]|http", plain) is None
        assert "||" not in plain
```

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/test_voice_lines.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'krubit.voice.lines'`.

- [ ] **Step 3: Implement** `src/krubit/voice/lines.py`:

```python
"""Fixed, data-free voice lines Krubit speaks in glyphs. No translation is ever shown."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType

from krubit.voice.glyphs import encode

DEFAULT_KEY = "default"

LINES: Mapping[str, str] = MappingProxyType(
    {
        "fetched": "Arf! Fetched.",
        "failed": "Whine. Task failed.",
        "health": "Arf! Systems sniffed.",
        "diff": "Arf! Changes logged.",
        "live_signal": "Arf! Live signal found!",
        "watchdog_incident": "Sniff sniff. Entry logged.",
        "moderation_pending_review": "Arf! Evidence filed for review.",
        "moderation_outcome": "Arf! Receipt logged.",
        "membership_welcome": "Arf! Welcome!",
        "membership_note": "Sniff. Noted.",
        "foundation_test": "Arf! Systems check.",
        DEFAULT_KEY: "Arf! Task complete.",
    }
)

_ENCODED: Mapping[str, str] = MappingProxyType(
    {key: encode(plain) for key, plain in LINES.items()}
)
assert all(len(line) <= 256 for line in _ENCODED.values())


def voice_line(key: str) -> str:
    """Return the encoded voice line for `key`, or the default line."""
    return _ENCODED.get(key, _ENCODED[DEFAULT_KEY])
```

- [ ] **Step 4: Run to verify pass**

Run: `uv run pytest tests/test_voice_lines.py tests/test_voice_glyphs.py -q && uv run ruff check src/krubit/voice tests/test_voice_lines.py && uv run pyright src/krubit/voice tests/test_voice_lines.py`
Expected: PASS, clean, `0 errors`.

- [ ] **Step 5: Commit**

```bash
git add src/krubit/voice/lines.py tests/test_voice_lines.py
git commit -m "feat: add Krubit's data-free glyph voice lines" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Glyph headline on every embed

**Files:**
- Modify: `src/krubit/discord/cards.py` (all three renderers + new `render_status_embed`)
- Modify: `src/krubit/discord/live_signals.py` (`render_live_embed`, around line 83)
- Modify: `src/krubit/discord/bot.py` (18 fallback `discord.Embed(title=result.status.value)` sites; import line 24)
- Modify: `src/krubit/discord/content_commands.py:1021`
- Test: `tests/test_discord_cards.py`, `tests/test_live_signal_discord.py`

**Interfaces:**
- Consumes: `krubit.voice.lines.voice_line(key: str) -> str`
- Produces: `krubit.discord.cards.render_status_embed(status: str) -> discord.Embed`
  (title = status, author = default voice line).

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_discord_cards.py` (add `render_status_embed` to the existing
`from krubit.discord.cards import ...` line and `from krubit.voice.lines import voice_line`):

```python
def test_render_card_speaks_the_kind_voice_line_without_touching_content() -> None:
    card = Card(kind="moderation_pending_review", title="T", description="D",
                fields=(CardField("F", "V"),))
    embed = render_card(card)
    assert embed.author.name == voice_line("moderation_pending_review")
    assert (embed.title, embed.description) == ("T", "D")
    assert [(f.name, f.value) for f in embed.fields] == [("F", "V")]
    assert "functional system card" in (embed.footer.text or "")


def test_render_card_unknown_kind_uses_default_voice_line() -> None:
    embed = render_card(Card(kind="something_new", title="T", description="D"))
    assert embed.author.name == voice_line("default")


def test_health_and_diff_cards_speak_their_voice_lines() -> None:
    report = HealthReport("warning", datetime(2026, 1, 1, tzinfo=UTC), ())
    assert render_health_card(report, title="H").author.name == voice_line("health")
    diff = SnapshotDiff("older_to_newer", ())
    assert render_diff_card(diff, title="D").author.name == voice_line("diff")


def test_status_embed_keeps_status_title_and_speaks_default_line() -> None:
    embed = render_status_embed("not_found")
    assert embed.title == "not_found"
    assert embed.author.name == voice_line("default")


def test_no_embed_carries_a_translation() -> None:
    embed = render_card(Card(kind="fetched", title="T", description="D"))
    texts = [embed.title, embed.description, embed.author.name, embed.footer.text]
    assert all("||" not in (text or "") for text in texts)
```

Before writing, check `HealthReport`'s constructor in `src/krubit/domain/companion.py` and
adjust the positional arguments in `test_health_and_diff_cards_speak_their_voice_lines` to
match it, building the report the same way the existing tests in this file do.

Append to `tests/test_live_signal_discord.py` (reuse the file's existing `observation()`
helper and stream fixture/builder used at line 84; import `voice_line`):

```python
def test_live_embed_speaks_the_live_signal_voice_line() -> None:
    embed = render_live_embed(observation(), None, activity_name="Stream")
    assert embed.author.name == voice_line("live_signal")
    assert embed.title == "🔮 LIVE SIGNAL FOUND"


def test_live_ping_content_is_unchanged_creature_language() -> None:
    assert render_live_content("Kru") == "⟟⋏⎅⏃ ⎎⟒⏁⊑ @everyone Kru ⌇⊑⏃ ⌰⟟⎐⏃!"
```

(Add `render_live_content` to that file's import from `krubit.discord.live_signals` if absent.)

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/test_discord_cards.py tests/test_live_signal_discord.py -q`
Expected: FAIL (`ImportError: cannot import name 'render_status_embed'`, then author `None`).

- [ ] **Step 3: Implement**

In `src/krubit/discord/cards.py` add `from krubit.voice.lines import DEFAULT_KEY, voice_line`, then:
- `render_card`: after creating `embed`, `embed.set_author(name=voice_line(card.kind))`.
- `render_health_card`: after creating `embed`, `embed.set_author(name=voice_line("health"))`.
- `render_diff_card`: after creating `embed`, `embed.set_author(name=voice_line("diff"))`.
- Add:

```python
def render_status_embed(status: str) -> discord.Embed:
    """Fallback embed for a command result that has no card."""
    embed = discord.Embed(title=status)
    embed.set_author(name=voice_line(DEFAULT_KEY))
    return embed
```

In `src/krubit/discord/live_signals.py` add `from krubit.voice.lines import voice_line` and,
right after `embed = discord.Embed(title="🔮 LIVE SIGNAL FOUND", ...)`, add
`embed.set_author(name=voice_line("live_signal"))`. Do not touch `render_live_content`.

In `src/krubit/discord/bot.py`, change line 24 to
`from krubit.discord.cards import render_card, render_diff_card, render_health_card, render_status_embed`
(let ruff wrap it), then replace all 18 fallback sites with this script:

```bash
uv run python - <<'EOF'
from pathlib import Path
path = Path("src/krubit/discord/bot.py")
text = path.read_text(encoding="utf-8")
old = "discord.Embed(\n            title=result.status.value\n        )"
assert text.count(old) == 18, text.count(old)
path.write_text(text.replace(old, "render_status_embed(result.status.value)"), encoding="utf-8")
EOF
```

In `src/krubit/discord/content_commands.py:1021`, replace `discord.Embed(title="Done")` with
`render_status_embed("Done")` and import it from `krubit.discord.cards`. If `discord` is then
unused in that file, remove the import (ruff `F401` tells you).

- [ ] **Step 4: Run to verify pass**

Run: `uv run pytest tests/test_discord_cards.py tests/test_live_signal_discord.py tests/test_phase_one_commands.py tests/test_content_commands.py tests/test_moderation_commands.py tests/test_moderation_notifier.py -q && uv run ruff check src tests && uv run pyright`
Expected: PASS, ruff clean, pyright `0 errors`. If a pre-existing test compared a whole
embed `to_dict()`, update its expectation to include the new `author` entry and nothing else.

- [ ] **Step 5: Commit**

```bash
git add src/krubit/discord tests/test_discord_cards.py tests/test_live_signal_discord.py
git commit -m "feat: speak a glyph voice line on every Krubit embed" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Glyph line on membership announcements

**Files:**
- Modify: `src/krubit/discord/membership_announcements.py` (`_send`, `on_member_join`, `on_member_remove`; module docstring paragraph "Every message is plain, factual text…")
- Test: `tests/test_membership_announcements.py`

**Interfaces:**
- Consumes: `krubit.voice.lines.voice_line(key: str) -> str` with keys `membership_welcome`, `membership_note`.

- [ ] **Step 1: Update the tests first**

In `tests/test_membership_announcements.py` import `from krubit.voice.lines import voice_line`
and change every expected content:
- `"<@42> has joined the server."` → `f"{voice_line('membership_welcome')}\n<@42> has joined the server."`
- `"<@42> joined. Account created: 2020-01-01T00:00:00+00:00."` → `f"{voice_line('membership_note')}\n<@42> joined. Account created: 2020-01-01T00:00:00+00:00."`
- `content.startswith("<@42> left. Joined: ...")` → `content.startswith(f"{voice_line('membership_note')}\n<@42> left. Joined: 2026-08-10T12:00:00+00:00. Left: ")`
- Leave `"Joined: unknown." in content` as is.

Add:

```python
async def test_glyph_line_is_the_first_line_and_never_a_translation(store: SQLiteStore) -> None:
    # Build the guild/member exactly as test_on_member_join_posts_to_both_channels_when_present does.
    ...
```

Copy that test's arrange section verbatim (replacing the `...`), then assert for each sent
message: `content.split("\n", 1)[0] in {voice_line("membership_welcome"), voice_line("membership_note")}`,
`"||" not in content`, and the `allowed_mentions` passed equals the module's
`_MEMBERSHIP_ALLOWED_MENTIONS` (the fake channel records kwargs in `sent`; check the key it uses).

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/test_membership_announcements.py -q`
Expected: FAIL on content mismatch.

- [ ] **Step 3: Implement**

In `membership_announcements.py` add `from krubit.voice.lines import voice_line`. Change
`_send` to `async def _send(channel: object | None, guild_me: object, content: str, *, voice: str) -> None:`
and send `content=f"{voice_line(voice)}\n{content}"`. Pass `voice="membership_welcome"` for the
`#welcome` post and `voice="membership_note"` for both `#staff-notes` posts. Update the module
docstring paragraph to say the facts stay plain and factual, headed by one fixed glyph voice
line with no translation.

- [ ] **Step 4: Run to verify pass**

Run: `uv run pytest tests/test_membership_announcements.py -q && uv run ruff check src tests && uv run pyright`
Expected: PASS, clean, `0 errors`.

- [ ] **Step 5: Commit**

```bash
git add src/krubit/discord/membership_announcements.py tests/test_membership_announcements.py
git commit -m "feat: head membership announcements with a glyph voice line" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: Full verification and docs

**Files:**
- Modify: `README.md` (add a short "Voice" section)

- [ ] **Step 1:** Add to `README.md` a "Voice" section: Krubit speaks one fixed Wingdings glyph line per post (embed author line or the first line of a membership post); there is no translation by design; paste it into any Wingdings translator to read it; facts stay plain text; HTTP contracts are never encoded.
- [ ] **Step 2:** Run the full gate: `uv run pytest -q && uv run ruff check . && uv run pyright`. Expected: all green. The full suite takes over 10 minutes, so run it in the background.
- [ ] **Step 3:** Commit: `git commit -am "docs: describe Krubit's glyph voice" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"`
