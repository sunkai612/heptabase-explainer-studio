"""Review recall: of the places a viewer got stuck, how many the script audience review had flagged before narration.

A comment counts when it is about a moment and its resolution's category is `teaching`. It is matched against the
script audience review that the delivery it was made on kept (`DELIVERED_SCRIPT_REVIEWS_FILE_NAME`), so rounds read
later, while fixing the comment, never count as caught in advance. The review flagged the comment when a finding of
any of those rounds names the beat said at the comment's moment or one of the beats just before it: viewers usually
comment after the line that lost them (references/teaching/feedback-analysis.md). Worked out when asked, never
stored.
"""

from __future__ import annotations

from dataclasses import dataclass

from .deliver import find_delivery_record_dir_path_in_effect_at, load_delivered_script_reviews
from .feedback import DeliveredBeat, find_beat_at, format_time, load_delivered_beats, load_feedback
from .paths import Series
from .schemas.audience_review import ScriptFinding
from .schemas.feedback import MomentAnchor

# the beat said at the comment's moment and the two before it, the lines feedback analysis reads first
REVIEW_RECALL_BEAT_COUNT = 3


@dataclass(frozen=True)
class ReviewedFinding:
    round_number: int  # counted from 1
    finding: ScriptFinding


@dataclass(frozen=True)
class RecalledComment:
    """A teaching comment about a moment, with the review findings on the beats it may be about."""

    comment_id: str
    time_seconds: float
    beat: DeliveredBeat  # the beat said at the comment's moment
    reviewed_findings: tuple[ReviewedFinding, ...]

    @property
    def was_flagged(self) -> bool:
        return bool(self.reviewed_findings)


@dataclass(frozen=True)
class ReviewRecall:
    episode_id: str
    recalled_comments: tuple[RecalledComment, ...]
    # moment comments that cannot count yet or at all, each with the reason
    uncounted_comment_id_to_reason_map: dict[str, str]

    @property
    def flagged_comment_count(self) -> int:
        return sum(recalled_comment.was_flagged for recalled_comment in self.recalled_comments)


def _list_beat_ids_before(beats: tuple[DeliveredBeat, ...], beat: DeliveredBeat) -> list[str]:
    """The id of `beat` and of the beats just before it, REVIEW_RECALL_BEAT_COUNT in all at most."""
    index = beats.index(beat)
    return [earlier_beat.beat_id for earlier_beat in beats[max(0, index - REVIEW_RECALL_BEAT_COUNT + 1):index + 1]]


def compute_review_recall(series: Series, episode_id: str) -> ReviewRecall:
    recalled_comments = []
    uncounted_comment_id_to_reason_map = {}
    for comment in load_feedback(series, episode_id).comments:
        if not isinstance(comment.anchor, MomentAnchor):
            continue
        if comment.resolution is None:
            uncounted_comment_id_to_reason_map[comment.id] = "no resolution yet"
            continue
        if comment.resolution.category != "teaching":
            continue
        record_dir_path = find_delivery_record_dir_path_in_effect_at(series, episode_id, comment.created_at)
        script_reviews = load_delivered_script_reviews(series, record_dir_path) if record_dir_path else None
        if script_reviews is None:
            uncounted_comment_id_to_reason_map[comment.id] = "its delivery kept no script audience review"
            continue
        beats = load_delivered_beats(series, record_dir_path)
        beat = find_beat_at(beats, comment.anchor.time_seconds)
        if beats is None or beat is None:
            uncounted_comment_id_to_reason_map[comment.id] = "no beat is said at its moment"
            continue
        beat_ids = _list_beat_ids_before(beats, beat)
        reviewed_findings = tuple(ReviewedFinding(round_number, finding)
                                  for round_number, review_round in enumerate(script_reviews.rounds, start=1)
                                  for finding in review_round.findings if finding.beat_id in beat_ids)
        recalled_comments.append(RecalledComment(comment.id, comment.anchor.time_seconds, beat, reviewed_findings))
    return ReviewRecall(episode_id, tuple(recalled_comments), uncounted_comment_id_to_reason_map)


def _format_reviewed_finding(reviewed_finding: ReviewedFinding) -> str:
    finding = reviewed_finding.finding
    action = finding.resolution.action if finding.resolution else "no resolution"
    return f"{finding.kind} on {finding.beat_id} in round {reviewed_finding.round_number} ({action}): {finding.problem}"


def format_review_recall(review_recall: ReviewRecall) -> list[str]:
    """The episode's review recall, then each counted comment (a missed one with the line said at its moment), then the
    comments not counted."""
    comment_count = len(review_recall.recalled_comments)
    summary = (f"{review_recall.episode_id}: the script audience review flagged {review_recall.flagged_comment_count} "
               f"of {comment_count} teaching comment(s) about a moment, on its beat or the "
               f"{REVIEW_RECALL_BEAT_COUNT - 1} before it") if comment_count \
        else f"{review_recall.episode_id}: no teaching comment about a moment to count"
    lines = [summary]
    for recalled_comment in review_recall.recalled_comments:
        place = f"  {recalled_comment.comment_id} at {format_time(recalled_comment.time_seconds)}"
        if recalled_comment.was_flagged:
            lines += [f"{place}: flagged"] + [f"    {_format_reviewed_finding(reviewed_finding)}"
                                              for reviewed_finding in recalled_comment.reviewed_findings]
        else:
            lines.append(f'{place}: missed; said: "{recalled_comment.beat.narration_text}" '
                         f"(beat {recalled_comment.beat.beat_id})")
    lines += [f"  not counted: {comment_id}, {reason}"
              for comment_id, reason in review_recall.uncounted_comment_id_to_reason_map.items()]
    return lines
