from datetime import UTC, datetime

from krubit.discord.cards import (
    render_card,
    render_diff_card,
    render_health_card,
    render_status_embed,
)
from krubit.domain.companion import DiffItem, HealthFinding, HealthReport, SnapshotDiff
from krubit.domain.models import Card, CardField
from krubit.voice.lines import voice_line


def test_render_card_preserves_functional_content_and_brand_color() -> None:
    embed = render_card(
        Card(
            kind="fetched",
            title="Fetched: Phase 0 Status",
            description="Foundation healthy.",
            fields=(CardField("Database", "Healthy", inline=True),),
            color=0x8B5CF6,
        )
    )

    assert embed.title == "Fetched: Phase 0 Status"
    assert embed.description == "Foundation healthy."
    assert embed.color is not None and embed.color.value == 0x8B5CF6
    assert [(field.name, field.value, field.inline) for field in embed.fields] == [
        ("Database", "Healthy", True)
    ]
    assert "functional system card" in (embed.footer.text or "")


def test_phase_one_cards_bound_diff_fields_and_report_overflow() -> None:
    diff = SnapshotDiff(
        "older_to_newer",
        tuple(
            DiffItem("channels", str(index), "modified", {"name": {"before": "A", "after": "B"}})
            for index in range(30)
        ),
    )

    embed = render_diff_card(diff, title="Fetched: Server Changes")

    assert len(embed.fields) == 25
    assert "5 additional changes" in (embed.footer.text or "")


def test_health_card_contains_factual_status_and_findings() -> None:
    report = HealthReport(
        "warning",
        (HealthFinding("snapshot_stale", "warning", "Snapshot is 27 hours old."),),
        datetime(2026, 8, 4, tzinfo=UTC),
    )

    embed = render_health_card(report, title="Fetched: Server Health")

    assert embed.title == "Fetched: Server Health"
    assert "Warning" in (embed.description or "")
    assert embed.fields[0].name == "snapshot_stale"


def test_render_card_speaks_the_kind_voice_line_without_touching_content() -> None:
    card = Card(
        kind="moderation_pending_review",
        title="T",
        description="D",
        fields=(CardField("F", "V"),),
    )
    embed = render_card(card)
    assert embed.author.name == voice_line("moderation_pending_review")
    assert (embed.title, embed.description) == ("T", "D")
    assert [(f.name, f.value) for f in embed.fields] == [("F", "V")]
    assert "functional system card" in (embed.footer.text or "")


def test_render_card_unknown_kind_uses_default_voice_line() -> None:
    embed = render_card(Card(kind="something_new", title="T", description="D"))
    assert embed.author.name == voice_line("default")


def test_health_and_diff_cards_speak_their_voice_lines() -> None:
    report = HealthReport("warning", (), datetime(2026, 1, 1, tzinfo=UTC))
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
