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
