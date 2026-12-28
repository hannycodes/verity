"""Verity prediction engine: orchestration of the inference layers.

Flow for every prediction:
  1. Validate input (type, Unicode, empty, length limit).
  2. Select the language ('en', 'am', or auto script heuristic).
  3. Normalize text with the shared function for that language.
  4. Collect simple English rule indicators.
  5. For clear English small talk, mark the message Safe without the model.
     For clear Amharic small talk, mark it Not spam without the model.
  6. Otherwise route to the saved Naive Bayes model for the language.
  7. Build word-level evidence for the model prediction.
  8. Format the result with risk category, action, warnings, and limitations.

The engine never fits models, never changes splits, and never loads test data.
"""

from __future__ import annotations

from pathlib import Path

from verity.inference.errors import InvalidInputError  # noqa: F401  (re-exported convenience)
from verity.inference.explain import EVIDENCE_NOTE, build_model_evidence
from verity.inference.formatter import build_result
from verity.inference.indicators import collect_indicators
from verity.inference.language import resolve_language, resolve_route
from verity.inference.models import ModelSpec, ModelStore
from verity.inference.predictor import predict_label
from verity.inference.preprocessing import normalize_message, validate_raw_input
from verity.preprocessing.smalltalk import (
    is_harmless_amharic_small_talk,
    is_harmless_small_talk,
)

SMALL_TALK_NOTE = (
    "This message looks like a normal greeting or short personal chat. "
    "The small-talk check marked it Safe, so the model was not needed. "
    "These are simple rules, not probabilities, and they do not prove fraud."
)


class VerityEngine:
    """Load approved saved models and analyze messages."""

    def __init__(
        self,
        models_dir: str | Path | None = None,
        model_paths: dict[str, str | Path] | None = None,
    ) -> None:
        self.models = ModelStore(models_dir=models_dir, overrides=model_paths)

    def predict(self, text: str, language: str = "auto", mode: str = "primary") -> dict:
        """Analyze one message and return a JSON-serializable result dictionary.

        language: 'auto' (script heuristic), 'en', or 'am'.
        mode: 'primary' only. One saved model is used for each language.
        """
        raw = validate_raw_input(text)
        selected_language = resolve_language(raw, language)
        normalized = normalize_message(raw, selected_language)
        result_mode, model_key = resolve_route(selected_language, mode)

        indicators, indicators_note = collect_indicators(normalized, selected_language)
        small_talk = not indicators and (
            (selected_language == "en" and is_harmless_small_talk(normalized))
            or (
                selected_language == "am"
                and is_harmless_amharic_small_talk(normalized)
            )
        )

        bundle = self.models.get(model_key)
        if small_talk:
            label = "safe" if selected_language == "en" else "ham"
            evidence = {
                "toward_prediction": [],
                "against_prediction": [],
                "note": SMALL_TALK_NOTE,
            }
        else:
            label = predict_label(bundle.pipeline, normalized, bundle.spec.expected_labels)
            evidence = build_model_evidence(
                bundle.pipeline, normalized, selected_language, label
            )

        return build_result(
            language=selected_language,
            mode=result_mode,
            label=label,
            model_spec=bundle.spec,
            evidence=evidence,
            indicators=indicators,
            indicators_note=indicators_note,
            small_talk=small_talk,
        )

    def model_spec(self, key: str) -> ModelSpec:
        """Return the registry entry for one model key."""
        return self.models._spec(key)  # noqa: SLF001 - small project accessor


def predict_message(
    text: str,
    language: str = "auto",
    mode: str = "primary",
    engine: VerityEngine | None = None,
) -> dict:
    """Convenience wrapper. Pass an engine to reuse loaded models."""
    return (engine or VerityEngine()).predict(text, language=language, mode=mode)
