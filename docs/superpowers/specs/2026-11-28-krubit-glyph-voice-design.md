# Krubit Glyph Voice — Design

**Date:** 2026-11-28
**Status:** Approved (owner, 2026-11-28)
**Companion spec:** KAI-System `docs/superpowers/specs/2026-11-28-krubit-service-agent-design.md`
(Krubit's Spec 2.1 Service Agent package and kai-channels launch path).

## Purpose

Krubit is becoming the first KAI **Service Agent**: a droid familiar who fetches evidence,
logs receipts and runs deterministic scripts for Zariya, with no power to punish. His
voice is Wingdings: a short glyph line on everything he posts. A human who wants to read
it pastes the line into any standard Wingdings translator. There is **no translation**
anywhere: no `||spoiler||`, no translation field. The facts staff act on stay plain text,
so nothing operational depends on reading the glyphs.

## Non-goals

- No LLM-generated phrasing. Voice lines are fixed templates.
- No change to any HTTP/JSON contract (Zariya moderation adapter, signal contract,
  callbacks, health endpoint). Glyphs exist only in Discord-rendered output.
- No change to ephemeral error/validation replies (`"This command is server-only."`,
  `str(exc)`): they are usability text for the person who just ran a command.
- No change to creator-authored content relayed by content cards (post text, titles).
- No per-guild toggle. The voice is part of who Krubit is.

## Units

### `krubit.voice.glyphs` — the encoder (pure, no Discord import)

- `encode(text: str) -> str` maps each printable ASCII character `!`–`~` through one
  fixed table (below) and appends U+FE0E (text-presentation selector) after each glyph so
  Discord renders it monochrome rather than as a colour emoji. Space stays a space.
  Any other character (non-ASCII, newline) passes through unchanged.
- `decode(text: str) -> str` is the exact inverse (strip U+FE0E, reverse-map). It is
  used by tests to prove the table is a bijection; no runtime path calls it.
- The table is the common online "Wingdings translator" mapping (lingojam-compatible),
  so a pasted line decodes in the tools people already use:

| ASCII | Glyph | ASCII | Glyph | ASCII | Glyph | ASCII | Glyph |
|---|---|---|---|---|---|---|---|
| `!` | ✏ | `"` | ✂ | `#` | ✁ | `$` | 👓 |
| `%` | 🕭 | `&` | 🕮 | `'` | 🕯 | `(` | 🕿 |
| `)` | ✆ | `*` | 🖂 | `+` | 🖃 | `,` | 📪 |
| `-` | 📫 | `.` | 📬 | `/` | 📭 | `0` | 📁 |
| `1` | 📂 | `2` | 📄 | `3` | 🗏 | `4` | 🗐 |
| `5` | 🗄 | `6` | ⌛ | `7` | 🖮 | `8` | 🖰 |
| `9` | 🖲 | `:` | 🖳 | `;` | 🖴 | `<` | 🖫 |
| `=` | 🖬 | `>` | ✇ | `?` | ✍ | `@` | 🖎 |
| `A` | ✌ | `B` | 👌 | `C` | 👍 | `D` | 👎 |
| `E` | ☜ | `F` | ☞ | `G` | ☝ | `H` | ☟ |
| `I` | ✋ | `J` | ☺ | `K` | 😐 | `L` | ☹ |
| `M` | 💣 | `N` | ☠ | `O` | ⚐ | `P` | 🏱 |
| `Q` | ✈ | `R` | ☼ | `S` | 💧 | `T` | ❄ |
| `U` | 🕆 | `V` | ✞ | `W` | 🕈 | `X` | ✠ |
| `Y` | ✡ | `Z` | ☪ | `[` | ☯ | `\` | ॐ |
| `]` | ☸ | `^` | ♈ | `_` | ♉ | `` ` `` | ♊ |
| `a` | ♋ | `b` | ♌ | `c` | ♍ | `d` | ♎ |
| `e` | ♏ | `f` | ♐ | `g` | ♑ | `h` | ♒ |
| `i` | ♓ | `j` | 🙰 | `k` | 🙵 | `l` | ● |
| `m` | ❍ | `n` | ■ | `o` | □ | `p` | ◻ |
| `q` | ❑ | `r` | ❒ | `s` | ⬧ | `t` | ⧫ |
| `u` | ◆ | `v` | ❖ | `w` | ⬥ | `x` | ⌧ |
| `y` | ⍓ | `z` | ⌘ | `{` | ❀ | `\|` | ✿ |
| `}` | ❝ | `~` | ❞ | | | | |

  **Table rule (normative):** the implementation pins this table as a Python dict
  literal. A test asserts it covers exactly `!`–`~` (94 entries) and is injective, so
  `decode(encode(s)) == s` holds for every printable ASCII string. Example:
  `encode("Arf!")` → `✌︎❒︎♐︎✏︎`.

