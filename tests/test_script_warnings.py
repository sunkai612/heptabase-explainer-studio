from __future__ import annotations

import yaml
from delivered_series import PLAN, SCRIPT

from explainer_studio.schemas.plan import Plan
from explainer_studio.schemas.script import Script
from explainer_studio.script import find_term_warnings


def build_plan(unfamiliar_terms: list[str], taught_terms_by_episode: list[list[str]]) -> Plan:
    plan_data = yaml.safe_load(PLAN)
    plan_data["audience"]["unfamiliar_terms"] = unfamiliar_terms
    for episode_data, taught_terms in zip(plan_data["episodes"], taught_terms_by_episode, strict=True):
        episode_data["taught_terms"] = taught_terms
    return Plan.model_validate(plan_data)


def build_script(*narration_texts: str) -> Script:
    return Script.model_validate({"scenes": [{"id": "only", "purpose": "p", "beats": [
        {"id": f"beat_{number}", "narration_text": text, "visual": "v"}
        for number, text in enumerate(narration_texts, start=1)]}]})


def test_warns_about_a_taught_term_never_said_and_an_unfamiliar_term_no_episode_so_far_teaches() -> None:
    plan = build_plan(["向量", "線性變換"], [["向量加法", "首尾相接"], ["線性變換"]])

    warnings = find_term_warnings(plan, "ep01", Script.model_validate(SCRIPT))

    assert [warning.split(";")[0] for warning in warnings] == [
        "taught term '首尾相接' never appears in the narration",
        "beat sum: uses the unfamiliar term '向量', which neither this episode nor an earlier one has in its taught_terms",
    ]


def test_an_unfamiliar_term_taught_earlier_or_in_this_episode_is_not_a_warning() -> None:
    plan = build_plan(["vector", "linear map"], [["vector"], ["Linear-Map"]])
    script = build_script("Each vector moves.", "A linear map moves them all.")

    assert find_term_warnings(plan, "ep02", script) == []


def test_english_terms_match_whole_words_with_a_plural_ending() -> None:
    plan = build_plan(["ion", "process"], [["vector"], ["matrix"]])

    assert find_term_warnings(plan, "ep01", build_script("The explanation is a procession of vectors.")) == []
    assert [warning.split(",")[0] for warning in find_term_warnings(
        plan, "ep01", build_script("One vector.", "Ions move.", "Two processes run."))] == [
        "beat beat_2: uses the unfamiliar term 'ion'", "beat beat_3: uses the unfamiliar term 'process'"]


def test_english_terms_match_only_their_regular_plural() -> None:
    plan = build_plan(["not", "rat"], [["probability", "class"], ["matrix"]])

    assert find_term_warnings(plan, "ep01", build_script("Two probabilities.", "Three classes.",
                                                         "The notes say rates rise.")) == []


def test_a_blank_taught_term_is_not_a_warning() -> None:
    plan = build_plan([], [["  "], ["matrix"]])

    assert find_term_warnings(plan, "ep01", build_script("One vector.")) == []
