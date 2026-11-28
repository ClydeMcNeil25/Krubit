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
