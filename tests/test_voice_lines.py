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