### `krubit.voice.lines` — voice-line templates

- `voice_line(kind: str) -> str` returns the **encoded** headline for a card kind, from a
  fixed `Mapping[str, str]` of plain templates. Unknown kinds fall back to the default.
- Lines are short (≤ 40 plain characters), so the encoded output is well under the
  256-character embed author limit, and contain only "already known" sentiment, never
  data (no names, IDs, counts):

| Key | Plain template |
|---|---|
| `fetched` | `Arf! Fetched.` |
| `health` | `Arf! Systems sniffed.` |
| `diff` | `Arf! Changes logged.` |
| `live_signal` | `Arf! Live signal found!` |
| `watchdog_incident` | `Sniff sniff. Entry logged.` |
| `moderation_pending_review` | `Arf! Evidence filed for review.` |
| `moderation_outcome` | `Arf! Receipt logged.` |
| `failed` | `Whine. Task failed.` |
| `membership_welcome` | `Arf! Welcome!` |
| `membership_note` | `Sniff. Noted.` |
| `foundation_test` | `Arf! Systems check.` |
| default | `Arf! Task complete.` |

### Wiring — where the headline goes

1. **Embeds** (`render_card`, `render_health_card`, `render_diff_card` in
   `krubit/discord/cards.py`, and the live-signal embed in `krubit/discord/live_signals.py`)
   call `embed.set_author(name=voice_line(key))`. The author line renders above the title
   and does not touch title, description, fields, footer, buttons or URLs. Key:
   `card.kind` for `render_card`; `"health"`, `"diff"`, `"live_signal"` for the others.
   The fallback `discord.Embed(title=result.status.value)` paths in `bot.py` and
   `content_commands.py` go through a small `render_status_embed(status)` helper in
   `cards.py` that sets the default line.
2. **Plain-content posts:** membership announcements get the encoded line as their
   **first line**, followed by a newline and the existing content unchanged
   (`membership_welcome` in `#welcome`, `membership_note` in `#staff-notes`). Content stays
   far below Discord's 2000-character limit. `allowed_mentions` is unchanged, so glyphs can
   never create a ping.
3. The live-signal ping content (`render_live_content`) is **unchanged**: it already speaks
   an owner-approved creature-language cipher, and stacking two ciphers would muddle it.
   The live embed still carries the glyph headline.
4. Content cards (creator posts) are untouched: they carry someone else's words.

## Error handling

The encoder is total over `str` (unknown characters pass through), so it cannot raise.
Headline lengths are fixed at import time; a module-level assertion (and a test) checks
every encoded line is ≤ 256 characters.

## Testing

- Encoder: bijection over `!`–`~`; `decode(encode(s)) == s` for sample and generated
  strings; every glyph is followed by U+FE0E; spaces, newlines and non-ASCII pass through;
  deterministic output.
- Lines: every key encodes to ≤ 256 chars; unknown kind → default; lines contain no
  `<@`, `#`, `http`, or digits (no data in the voice).
- Renderers: each renderer sets the author line to the expected encoded value, and
  title/description/fields/footer equal their pre-change values (existing card tests keep
  passing unchanged).
- Membership posts: first line is the encoded line for the right key; remainder
  byte-identical to before; allowed mentions unchanged. Live ping content unchanged.
- Contract safety: existing `test_moderation_contract.py`, `test_moderation_adapter.py`
  and `test_moderation_structural_safety.py` pass unchanged; a new test asserts
  `krubit.web` and `krubit.contracts` do not import `krubit.voice`.
- Full suite, `ruff check`, and `pyright` (strict) green.
