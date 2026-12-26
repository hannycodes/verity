"""Verity prediction engine: orchestration of the inference layers.

Flow for every prediction:
  1. Validate input (type, Unicode, empty, length limit).
  2. Select the language ('en', 'am', or auto script heuristic).
  3. Normalize text with the shared function for that language.
  4. Route to the correct saved model (English primary/binary or Amharic experimental).
  5. Predict the class label using the normalized text only.
  6. Build word-level model evidence (Day 3 linear explainer).
  7. Collect rule-based indicators (separate from model evidence).
  8. Format the result with risk category, action, warnings, and limitations.

The engine never fits models, never changes splits, and never loads test data.
"""

from __future__ import annotations

from pathlib import Path

from verity.inference.errors import InvalidInputError  # noqa: F401  (re-exported convenience)
from verity.inference.explain import build_model_evidence
from verity.inference.formatter import build_result
from verity.inference.indicators import collect_indicators
from verity.inference.language import resolve_language, resolve_route
from verity.inference.models import ModelSpec, ModelStore
from verity.inference.predictor import predict_label
from verity.inference.preprocessing import normalize_message, validate_raw_input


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
        mode: 'primary' (English three-class; Amharic experimental binary),
              'three_class' (English only), or 'binary' (English binary;
              Amharic experimental binary).
        """
        raw = validate_raw_input(text)
        selected_language = resolve_language(raw, language)
        normalized = normalize_message(raw, selected_language)
        result_mode, model_key = resolve_route(selected_language, mode)

        bundle = self.models.get(model_key)
        label = predict_label(bundle.pipeline, normalized, bundle.spec.expected_labels)
        evidence = build_model_evidence(
            bundle.pipeline, normalized, selected_language, label
        )
        indicators, indicators_note = collect_indicators(normalized, selected_language)
        return build_result(
            language=selected_language,
            mode=result_mode,
            label=label,
            model_spec=bundle.spec,
            evidence=evidence,
            indicators=indicators,
            indicators_note=indicators_note,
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
