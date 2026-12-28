"""Verity Streamlit application.

Thin interface over the saved-model prediction engine (VerityEngine).
It collects message input, calls local models on demand, and renders results
alongside transparent explanations, privacy notes, and limitations.
It never trains models, never loads test data, and never stores messages automatically.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from verity.inference import (  # noqa: E402
    InferenceError,
    InvalidInputError,
    ModelLoadError,
    ModelNotFoundError,
    UnsupportedLanguageError,
    UnsupportedModeError,
    VerityEngine,
)
from verity.inference.models import MODEL_SPECS  # noqa: E402
from verity.ui import presentation as P  # noqa: E402
from verity.ui.history import HistoryStore  # noqa: E402
from verity.ui.theme import APP_CSS, DARK_CSS  # noqa: E402

st.set_page_config(
    page_title="Verity — Message Scam Check",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_resource(show_spinner=False)
def get_engine() -> VerityEngine:
    """Load the engine once per Streamlit process. Models load lazily on first use."""
    models_dir = os.environ.get("VERITY_MODELS_DIR")
    if models_dir:
        return VerityEngine(models_dir=models_dir)
    return VerityEngine()


def get_history() -> HistoryStore:
    """Return a lightweight handle to the opt-in metadata-only SQLite store."""
    return HistoryStore()


def missing_models(engine: VerityEngine) -> list[str]:
    """Return display names of missing saved model files without loading them."""
    return [
        spec.display_name
        for key, spec in MODEL_SPECS.items()
        if not engine.models.path_for(key).is_file()
    ]


def init_state() -> None:
    """Initialize session-only state. Nothing here is written to disk."""
    defaults = {
        "last_result": None,
        "last_analysis": None,
        "language_choice": "auto",
        "mode_choice_auto": "primary",
        "mode_choice_en": "primary",
        "message_text": "",
        "editor_version": 0,
        "history_enabled": False,
        "dark_mode": False,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _remount_editor() -> None:
    """Increment the editor widget key after a programmatic text change."""
    st.session_state["editor_version"] = int(st.session_state.get("editor_version", 0)) + 1


def editor_changed_callback(version: int) -> None:
    """Sync edits from the mounted text area into canonical session state."""
    st.session_state["message_text"] = st.session_state.get(
        f"message_text_editor_{version}", ""
    )


def load_example_callback() -> None:
    """Populate the message box with a hand-written sample message."""
    example = P.EXAMPLES.get(st.session_state.get("example_choice"))
    if not example:
        return
    st.session_state["message_text"] = example["text"]
    st.session_state["language_choice"] = example["language"]
    if example["language"] == "en":
        st.session_state["mode_choice_en"] = "primary"
    st.session_state["last_result"] = None
    st.session_state["last_analysis"] = None
    _remount_editor()


def clear_message_callback() -> None:
    """Clear the message draft and last result from session memory."""
    st.session_state["message_text"] = ""
    st.session_state["last_result"] = None
    st.session_state["last_analysis"] = None
    _remount_editor()


def delete_history_callback() -> None:
    """Delete all opt-in history entries from the local SQLite database."""
    get_history().clear()


def history_opt_in_callback() -> None:
    """Mirror the opt-in toggle into a persistent session key."""
    st.session_state["history_enabled"] = bool(st.session_state.get("history_opt_in", False))


def toggle_theme_callback() -> None:
    """Switch between light and dark themes for this browser session."""
    st.session_state["dark_mode"] = not bool(st.session_state.get("dark_mode", False))


def render_result(result: dict, current_text: str, last_analysis: dict) -> None:
    """Render one complete prediction result with separated evidence panels."""
    stale_html = ""
    submitted = last_analysis.get("submitted_text")
    if submitted is not None and submitted != current_text:
        stale_html = (
            '<div class="v-stale-note">The message text has changed since this result was generated. '
            "Click Analyze message to refresh.</div>"
        )

    st.markdown(
        '<div id="results" class="v-result-wrap">'
        f"{stale_html}"
        '<div class="v-result-heading">Analysis result</div>'
        f"{P.result_header_html(result)}"
        f'{P.warnings_html(result.get("warnings", []), experimental=bool(result.get("experimental")))}'
        f'{P.summary_html(result.get("explanation", {}).get("summary", ""))}'
        "</div>",
        unsafe_allow_html=True,
    )

    explanation = result.get("explanation", {})
    with st.container(key="evidence_grid"):
        left, right = st.columns(2, gap="medium")
        with left:
            st.markdown(
                P.indicators_html(
                    explanation.get("indicators", []),
                    explanation.get("indicators_note", ""),
                    result.get("language", ""),
                ),
                unsafe_allow_html=True,
            )
        with right:
            st.markdown(
                P.evidence_html(
                    explanation.get("model_evidence", {}),
                    result.get("classification", {}).get("display", ""),
                ),
                unsafe_allow_html=True,
            )

    st.markdown(
        P.action_html(result.get("recommended_action", {}))
        + P.limitations_html(result.get("limitations", [])),
        unsafe_allow_html=True,
    )


def render_workspace(engine: VerityEngine) -> None:
    """Render the detection workspace immediately beneath the hero."""
    missing = missing_models(engine)
    if missing:
        st.error(
            "One or more saved model files are missing: "
            + ", ".join(missing)
            + ". Rebuild the missing artifacts before running analysis."
        )

    with st.container(key="detect_card"):
        current_text = st.session_state.get("message_text", "")
        state, status_message, count = P.input_status(current_text)
        counter_class = "v-counter"
        if count >= 10_000:
            counter_class += " bad"
        elif count >= 9_000:
            counter_class += " warn"

        st.markdown(
            '<div class="v-field-top">'
            '<div class="v-field-label">Message</div>'
            f'<div class="{counter_class}">{P.escape(P.counter_text(current_text))}</div>'
            "</div>",
            unsafe_allow_html=True,
        )

        editor_version = int(st.session_state.get("editor_version", 0))
        st.text_area(
            "Message",
            value=current_text,
            key=f"message_text_editor_{editor_version}",
            height=175,
            max_chars=10_000,
            placeholder="Paste an SMS, email, or chat message to examine…",
            label_visibility="collapsed",
            on_change=editor_changed_callback,
            args=(editor_version,),
        )
        st.markdown(
            f'<div class="v-status-text v-status-{P.escape(state)}">{P.escape(status_message)}</div>',
            unsafe_allow_html=True,
        )

        select_cols = st.columns(2, gap="medium")
        with select_cols[0]:
            language = st.selectbox(
                "Language",
                ["auto", "en", "am"],
                key="language_choice",
                format_func=lambda code: P.LANGUAGE_LABELS.get(code, code),
            )

        if language == "am":
            with select_cols[1]:
                st.markdown(
                    '<div class="v-mode-static">Experimental binary (ham / spam)</div>',
                    unsafe_allow_html=True,
                )
            mode = "primary"
            st.markdown(
                '<div class="v-am-notice">'
                "Amharic support is experimental and not validated for real-world scam detection. "
                "Three-class classification and rule-based indicators are not available for Amharic."
                "</div>",
                unsafe_allow_html=True,
            )
        else:
            mode_key = f"mode_choice_{language}"
            if mode_key not in st.session_state:
                st.session_state[mode_key] = "primary"
            mode_labels = {
                "auto": {
                    "primary": "Primary — English 3-class / Amharic binary",
                    "binary": "Binary — English simplified / Amharic binary",
                },
                "en": {
                    "primary": "Three-class — safe / spam / scam",
                    "binary": "Binary — scam / not scam",
                },
            }[language]
            with select_cols[1]:
                mode = st.selectbox(
                    "Model view",
                    ["primary", "binary"],
                    key=mode_key,
                    format_func=lambda value: mode_labels[value],
                )
            if language == "auto":
                st.caption(
                    "Auto-detect checks for Ethiopic characters. Choose English or Amharic explicitly when you know the language."
                )

        btn_cols = st.columns([3.2, 1], gap="small")
        with btn_cols[0]:
            analyze_clicked = st.button(
                "Analyze message",
                key="analyze_btn",
                type="primary",
                width="stretch",
                disabled=(state != "ready"),
            )
        with btn_cols[1]:
            st.button(
                "Clear",
                key="clear_btn",
                width="stretch",
                on_click=clear_message_callback,
            )

        st.markdown(
            '<div class="v-reassure"><span class="v-reassure-dot"></span>'
            "Processed locally on this device. Messages are not stored automatically.</div>",
            unsafe_allow_html=True,
        )

        st.markdown('<div class="v-sample-label">Try a sample message</div>', unsafe_allow_html=True)
        sample_cols = st.columns([3.6, 1], gap="small", vertical_alignment="bottom")
        with sample_cols[0]:
            st.selectbox(
                "Sample message",
                P.EXAMPLE_OPTIONS,
                index=None,
                placeholder="Select an example message…",
                key="example_choice",
                label_visibility="collapsed",
            )
        with sample_cols[1]:
            st.button(
                "Load",
                key="load_example_btn",
                width="stretch",
                on_click=load_example_callback,
            )

        if analyze_clicked and state == "ready":
            with st.spinner("Analyzing message locally…"):
                try:
                    result = engine.predict(current_text, language=language, mode=mode)
                except (ModelNotFoundError, ModelLoadError) as exc:
                    st.session_state["last_result"] = None
                    st.session_state["last_analysis"] = None
                    st.error(
                        "The saved model for this selection is missing or could not be loaded. "
                        "Rebuild the model artifacts and try again."
                    )
                    with st.expander("Technical details"):
                        st.code(str(exc))
                except (InvalidInputError, UnsupportedLanguageError, UnsupportedModeError) as exc:
                    st.session_state["last_result"] = None
                    st.session_state["last_analysis"] = None
                    st.error(f"This input cannot be analyzed: {exc}")
                except InferenceError as exc:
                    st.session_state["last_result"] = None
                    st.session_state["last_analysis"] = None
                    st.error("Analysis could not be completed. Try again with plain text.")
                    with st.expander("Technical details"):
                        st.code(str(exc))
                except Exception as exc:  # noqa: BLE001
                    st.session_state["last_result"] = None
                    st.session_state["last_analysis"] = None
                    st.error("An unexpected error occurred while analyzing the message.")
                    with st.expander("Technical details"):
                        st.code(f"{type(exc).__name__}: {exc}")
                else:
                    analyzed_at = datetime.now().astimezone().isoformat(timespec="seconds")
                    st.session_state["last_result"] = result
                    st.session_state["last_analysis"] = {
                        "submitted_text": current_text,
                        "requested_language": language,
                        "requested_mode": mode,
                        "analyzed_at": analyzed_at,
                    }
                    if st.session_state.get("history_enabled"):
                        try:
                            get_history().add_result(result, created_at=analyzed_at)
                        except Exception:  # noqa: BLE001
                            st.warning("Result is ready, but the optional history entry could not be saved.")
                    st.rerun()

    last_result = st.session_state.get("last_result")
    if last_result:
        render_result(
            last_result,
            current_text=st.session_state.get("message_text", ""),
            last_analysis=st.session_state.get("last_analysis") or {},
        )


def render_history_controls() -> None:
    """Quiet opt-in history controls under Privacy & Limitations."""
    store = get_history()
    count = store.count()
    opt_in = bool(st.session_state.get("history_enabled", False))
    with st.expander("Optional local history (off by default)"):
        st.toggle(
            "Save metadata-only history",
            key="history_opt_in",
            value=opt_in,
            on_change=history_opt_in_callback,
            help=(
                "Off by default. Stores timestamp, language, mode, label, risk category, "
                "and review flag locally in SQLite. Never stores message text."
            ),
        )
        st.markdown(
            f'<p class="v-privacy-status">Session history is <strong>{"ON" if opt_in else "OFF"}</strong>. '
            f"Saved metadata entries: <strong>{count}</strong>.</p>",
            unsafe_allow_html=True,
        )
        entries = store.list_recent(limit=5)
        if entries:
            st.markdown(P.history_html(entries), unsafe_allow_html=True)
        else:
            st.caption("No saved entries.")
        st.button(
            "Delete all stored history",
            key="delete_history_page_btn",
            on_click=delete_history_callback,
            disabled=(count == 0),
        )


def render_header() -> None:
    """Render single-row header: logo left, nav links centered, theme toggle right."""
    dark_mode = bool(st.session_state.get("dark_mode", False))
    with st.container(key="top_bar"):
        nav_col, theme_col = st.columns([10, 1], vertical_alignment="center")
        with nav_col:
            st.markdown(P.shell_header_html(), unsafe_allow_html=True)
        with theme_col:
            st.button(
                ":material/light_mode:" if dark_mode else ":material/dark_mode:",
                key="theme_toggle_btn",
                on_click=toggle_theme_callback,
                help="Switch to light theme" if dark_mode else "Switch to dark theme",
            )


def render_footer(engine: VerityEngine) -> None:
    """Quiet footer with model readiness and copyright."""
    missing = missing_models(engine)
    total = len(MODEL_SPECS)
    if missing:
        dot = '<span class="v-footer-dot missing"></span>'
        status = f"{total - len(missing)} of {total} models found"
    else:
        dot = '<span class="v-footer-dot"></span>'
        status = f"{total} of {total} saved models ready"
    st.markdown(
        '<footer class="v-footer-wrap">'
        f'<div class="v-footer">{dot}<span>{P.escape(status)}</span>'
        '<span class="v-footer-sep">·</span><span>Local inference</span>'
        '<span class="v-footer-sep">·</span><span>No automatic storage</span>'
        '<span class="v-footer-sep">·</span><span>No probability scores</span></div>'
        '<div class="v-copyright">&copy; 2026 Verity. All rights reserved.</div>'
        "</footer>",
        unsafe_allow_html=True,
    )


def main() -> None:
    init_state()
    css = APP_CSS + (DARK_CSS if st.session_state.get("dark_mode", False) else "")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    engine = get_engine()

    # Keep evidence row constrained to the same 780px column as the workspace card.
    st.markdown(
        "<style>.st-key-evidence_grid { max-width: 780px; margin: 0 auto; }</style>",
        unsafe_allow_html=True,
    )

    render_header()
    st.markdown(P.hero_html(), unsafe_allow_html=True)
    render_workspace(engine)
    st.markdown(P.how_it_works_section_html(), unsafe_allow_html=True)
    st.markdown(P.about_section_html(), unsafe_allow_html=True)
    st.markdown(P.privacy_and_limitations_html(), unsafe_allow_html=True)
    render_history_controls()
    render_footer(engine)


main()
