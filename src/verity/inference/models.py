"""Saved model registry and loading for the prediction engine.

Models are saved scikit-learn pipelines (features + classifier). This module
loads them lazily, validates their structure and class labels, and caches them.
It never fits or changes a model, and it never loads training or test data.

Class ordering: the saved 3-class pipeline stores classes as
['safe', 'scam', 'spam'] (not the report label order ['safe', 'spam', 'scam']).
We therefore check the SET of class names and always use the label string
returned by the pipeline. No positional assumptions are made.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib

from verity.config import MODELS_DIR
from verity.inference.errors import InferenceError, ModelLoadError, ModelNotFoundError


@dataclass(frozen=True)
class ModelSpec:
    key: str
    language: str
    mode: str
    relative_path: str
    display_name: str
    role: str
    expected_labels: tuple[str, ...]
    experimental: bool = False


MODEL_SPECS: dict[str, ModelSpec] = {
    "en_three_class": ModelSpec(
        key="en_three_class",
        language="en",
        mode="three_class",
        relative_path="final/final_3class.joblib",
        display_name="English three-class model (safe / spam / scam)",
        role="primary",
        expected_labels=("safe", "spam", "scam"),
    ),
    "en_binary": ModelSpec(
        key="en_binary",
        language="en",
        mode="binary",
        relative_path="final/final_binary.joblib",
        display_name="English binary model (scam / not scam)",
        role="simplified",
        expected_labels=("not_scam", "scam"),
    ),
    "am_experimental": ModelSpec(
        key="am_experimental",
        language="am",
        mode="experimental_binary",
        relative_path="amharic/final_amharic.joblib",
        display_name="Amharic experimental binary model (ham / spam)",
        role="experimental",
        expected_labels=("ham", "spam"),
        experimental=True,
    ),
}


@dataclass
class ModelBundle:
    spec: ModelSpec
    path: Path
    pipeline: Any


def validate_pipeline(pipeline: Any, spec: ModelSpec, path: Path) -> None:
    """Check that a loaded object is a usable TF-IDF linear pipeline.

    Raises ModelLoadError with a clear message when the file is not a valid
    saved model for this slot.
    """
    try:
        named_steps = pipeline.named_steps
    except Exception as exc:  # noqa: BLE001 - any malformed object is a load error
        raise ModelLoadError(
            f"The file for {spec.display_name} is not a scikit-learn pipeline: {path}"
        ) from exc
    if not isinstance(named_steps, dict):
        raise ModelLoadError(f"The file for {spec.display_name} is not a usable pipeline: {path}")

    missing_steps = [name for name in ("features", "clf") if name not in named_steps]
    if missing_steps:
        raise ModelLoadError(
            f"Saved model for {spec.display_name} is missing pipeline steps {missing_steps}: {path}"
        )

    vectorizer = named_steps["features"]
    classifier = named_steps["clf"]
    for attribute in ("transform", "get_feature_names_out"):
        if not callable(getattr(vectorizer, attribute, None)):
            raise ModelLoadError(
                f"Saved feature step for {spec.display_name} has no {attribute}(): {path}"
            )
    if not callable(getattr(classifier, "predict", None)):
        raise ModelLoadError(f"Saved classifier for {spec.display_name} has no predict(): {path}")
    if not hasattr(classifier, "classes_"):
        raise ModelLoadError(f"Saved classifier for {spec.display_name} has no classes_: {path}")
    if not hasattr(classifier, "coef_"):
        raise ModelLoadError(
            f"Saved classifier for {spec.display_name} has no linear coefficients for explanations: {path}"
        )

    try:
        classes = tuple(str(label) for label in classifier.classes_)
    except Exception as exc:  # noqa: BLE001
        raise ModelLoadError(f"Saved classifier for {spec.display_name} has invalid classes_: {path}") from exc

    if len(classes) != len(spec.expected_labels) or set(classes) != set(spec.expected_labels):
        raise ModelLoadError(
            f"Unexpected classes in saved model for {spec.display_name}: {list(classes)}. "
            f"Expected exactly {list(spec.expected_labels)}."
        )


def load_bundle(spec: ModelSpec, path: Path) -> ModelBundle:
    """Load one saved model file and validate it."""
    if not path.is_file():
        raise ModelNotFoundError(
            f"Saved model file not found for {spec.display_name}: {path}"
        )
    try:
        pipeline = joblib.load(path)
    except Exception as exc:  # noqa: BLE001 - corrupted files raise many error types
        raise ModelLoadError(
            f"Could not load saved model for {spec.display_name} from {path}: "
            f"{type(exc).__name__}: {exc}"
        ) from exc
    validate_pipeline(pipeline, spec, path)
    return ModelBundle(spec=spec, path=path, pipeline=pipeline)


class ModelStore:
    """Lazy loader and cache for the approved saved models."""

    def __init__(
        self,
        models_dir: str | Path | None = None,
        overrides: dict[str, str | Path] | None = None,
    ) -> None:
        self.models_dir = Path(models_dir) if models_dir is not None else MODELS_DIR
        self._overrides = {str(key): Path(value) for key, value in (overrides or {}).items()}
        unknown = set(self._overrides) - set(MODEL_SPECS)
        if unknown:
            raise InferenceError(f"Unknown model key(s) in overrides: {sorted(unknown)}")
        self._cache: dict[str, ModelBundle] = {}

    def _spec(self, key: str) -> ModelSpec:
        if key not in MODEL_SPECS:
            raise InferenceError(f"Unknown model key: {key!r}")
        return MODEL_SPECS[key]

    def path_for(self, key: str) -> Path:
        spec = self._spec(key)
        if key in self._overrides:
            return self._overrides[key]
        return self.models_dir / spec.relative_path

    def get(self, key: str) -> ModelBundle:
        """Return the cached bundle, loading and validating it on first use."""
        if key in self._cache:
            return self._cache[key]
        spec = self._spec(key)
        bundle = load_bundle(spec, self.path_for(key))
        self._cache[key] = bundle
        return bundle

    def clear(self) -> None:
        self._cache.clear()
