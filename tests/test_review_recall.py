from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from click.testing import CliRunner
from delivered_series import create_series, write_delivery_record

from explainer_studio.cli.main import cli
from explainer_studio.feedback import add_comment, record_comment_resolution
from explainer_studio.paths import Series
from explainer_studio.review_recall import compute_review_recall
from explainer_studio.schemas.feedback import EpisodeAnchor, MomentAnchor

FIRST_DELIVERED_AT = datetime(2026, 10, 8, 10, 0, tzinfo=UTC)


def _build_script_reviews(*rounds_findings: list[tuple[str, str, str]]) -> dict:
    """Script audience review rounds over both scenes, each finding (scene id, beat id, kind)."""
    return {"rounds": [{"scene_ids": ["hook", "tip_to_tail"], "findings": [
        {"scene_id": scene_id, "beat_id": beat_id, "kind": kind, "problem": f"{kind} at {beat_id}",
         "resolution": {"action": "fixed"}} for scene_id, beat_id, kind in findings]} for findings in rounds_findings]}


@pytest.fixture
def series(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Series:
    """A series whose ep01 was delivered at FIRST_DELIVERED_AT; comments are made five minutes later."""
    monkeypatch.setattr("explainer_studio.feedback.get_current_time",
                        lambda: FIRST_DELIVERED_AT + timedelta(minutes=5))
    return create_series(tmp_path / "series", should_render=False)


def _add_moment_comment(series: Series, time_seconds: float, category: str | None) -> str:
    comment = add_comment(series, "ep01", "這裡跟不上", MomentAnchor(kind="moment", time_seconds=time_seconds))
    if category:
        record_comment_resolution(series, "ep01", comment.id, category, "原因與處理")
    return comment.id


def test_review_recall_counts_teaching_moments_flagged_on_their_beat_or_the_two_before(series: Series) -> None:
    # beats in video time: two_moves 1-4, one_arrow 4-7, tail 7-10, sum 10-12
    write_delivery_record(series, FIRST_DELIVERED_AT, script_reviews=_build_script_reviews(
        [("tip_to_tail", "tail", "lost")], [("tip_to_tail", "sum", "minor")]))
    flagged_comment_id = _add_moment_comment(series, 11.0, "teaching")  # sum; tail is one of the two before it
    missed_comment_id = _add_moment_comment(series, 2.0, "teaching")  # two_moves; nothing flagged before it
    _add_moment_comment(series, 8.0, "production")  # how it was made: not the review's to catch
    unresolved_comment_id = _add_moment_comment(series, 9.0, None)
    add_comment(series, "ep01", "整集太快", EpisodeAnchor(kind="episode"))  # no moment: no beat to match

    review_recall = compute_review_recall(series, "ep01")

    assert [(recalled_comment.comment_id, recalled_comment.was_flagged)
            for recalled_comment in review_recall.recalled_comments] == [(flagged_comment_id, True),
                                                                         (missed_comment_id, False)]
    [flagged, _] = review_recall.recalled_comments
    assert [(reviewed_finding.round_number, reviewed_finding.finding.beat_id)
            for reviewed_finding in flagged.reviewed_findings] == [(1, "tail"), (2, "sum")]
    assert review_recall.uncounted_comment_id_to_reason_map == {unresolved_comment_id: "no resolution yet"}

    run = CliRunner().invoke(cli, ["feedback", "show-review-recall", "--series", str(series.root_dir_path)])
    assert run.exit_code == 0, run.output
    assert "flagged 1 of 2 teaching comment(s)" in run.output
    assert f'{missed_comment_id} at 0:02: missed; said: "先往東走三步，再往北走兩步。" (beat two_moves)' in run.output
    assert "series: the script audience review flagged 1 of 2" in run.output


def test_review_recall_reads_the_review_the_comments_delivery_kept(series: Series) -> None:
    write_delivery_record(series, FIRST_DELIVERED_AT, script_reviews=_build_script_reviews([]))
    comment_id = _add_moment_comment(series, 2.0, "teaching")
    # fixing the comment: a later round reads the beat, and the next delivery keeps that round
    write_delivery_record(series, FIRST_DELIVERED_AT + timedelta(hours=1), script_reviews=_build_script_reviews(
        [], [("hook", "two_moves", "lost")]))

    [recalled_comment] = compute_review_recall(series, "ep01").recalled_comments

    assert (recalled_comment.comment_id, recalled_comment.was_flagged) == (comment_id, False)


def test_a_comment_on_a_delivery_that_kept_no_review_is_not_counted(series: Series) -> None:
    write_delivery_record(series, FIRST_DELIVERED_AT)  # delivered before deliver kept the review
    comment_id = _add_moment_comment(series, 2.0, "teaching")

    review_recall = compute_review_recall(series, "ep01")

    assert review_recall.recalled_comments == ()
    assert review_recall.uncounted_comment_id_to_reason_map == {
        comment_id: "its delivery kept no script audience review"}
