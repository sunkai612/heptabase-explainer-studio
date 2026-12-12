"""Loading and checking episodes/<episode>/script.yaml."""

from __future__ import annotations

import re

from . import languages
from .file_io import load_yaml_model
from .narration_providers import NarrationProviderName
from .paths import Series
from .plan import load_plan
from .schemas.plan import Plan
from .schemas.script import Beat, Script

# Letters before this code point (Latin, Greek, Cyrillic ...) belong to scripts that put spaces between words, so a term
# written in them must not match inside a longer word; Chinese, Japanese and Korean terms match anywhere.
FIRST_UNSPACED_SCRIPT_CODE_POINT = 0x2E80
# Endings after which an English plural adds "es" rather than "s" (class, box, buzz, match, dish).
PLURAL_ES_AFTER_ENDINGS = ("s", "x", "z", "ch", "sh")
# A short estimate usually means reasoning steps were squeezed into single beats.
MIN_ESTIMATE_TO_PLAN_RATIO = 0.8
SCENE_TRANSITION_SECONDS = 1.0
DEFAULT_PAUSE_DURATION_SECONDS = 0.3


def load_script(series: Series, episode_id: str) -> Script:
    load_plan(series).find_episode(episode_id)
    return load_yaml_model(Script, series.get_episode_paths(episode_id).script_file_path, f"{episode_id}/script.yaml")


def resolve_pause_duration_seconds(beat: Beat) -> float:
    """The silence after a beat's line: its pause_duration_seconds, or the default."""
    return beat.pause_duration_seconds if beat.pause_duration_seconds is not None else DEFAULT_PAUSE_DURATION_SECONDS


def estimate_episode_duration_seconds(script: Script, language_code: str,
                                      provider_name: NarrationProviderName | None = None) -> float:
    language = languages.resolve_language(language_code)
    total_seconds = 1.0  # the cover
    for scene in script.scenes:
        total_seconds += SCENE_TRANSITION_SECONDS
        for beat in scene.beats:
            total_seconds += language.estimate_speech_seconds(beat.narration_text, provider_name)
            total_seconds += resolve_pause_duration_seconds(beat)
    return total_seconds


def find_script_warnings(series: Series, episode_id: str, script: Script) -> list[str]:
    plan = load_plan(series)
    episode = plan.find_episode(episode_id)
    language_code = plan.resolve_episode_language_code(episode_id)
    language = languages.resolve_language(language_code)
    narration_settings = plan.resolve_episode_narration_settings(episode_id)
    warnings = []
    for beat in script.list_beats():
        unit_count = language.count_units(beat.narration_text)
        if unit_count > language.max_units_per_beat:
            warnings.append(f"beat {beat.id}: {unit_count} {language.unit}, over the {language.max_units_per_beat} a "
                            "viewer can follow in one line; split it")
    episode_unit_count = sum(language.count_units(beat.narration_text) for beat in script.list_beats())
    if episode_unit_count > language.max_units_per_episode:
        warnings.append(f"the episode has {episode_unit_count} {language.unit} of narration, over the "
                        f"{language.max_units_per_episode} an episode can carry")
    provider_name = narration_settings.provider_name if narration_settings else None
    estimated_seconds = estimate_episode_duration_seconds(script, language_code, provider_name)
    if estimated_seconds < episode.estimated_duration_seconds * MIN_ESTIMATE_TO_PLAN_RATIO:
        warnings.append(f"the episode will run about {estimated_seconds / 60:.1f} min, under 80% of the planned "
                        f"{episode.estimated_duration_seconds / 60:.1f} min; reasoning steps may be squeezed into "
                        "single beats")
    warnings += find_term_warnings(plan, episode_id, script)
    warnings += languages.find_misreading_warnings(language_code,
                                                   [(beat.id, beat.spoken_text_override or beat.narration_text)
                                                    for beat in script.list_beats()])
    return warnings


def normalize_term_text(text: str) -> str:
    """A term or text as terms are compared: ignoring case, and hyphens or line breaks between words."""
    return re.sub(r"[\s\-\u2010\u2011]+", " ", text).casefold().strip()


def _check_is_spaced_script_character(character: str) -> bool:
    return character.isalnum() and ord(character) < FIRST_UNSPACED_SCRIPT_CODE_POINT


def _list_term_forms(normalized_term: str) -> list[str]:
    """The term and, when it ends in a letter of a spaced script, its regular English plural (vector -> vectors, class
    -> classes, probability -> probabilities), so "not" does not count as said in "notes"."""
    if not _check_is_spaced_script_character(normalized_term[-1]):
        return [normalized_term]
    if len(normalized_term) > 1 and normalized_term.endswith("y") and normalized_term[-2] not in "aeiou":
        return [normalized_term, normalized_term[:-1] + "ies"]
    if normalized_term.endswith(PLURAL_ES_AFTER_ENDINGS):
        return [normalized_term, normalized_term + "es"]
    if normalized_term.endswith("o"):
        return [normalized_term, normalized_term + "s", normalized_term + "es"]
    return [normalized_term, normalized_term + "s"]


def _check_does_text_use_term(text: str, term: str) -> bool:
    """Whether `text` says `term`, ignoring case, hyphens and a regular English plural; a term in a spaced script
    (English) matches whole words only."""
    normalized_text, normalized_term = normalize_term_text(text), normalize_term_text(term)
    if not normalized_term:
        return False
    is_spaced_at_start = _check_is_spaced_script_character(normalized_term[0])
    is_spaced_at_end = _check_is_spaced_script_character(normalized_term[-1])
    for form in _list_term_forms(normalized_term):
        start = normalized_text.find(form)
        while start >= 0:
            end = start + len(form)
            is_whole_at_start = not (is_spaced_at_start and start > 0
                                     and _check_is_spaced_script_character(normalized_text[start - 1]))
            is_whole_at_end = not (is_spaced_at_end and end < len(normalized_text)
                                   and _check_is_spaced_script_character(normalized_text[end]))
            if is_whole_at_start and is_whole_at_end:
                return True
            start = normalized_text.find(form, start + 1)
    return False


def find_term_warnings(plan: Plan, episode_id: str, script: Script) -> list[str]:
    """Taught terms the narration never says, and unfamiliar terms it says that no episode up to this one teaches."""
    episode = plan.find_episode(episode_id)
    episodes_so_far = plan.episodes[:plan.episodes.index(episode) + 1]
    taught_terms_so_far = {normalize_term_text(term) for episode_so_far in episodes_so_far
                           for term in episode_so_far.taught_terms}
    beats = script.list_beats()
    warnings = []
    for term in episode.taught_terms:
        if normalize_term_text(term) and not any(_check_does_text_use_term(beat.narration_text, term) for beat in beats):
            warnings.append(f"taught term {term!r} never appears in the narration; teach it, or update the plan's "
                            "taught_terms if the episode calls it something else")
    for term in plan.audience.unfamiliar_terms:
        if normalize_term_text(term) in taught_terms_so_far:
            continue
        first_beat = next((beat for beat in beats if _check_does_text_use_term(beat.narration_text, term)), None)
        if first_beat is not None:
            warnings.append(f"beat {first_beat.id}: uses the unfamiliar term {term!r}, which neither this episode nor "
                            "an earlier one has in its taught_terms; teach it here and add it to taught_terms, or "
                            "leave it out")
    return warnings
