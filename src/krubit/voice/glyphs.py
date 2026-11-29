"""Fixed, reversible ASCII -> Unicode Wingdings encoder (lingojam-compatible table)."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType

TEXT_SELECTOR = "\ufe0e"

GLYPHS: Mapping[str, str] = MappingProxyType(
    {
        "!": "✏",
        '"': "✂",
        "#": "✁",
        "$": "\U0001f453",
        "%": "\U0001f56d",
        "&": "\U0001f56e",
        "'": "\U0001f56f",
        "(": "\U0001f57f",
        ")": "✆",
        "*": "\U0001f582",
        "+": "\U0001f583",
        ",": "\U0001f4ea",
        "-": "\U0001f4eb",
        ".": "\U0001f4ec",
        "/": "\U0001f4ed",
        "0": "\U0001f4c1",
        "1": "\U0001f4c2",
        "2": "\U0001f4c4",
        "3": "\U0001f5cf",
        "4": "\U0001f5d0",
        "5": "\U0001f5c4",
        "6": "⌛",
        "7": "\U0001f5ae",
        "8": "\U0001f5b0",
        "9": "\U0001f5b2",
        ":": "\U0001f5b3",
        ";": "\U0001f5b4",
        "<": "\U0001f5ab",
        "=": "\U0001f5ac",
        ">": "✇",
        "?": "✍",
        "@": "\U0001f58e",
        "A": "✌",
        "B": "\U0001f44c",
        "C": "\U0001f44d",
        "D": "\U0001f44e",
        "E": "☜",
        "F": "☞",
        "G": "☝",
        "H": "☟",
        "I": "✋",
        "J": "☺",
        "K": "\U0001f610",
        "L": "☹",
        "M": "\U0001f4a3",
        "N": "☠",
        "O": "⚐",
        "P": "\U0001f3f1",
        "Q": "✈",
        "R": "☼",
        "S": "\U0001f4a7",
        "T": "❄",
        "U": "\U0001f546",
        "V": "✞",
        "W": "\U0001f548",
        "X": "✠",
        "Y": "✡",
        "Z": "☪",
        "[": "☯",
        "\\": "ॐ",
        "]": "☸",
        "^": "♈",
        "_": "♉",
        "`": "♊",
        "a": "♋",
        "b": "♌",
        "c": "♍",
        "d": "♎",
        "e": "♏",
        "f": "♐",
        "g": "♑",
        "h": "♒",
        "i": "♓",
        "j": "\U0001f670",
        "k": "\U0001f675",
        "l": "●",
        "m": "❍",
        "n": "■",
        "o": "□",
        "p": "◻",
        "q": "❑",
        "r": "❒",
        "s": "⬧",
        "t": "⧫",
        "u": "◆",
        "v": "❖",
        "w": "⬥",
        "x": "⌧",
        "y": "⍓",
        "z": "⌘",
        "{": "❀",
        "|": "✿",
        "}": "❝",
        "~": "❞",
    }
)

_REVERSE: Mapping[str, str] = MappingProxyType({glyph: char for char, glyph in GLYPHS.items()})


def encode(text: str) -> str:
    """Encode printable ASCII as Wingdings glyphs; everything else passes through."""
    return "".join(GLYPHS[char] + TEXT_SELECTOR if char in GLYPHS else char for char in text)


def decode(text: str) -> str:
    """Exact inverse of `encode`. Used by tests only."""
    return "".join(_REVERSE.get(char, char) for char in text.replace(TEXT_SELECTOR, ""))
