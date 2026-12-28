"""CSS for the Verity Streamlit interface.

Stille-inspired aesthetic: warm ivory paper, subtle square-grid background,
delicate borders, serif display typography, and muted sage/forest-green accents.
All styling is local; no external fonts, images, or scripts are loaded.
"""

APP_CSS = r"""
:root {
  /* Core palette */
  --v-bg: #F8F7F2;
  --v-surface: #FFFFFF;
  --v-surface-alt: #F1EFE7;
  --v-text: #292B29;
  --v-body: #4F524A;
  --v-muted: #777970;
  --v-faint: #8A8C83;
  --v-border: #E8E5DC;
  --v-border-strong: #D9D5C9;

  /* Muted sage / forest-green accents */
  --v-accent: #738675;
  --v-accent-dark: #455C49;
  --v-accent-darker: #36493A;
  --v-accent-soft: #ECEFEA;
  --v-accent-border: #D2DAD3;

  /* Risk tones (calm, readable, paper-safe) */
  --v-low: #455C49;
  --v-low-bg: #EFF2ED;
  --v-low-border: #D4DDD2;
  --v-medium: #7A633C;
  --v-medium-bg: #F6F1E6;
  --v-medium-border: #E2D7C0;
  --v-high: #844540;
  --v-high-bg: #F7ECEA;
  --v-high-border: #E4CECB;
  --v-review: #5E5064;
  --v-review-bg: #F0EDF2;
  --v-review-border: #DAD2DF;

  /* Streamlit variable alignment */
  --st-primary-color: #455C49;
  --st-link-color: #455C49;
}

*, *::before, *::after {
  box-sizing: border-box;
}

html, body {
  max-width: 100%;
  overflow-x: clip;
  scroll-behavior: smooth;
}

html, body, [class*="css"] {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  color: var(--v-text);
}

/* Smooth scrolling and strict viewport containment inside Streamlit wrappers */
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
  scroll-behavior: smooth;
  max-width: 100% !important;
  overflow-x: clip !important;
}

/* Display serif stack (100% local, zero external requests) */
.v-brand-name,
.v-hero h1,
.v-section-head h2,
.v-result-class,
.v-action-panel h3,
.v-step-card h3,
.v-model-card h3,
.v-info-card h3 {
  font-family: "Iowan Old Style", "Palatino Linotype", "Book Antiqua", Georgia, "Times New Roman", serif;
  font-weight: 400;
  letter-spacing: -0.015em;
}

/* Subtle graph-paper / square-grid background */
.stApp {
  background-color: var(--v-bg);
  background-image:
    linear-gradient(to right, rgba(41, 43, 41, 0.036) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(41, 43, 41, 0.036) 1px, transparent 1px);
  background-size: 32px 32px;
  color: var(--v-text);
}

/* Hide default Streamlit chrome so custom header sits cleanly at the top */
[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stAppDeployButton"],
[data-testid="stDecoration"],
[data-testid="stHeaderActionElements"],
#MainMenu,
footer {
  display: none !important;
  height: 0 !important;
  visibility: hidden !important;
}

.stApp p, .stApp li, .stApp label {
  color: var(--v-body);
}

::selection {
  background: #DCE4DC;
  color: var(--v-text);
}

.block-container,
[data-testid="stMainBlockContainer"] {
  width: 100% !important;
  max-width: 960px !important;
  min-width: 0 !important;
  margin-left: auto !important;
  margin-right: auto !important;
  padding-top: 0.75rem !important;
  padding-left: 1.75rem !important;
  padding-right: 1.75rem !important;
  padding-bottom: 3rem !important;
  box-sizing: border-box !important;
}

[data-testid="stVerticalBlock"],
[data-testid="stElementContainer"],
[data-testid="stHorizontalBlock"],
[data-testid="stColumn"] {
  min-width: 0 !important;
  max-width: 100% !important;
  box-sizing: border-box !important;
}

[data-testid="stSelectbox"],
[data-testid="stSelectbox"] > div,
[data-baseweb="select"] {
  max-width: 100% !important;
  min-width: 0 !important;
}

section[id],
div[id] {
  scroll-margin-top: 1.5rem;
}

/* Allow mobile nav dropdown to render cleanly without clipping */
[data-testid="stMarkdownContainer"] {
  overflow: visible;
  width: 100%;
  max-width: 100%;
}

/* ---------- Header & Navigation (Single Horizontal Row) ---------- */
.st-key-top_bar {
  width: 100%;
  border-bottom: 1px solid var(--v-border);
  padding: 0.55rem 0;
  position: relative;
  z-index: 60;
}

.st-key-top_bar [data-testid="stHorizontalBlock"] {
  display: flex !important;
  flex-direction: row !important;
  flex-wrap: nowrap !important;
  align-items: center !important;
  gap: 0.75rem !important;
  min-height: 42px !important;
}

.st-key-top_bar [data-testid="stColumn"] {
  display: flex !important;
  flex-direction: row !important;
  align-items: center !important;
  min-height: 42px !important;
  padding: 0 !important;
  margin: 0 !important;
}

.st-key-top_bar [data-testid="stColumn"] > div,
.st-key-top_bar [data-testid="stVerticalBlock"],
.st-key-top_bar [data-testid="stElementContainer"],
.st-key-top_bar [data-testid="stMarkdown"],
.st-key-top_bar [data-testid="stMarkdownContainer"] {
  display: flex !important;
  flex-direction: row !important;
  align-items: center !important;
  flex: 1 1 auto !important;
  width: 100% !important;
  min-width: 0 !important;
  gap: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}

.st-key-top_bar [data-testid="stColumn"]:last-child {
  flex: 0 0 auto !important;
  width: auto !important;
  min-width: fit-content !important;
  justify-content: flex-end !important;
}

.st-key-top_bar [data-testid="stColumn"]:last-child > div,
.st-key-top_bar [data-testid="stColumn"]:last-child [data-testid="stVerticalBlock"],
.st-key-top_bar [data-testid="stColumn"]:last-child [data-testid="stElementContainer"] {
  flex: 0 0 auto !important;
  width: auto !important;
  justify-content: flex-end !important;
}

.st-key-top_bar [data-testid="stColumn"]:first-child {
  flex: 1 1 0% !important;
  width: 100% !important;
  min-width: 0 !important;
}

.v-header {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 1.25rem;
  width: 100%;
  min-height: 42px;
  padding: 0;
  border-bottom: none;
  position: relative;
  z-index: 50;
}

.v-brand {
  justify-self: start;
  display: inline-flex;
  flex-direction: row;
  align-items: center;
  gap: 0.55rem;
  text-decoration: none !important;
  color: var(--v-text) !important;
  flex-shrink: 0;
  line-height: 1;
}

.v-brand:hover .v-brand-mark {
  color: var(--v-accent);
}

.v-brand-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: auto;
  height: auto;
  padding: 0;
  border: none;
  background: transparent;
  color: var(--v-accent-dark);
  transition: color 0.2s ease;
  flex-shrink: 0;
}

.v-brand-name {
  color: var(--v-text);
  font-size: 1.38rem;
  font-weight: 600;
  letter-spacing: 0.005em;
  line-height: 1;
}

.st-key-theme_toggle_btn,
.st-key-theme_toggle_btn > div {
  display: flex !important;
  justify-content: flex-end !important;
  align-items: center !important;
  margin: 0 !important;
  padding: 0 !important;
}

.st-key-theme_toggle_btn button {
  min-height: 34px !important;
  height: 34px !important;
  width: 34px !important;
  padding: 0 !important;
  margin: 0 !important;
  border-radius: 999px !important;
  border: 1px solid var(--v-border-strong) !important;
  background: var(--v-surface) !important;
  color: var(--v-muted) !important;
  font-size: 1rem !important;
  line-height: 1 !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
}

.st-key-theme_toggle_btn button [data-testid="stIconMaterial"],
.st-key-theme_toggle_btn button .material-symbols-rounded {
  font-size: 19px !important;
  line-height: 1 !important;
}

.st-key-theme_toggle_btn button:hover:not(:disabled) {
  border-color: var(--v-accent) !important;
  color: var(--v-text) !important;
  background: var(--v-surface-alt) !important;
}

.v-nav {
  justify-self: center;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  gap: 1.9rem;
  flex-shrink: 0;
  margin: 0;
  padding: 0;
}

.v-nav a,
.v-nav a:visited {
  color: var(--v-muted) !important;
  text-decoration: none !important;
  font-size: 0.9rem;
  font-weight: 400;
  line-height: 1;
  white-space: nowrap;
  padding: 0.25rem 0;
  border-bottom: 1px solid transparent;
  transition: color 0.2s ease, border-color 0.2s ease;
}

.v-nav a:hover {
  color: var(--v-accent-dark) !important;
  border-bottom-color: var(--v-accent);
}

/* Mobile menu (pure HTML details/summary, no JS required) */
.v-mobile-menu {
  display: none;
  grid-column: 3;
  justify-self: end;
  position: relative;
  flex-shrink: 0;
}

.v-mobile-menu > summary {
  list-style: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 8px;
  border: 1px solid var(--v-border-strong);
  background: var(--v-surface);
  color: var(--v-text);
  cursor: pointer;
  transition: border-color 0.2s ease, background 0.2s ease;
}

.v-mobile-menu > summary::-webkit-details-marker {
  display: none;
}

.v-mobile-menu > summary:hover,
.v-mobile-menu[open] > summary {
  border-color: var(--v-accent);
  background: var(--v-surface-alt);
}

.v-mobile-drawer {
  position: absolute;
  right: 0;
  top: calc(100% + 0.5rem);
  min-width: 190px;
  display: flex;
  flex-direction: column;
  padding: 0.45rem;
  background: var(--v-surface);
  border: 1px solid var(--v-border-strong);
  border-radius: 10px;
  box-shadow: 0 10px 28px rgba(41, 43, 41, 0.08);
  z-index: 200;
}

.v-mobile-drawer a,
.v-mobile-drawer a:visited {
  display: block;
  padding: 0.6rem 0.8rem;
  border-radius: 6px;
  text-decoration: none !important;
  color: var(--v-text) !important;
  font-size: 0.9rem;
  transition: background 0.15s ease, color 0.15s ease;
}

.v-mobile-drawer a:hover {
  background: var(--v-surface-alt);
  color: var(--v-accent-dark) !important;
}

/* ---------- Hero ---------- */
.v-hero {
  width: 100%;
  max-width: 680px;
  margin: 0 auto !important;
  padding: 2.9rem 0.5rem 1.95rem 0.5rem;
  text-align: center !important;
}

.v-hero-label,
.v-section-kicker,
.v-info-kicker {
  color: var(--v-accent);
  font-size: 0.7rem;
  font-weight: 500;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.v-hero h1,
[data-testid="stMarkdownContainer"] .v-hero h1 {
  margin: 0.7rem auto 0.85rem auto !important;
  color: var(--v-text);
  font-size: clamp(2rem, 4.6vw, 3.1rem);
  line-height: 1.14;
  letter-spacing: -0.02em;
  font-weight: 400;
  text-align: center !important;
  padding: 0 !important;
}

.v-hero-copy,
[data-testid="stMarkdownContainer"] .v-hero p {
  max-width: 34rem !important;
  margin: 0 auto !important;
  color: var(--v-muted);
  font-size: 1.05rem;
  line-height: 1.65;
  font-weight: 400;
  text-align: center !important;
}

/* ---------- Section Headings ---------- */
.v-section {
  width: 100%;
  margin-top: 3.4rem;
  padding-top: 2.2rem;
  border-top: 1px solid var(--v-border);
}

.v-section-head {
  width: 100%;
  max-width: 620px;
  margin: 0 auto 1.6rem auto !important;
  text-align: center !important;
}

.v-section-head h2,
[data-testid="stMarkdownContainer"] .v-section-head h2 {
  color: var(--v-text);
  font-size: clamp(1.5rem, 3vw, 2rem);
  font-weight: 400;
  line-height: 1.22;
  margin: 0.45rem auto 0.5rem auto !important;
  text-align: center !important;
  padding: 0 !important;
}

.v-section-head p,
[data-testid="stMarkdownContainer"] .v-section-head p {
  color: var(--v-muted);
  font-size: 0.96rem;
  line-height: 1.65;
  margin: 0 auto !important;
  max-width: 38rem !important;
  text-align: center !important;
}

/* ---------- Detection Workspace Card ---------- */
.st-key-detect_card {
  width: 100% !important;
  max-width: 780px !important;
  margin-left: auto !important;
  margin-right: auto !important;
  background: var(--v-surface);
  border: 1px solid var(--v-border);
  border-radius: 12px;
  padding: 1.85rem 2rem 1.6rem 2rem;
  box-shadow: 0 2px 10px rgba(41, 43, 41, 0.03);
  box-sizing: border-box !important;
}

.v-field-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 1rem;
  margin-bottom: 0.45rem;
}

.v-field-label {
  color: var(--v-text);
  font-size: 0.8rem;
  font-weight: 500;
  letter-spacing: 0.03em;
}

.v-counter {
  color: var(--v-muted);
  font-size: 0.76rem;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.v-counter.warn { color: var(--v-medium); }
.v-counter.bad { color: var(--v-high); }

.v-status-text {
  font-size: 0.78rem;
  line-height: 1.5;
  margin: 0.35rem 0 0.9rem 0;
}

.v-status-ready { color: var(--v-accent-dark); }
.v-status-empty { color: var(--v-muted); }
.v-status-invalid { color: var(--v-high); }

.v-reassure {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  margin: 0.85rem 0 0 0;
  color: var(--v-muted);
  font-size: 0.78rem;
  line-height: 1.5;
}

.v-reassure-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--v-accent);
  flex: 0 0 auto;
}

.v-am-notice {
  margin: 0.35rem 0 0.85rem 0;
  padding: 0.65rem 0.85rem;
  border-radius: 8px;
  border: 1px solid var(--v-review-border);
  background: var(--v-review-bg);
  color: var(--v-review);
  font-size: 0.82rem;
  line-height: 1.55;
}

.v-sample-label {
  color: var(--v-muted);
  font-size: 0.72rem;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  margin: 1rem 0 0.35rem 0;
  padding-top: 0.95rem;
  border-top: 1px solid var(--v-border);
}

/* Form controls */
[data-testid="stTextArea"] label { display: none; }

[data-testid="stTextArea"] textarea {
  background: var(--v-bg) !important;
  color: var(--v-text) !important;
  border: 1px solid var(--v-border-strong) !important;
  border-radius: 8px !important;
  font-size: 0.96rem !important;
  line-height: 1.65 !important;
  padding: 1rem 1.1rem !important;
  caret-color: var(--v-accent-dark);
  box-shadow: none !important;
  transition: border-color 0.2s ease, background 0.2s ease, box-shadow 0.2s ease !important;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif;
}

[data-testid="stTextArea"] textarea::placeholder {
  color: var(--v-faint) !important;
}

[data-testid="stTextArea"] textarea:focus {
  background: var(--v-surface) !important;
  border-color: var(--v-accent-dark) !important;
  box-shadow: 0 0 0 3px rgba(115, 134, 117, 0.14) !important;
}

[data-testid="stSelectbox"] label p {
  color: var(--v-text);
  font-size: 0.78rem;
  font-weight: 500;
}

[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  background: var(--v-surface);
  border-color: var(--v-border-strong);
  border-radius: 8px;
  color: var(--v-text);
  min-height: 2.55rem;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

[data-testid="stSelectbox"] div[data-baseweb="select"] > div:hover,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within {
  border-color: var(--v-accent-dark);
}

[data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within {
  box-shadow: 0 0 0 3px rgba(115, 134, 117, 0.12);
}

[data-baseweb="popover"],
[data-baseweb="popover"] [role="listbox"],
[data-baseweb="menu"] {
  background: var(--v-surface) !important;
  border-color: var(--v-border-strong) !important;
  border-radius: 8px !important;
  box-shadow: 0 6px 20px rgba(41, 43, 41, 0.08) !important;
}

[data-baseweb="menu"] li:hover,
[role="option"]:hover,
[role="option"][aria-selected="true"] {
  background: var(--v-surface-alt) !important;
  color: var(--v-text) !important;
}

.v-mode-static {
  display: flex;
  align-items: center;
  min-height: 2.55rem;
  margin-top: 1.65rem;
  padding: 0.45rem 0.85rem;
  border-radius: 8px;
  border: 1px solid var(--v-review-border);
  background: var(--v-review-bg);
  color: var(--v-review);
  font-size: 0.84rem;
}

/* Buttons */
.stButton > button {
  border-radius: 8px;
  border: 1px solid var(--v-border-strong);
  background: var(--v-surface);
  color: var(--v-text);
  font-weight: 500;
  font-size: 0.88rem;
  min-height: 2.55rem;
  box-shadow: none;
  transition: background 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}

.stButton > button p {
  color: inherit !important;
  font-weight: 500;
}

.stButton > button:hover:not(:disabled) {
  border-color: var(--v-accent);
  color: var(--v-accent-dark);
  background: var(--v-surface-alt);
}

.stButton > button[kind="primary"],
[data-testid="stBaseButton-primary"] {
  background: var(--v-accent-dark) !important;
  border: 1px solid var(--v-accent-dark) !important;
  color: #FFFFFF !important;
  box-shadow: none !important;
}

.stButton > button[kind="primary"]:hover:not(:disabled),
[data-testid="stBaseButton-primary"]:hover:not(:disabled) {
  background: var(--v-accent-darker) !important;
  border-color: var(--v-accent-darker) !important;
  color: #FFFFFF !important;
}

.stButton > button[kind="primary"]:disabled,
[data-testid="stBaseButton-primary"]:disabled {
  background: var(--v-border) !important;
  border-color: var(--v-border) !important;
  color: var(--v-faint) !important;
}

.stButton > button:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.st-key-analyze_btn button,
.st-key-load_example_btn button,
.st-key-clear_btn button {
  width: 100% !important;
}

[data-testid="stCaptionContainer"] p {
  color: var(--v-muted);
  font-size: 0.76rem;
  line-height: 1.5;
}

[data-testid="stToggle"] label p {
  color: var(--v-text);
  font-size: 0.88rem;
  font-weight: 500;
}

[data-testid="stExpander"] {
  max-width: 780px;
  margin: 1rem auto 0 auto;
  background: var(--v-surface);
  border: 1px solid var(--v-border);
  border-radius: 10px;
}

[data-testid="stExpander"] summary {
  color: var(--v-text);
  font-size: 0.88rem;
  font-weight: 500;
}

[data-testid="stCode"],
[data-testid="stCodeBlock"],
pre, code {
  color: var(--v-text);
  background-color: var(--v-surface-alt);
  border-radius: 4px;
  font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
}

[data-testid="stCodeBlock"] span {
  background: transparent !important;
}

/* ---------- Result Block ---------- */
.v-result-wrap {
  max-width: 780px;
  margin: 2rem auto 0 auto;
}

.v-result-heading {
  margin: 0 0 0.7rem 0.1rem;
  color: var(--v-accent);
  font-size: 0.7rem;
  font-weight: 500;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.v-result {
  padding: 1.65rem 1.8rem 1.5rem 1.8rem;
  border-radius: 12px;
  border: 1px solid var(--v-border);
  border-left: 4px solid var(--v-low);
  background: var(--v-surface);
  box-shadow: 0 2px 8px rgba(41, 43, 41, 0.03);
}

.v-risk-low { border-left-color: var(--v-low); background: var(--v-low-bg); border-color: var(--v-low-border); }
.v-risk-medium { border-left-color: var(--v-medium); background: var(--v-medium-bg); border-color: var(--v-medium-border); }
.v-risk-high { border-left-color: var(--v-high); background: var(--v-high-bg); border-color: var(--v-high-border); }
.v-risk-needs_review { border-left-color: var(--v-review); background: var(--v-review-bg); border-color: var(--v-review-border); }

.v-result-kicker {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
  font-size: 0.68rem;
  font-weight: 600;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.v-risk-low .v-result-kicker { color: var(--v-low); }
.v-risk-medium .v-result-kicker { color: var(--v-medium); }
.v-risk-high .v-result-kicker { color: var(--v-high); }
.v-risk-needs_review .v-result-kicker { color: var(--v-review); }

.v-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
}

.v-experimental-badge {
  display: inline-block;
  padding: 0.15rem 0.5rem;
  border-radius: 999px;
  border: 1px solid var(--v-review-border);
  background: var(--v-surface);
  color: var(--v-review);
  font-size: 0.62rem;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.v-result-main {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1.5rem;
  margin-top: 0.75rem;
}

.v-result-label {
  color: var(--v-muted);
  font-size: 0.66rem;
  text-transform: uppercase;
  letter-spacing: 0.12em;
}

.v-result-class {
  color: var(--v-text);
  font-size: clamp(1.8rem, 4vw, 2.3rem);
  line-height: 1.12;
  margin: 0.2rem 0 0.3rem 0;
  font-weight: 400;
}

.v-result-risk {
  color: var(--v-body);
  font-size: 0.94rem;
  margin: 0;
}

.v-result-mode {
  flex: 0 0 auto;
  padding: 0.28rem 0.65rem;
  border-radius: 999px;
  border: 1px solid var(--v-border-strong);
  background: var(--v-surface);
  color: var(--v-body);
  font-size: 0.74rem;
}

.v-result-desc {
  color: var(--v-body);
  line-height: 1.65;
  font-size: 0.92rem;
  margin: 0.85rem 0 1.05rem 0;
}

.v-result-meta {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.9rem;
  padding-top: 0.95rem;
  border-top: 1px solid rgba(41, 43, 41, 0.1);
}

.v-meta-label {
  color: var(--v-muted);
  font-size: 0.64rem;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  margin-bottom: 0.2rem;
}

.v-meta-value {
  color: var(--v-text);
  font-size: 0.84rem;
  line-height: 1.45;
  overflow-wrap: anywhere;
}

.v-result-model {
  color: var(--v-muted);
  font-size: 0.74rem;
  margin-top: 0.85rem;
}

.v-stale-note {
  margin: 0 0 0.85rem 0;
  padding: 0.65rem 0.9rem;
  border-radius: 8px;
  border: 1px solid var(--v-medium-border);
  background: var(--v-medium-bg);
  color: var(--v-medium);
  font-size: 0.82rem;
}

/* Alerts */
.v-alert {
  border-radius: 10px;
  padding: 0.95rem 1.1rem;
  margin: 0.9rem 0;
  border: 1px solid var(--v-border-strong);
  background: var(--v-surface-alt);
}

.v-alert-exp {
  border-color: var(--v-review-border);
  background: var(--v-review-bg);
}

.v-alert-warn {
  border-color: var(--v-medium-border);
  background: var(--v-medium-bg);
}

.v-alert-head {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: var(--v-text);
  font-size: 0.86rem;
  font-weight: 500;
  margin-bottom: 0.45rem;
}

.v-alert-icon {
  display: inline-grid;
  place-items: center;
  width: 19px;
  height: 19px;
  border-radius: 50%;
  background: var(--v-accent-dark);
  color: #FFFFFF;
  font-size: 0.72rem;
  font-weight: 600;
  flex-shrink: 0;
}

.v-alert-exp .v-alert-icon { background: var(--v-review); }
.v-alert-warn .v-alert-icon { background: var(--v-medium); }

.v-alert ul {
  margin: 0;
  padding-left: 1.2rem;
  color: var(--v-body);
  font-size: 0.84rem;
  line-height: 1.6;
}

/* Summary / Evidence / Action Panels */
.v-summary-card,
.v-panel,
.v-info-card,
.v-step-card,
.v-model-card {
  background: var(--v-surface);
  border: 1px solid var(--v-border);
  border-radius: 10px;
}

.v-summary-card {
  padding: 1.2rem 1.35rem;
  margin: 0.9rem 0;
}

.v-summary-card .v-section-kicker {
  margin-bottom: 0.4rem;
}

.v-summary-card p {
  color: var(--v-body);
  font-size: 0.9rem;
  line-height: 1.68;
  margin: 0;
}

.v-evidence-row {
  max-width: 780px;
  margin: 0 auto;
}

.v-panel {
  padding: 1.2rem 1.35rem;
  height: 100%;
  margin-bottom: 0.9rem;
}

.v-panel-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.7rem;
  margin-bottom: 0.25rem;
}

.v-panel-title {
  color: var(--v-text);
  font-size: 0.92rem;
  font-weight: 500;
}

.v-panel-tag {
  color: var(--v-accent-dark);
  font-size: 0.62rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  padding: 0.16rem 0.48rem;
  border-radius: 999px;
  border: 1px solid var(--v-accent-border);
  background: var(--v-accent-soft);
}

.v-panel-sub {
  color: var(--v-muted);
  font-size: 0.79rem;
  line-height: 1.5;
  margin-bottom: 0.85rem;
}

.v-indicator {
  border: 1px solid var(--v-border);
  background: var(--v-bg);
  border-radius: 8px;
  padding: 0.6rem 0.75rem;
  margin-bottom: 0.5rem;
}

.v-indicator-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
}

.v-ind-badge {
  padding: 0.14rem 0.45rem;
  border-radius: 999px;
  background: var(--v-accent-soft);
  border: 1px solid var(--v-accent-border);
  color: var(--v-accent-dark);
  font-size: 0.62rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.v-ind-desc {
  color: var(--v-text);
  font-size: 0.82rem;
  line-height: 1.45;
}

.v-matches {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
  margin-top: 0.4rem;
}

.v-match {
  display: inline-block;
  padding: 0.12rem 0.42rem;
  border-radius: 4px;
  background: var(--v-surface);
  border: 1px solid var(--v-border-strong);
  color: var(--v-text);
  font-size: 0.72rem;
  overflow-wrap: anywhere;
}

.v-empty {
  padding: 0.65rem 0.8rem;
  border-radius: 8px;
  border: 1px dashed var(--v-border-strong);
  color: var(--v-muted);
  font-size: 0.81rem;
  background: var(--v-bg);
}

.v-note {
  color: var(--v-muted);
  font-size: 0.74rem;
  line-height: 1.55;
  margin: 0.85rem 0 0 0;
  padding-top: 0.7rem;
  border-top: 1px solid var(--v-border);
}

.v-evidence-col { margin-top: 0.7rem; }

.v-evidence-label {
  color: var(--v-body);
  font-size: 0.75rem;
  font-weight: 500;
  margin-bottom: 0.4rem;
}

.v-evidence-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.32rem;
}

.v-evidence-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  border-radius: 999px;
  padding: 0.2rem 0.55rem;
  border: 1px solid transparent;
  max-width: 100%;
}

.v-chip-pos { background: var(--v-low-bg); border-color: var(--v-low-border); }
.v-chip-neg { background: var(--v-surface-alt); border-color: var(--v-border-strong); }

.v-chip-word {
  color: var(--v-text);
  font-size: 0.78rem;
  overflow-wrap: anywhere;
}

.v-chip-value {
  color: var(--v-low);
  font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
  font-size: 0.69rem;
}

.v-chip-neg .v-chip-value { color: var(--v-muted); }

.v-action-panel {
  max-width: 780px;
  margin: 0.9rem auto;
}

.v-action-panel h3 {
  color: var(--v-text);
  font-size: 1.12rem;
  margin: 0.3rem 0 0.6rem 0;
}

.v-steps {
  margin: 0;
  padding-left: 1.2rem;
  color: var(--v-body);
  font-size: 0.88rem;
  line-height: 1.65;
}

.v-steps li { margin-bottom: 0.35rem; }
.v-steps li::marker { color: var(--v-accent-dark); }

.v-limits {
  max-width: 780px;
  margin: 0.9rem auto 0 auto;
  border-left: 2px solid var(--v-border-strong);
  padding: 0.25rem 0 0.25rem 1rem;
}

.v-limits-title {
  color: var(--v-body);
  font-size: 0.78rem;
  font-weight: 500;
  margin-bottom: 0.35rem;
}

.v-limits ul {
  margin: 0;
  padding-left: 1rem;
  color: var(--v-muted);
  font-size: 0.79rem;
  line-height: 1.6;
}

/* ---------- Website Info Sections ---------- */
.v-steps-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1rem;
  margin-bottom: 1.15rem;
}

.v-step-card {
  padding: 1.35rem 1.35rem 1.3rem 1.35rem;
}

.v-step-num {
  color: var(--v-accent);
  font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
  font-size: 0.72rem;
  letter-spacing: 0.08em;
  margin-bottom: 0.45rem;
}

.v-step-card h3 {
  color: var(--v-text);
  font-size: 1.06rem;
  margin: 0 0 0.45rem 0;
}

.v-step-card p {
  color: var(--v-body);
  font-size: 0.85rem;
  line-height: 1.62;
  margin: 0;
}

.v-model-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1rem;
}

.v-model-card {
  padding: 1.35rem 1.35rem 1.25rem 1.35rem;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.v-model-card-exp {
  background: var(--v-review-bg);
  border-color: var(--v-review-border);
}

.v-model-badge {
  display: inline-block;
  align-self: flex-start;
  padding: 0.16rem 0.5rem;
  border-radius: 999px;
  font-size: 0.62rem;
  font-weight: 500;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  background: var(--v-accent-soft);
  border: 1px solid var(--v-accent-border);
  color: var(--v-accent-dark);
}

.v-model-badge-exp {
  background: var(--v-surface);
  border-color: var(--v-review-border);
  color: var(--v-review);
}

.v-model-card h3 {
  color: var(--v-text);
  font-size: 1.08rem;
  margin: 0.15rem 0 0 0;
}

.v-model-card p {
  color: var(--v-body);
  font-size: 0.84rem;
  line-height: 1.6;
  margin: 0;
}

.v-model-spec {
  margin-top: auto;
  padding-top: 0.7rem;
  border-top: 1px solid var(--v-border);
  color: var(--v-muted);
  font-size: 0.76rem;
  line-height: 1.5;
}

.v-model-card-exp .v-model-spec {
  border-top-color: var(--v-review-border);
}

.v-info-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
}

.v-info-card {
  padding: 1.5rem 1.6rem;
}

.v-info-kicker {
  margin-bottom: 0.45rem;
}

.v-info-card h3 {
  color: var(--v-text);
  font-size: 1.15rem;
  margin: 0 0 0.65rem 0;
}

.v-info-card p {
  color: var(--v-body);
  font-size: 0.88rem;
  line-height: 1.65;
  margin: 0 0 0.6rem 0;
}

.v-info-card p:last-child {
  margin-bottom: 0;
}

.v-bullets {
  margin: 0.25rem 0 0 0;
  padding-left: 1.15rem;
  color: var(--v-body);
  font-size: 0.87rem;
  line-height: 1.66;
}

.v-bullets li { margin-bottom: 0.45rem; }
.v-bullets li:last-child { margin-bottom: 0; }
.v-bullets strong { color: var(--v-text); font-weight: 500; }

.v-lang-row {
  display: flex;
  gap: 0.75rem;
  align-items: flex-start;
  padding: 0.65rem 0;
  border-top: 1px solid var(--v-border);
  color: var(--v-body);
  font-size: 0.86rem;
  line-height: 1.58;
}

.v-lang-row strong { color: var(--v-text); font-weight: 500; }

.v-lang-code {
  flex: 0 0 auto;
  min-width: 32px;
  text-align: center;
  border-radius: 5px;
  padding: 0.16rem 0.35rem;
  background: var(--v-accent-soft);
  border: 1px solid var(--v-accent-border);
  color: var(--v-accent-dark);
  font-size: 0.64rem;
  font-weight: 600;
  letter-spacing: 0.06em;
}

.v-lang-am {
  background: var(--v-review-bg);
  border-color: var(--v-review-border);
  color: var(--v-review);
}

.v-info-foot {
  color: var(--v-muted) !important;
  font-size: 0.78rem !important;
  margin-top: 0.7rem !important;
}

.v-info-card code {
  color: var(--v-accent-dark);
  background: var(--v-accent-soft);
  border-radius: 4px;
  padding: 0.08rem 0.3rem;
  font-size: 0.78rem;
}

/* ---------- History ---------- */
.v-history-list {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  margin: 0.75rem 0;
}

.v-history-row {
  padding: 0.55rem 0.75rem;
  border: 1px solid var(--v-border);
  border-radius: 8px;
  background: var(--v-bg);
}

.v-history-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.7rem;
}

.v-history-label {
  color: var(--v-text);
  font-size: 0.84rem;
  font-weight: 500;
}

.v-history-risk {
  font-size: 0.62rem;
  font-weight: 500;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  padding: 0.14rem 0.45rem;
  border-radius: 999px;
  border: 1px solid transparent;
}

.v-risk-dot-low { color: var(--v-low); background: var(--v-low-bg); border-color: var(--v-low-border); }
.v-risk-dot-medium { color: var(--v-medium); background: var(--v-medium-bg); border-color: var(--v-medium-border); }
.v-risk-dot-high { color: var(--v-high); background: var(--v-high-bg); border-color: var(--v-high-border); }
.v-risk-dot-needs_review { color: var(--v-review); background: var(--v-review-bg); border-color: var(--v-review-border); }

.v-history-meta {
  color: var(--v-muted);
  font-size: 0.72rem;
  margin-top: 0.2rem;
}

.v-privacy-status {
  color: var(--v-body);
  font-size: 0.86rem;
  margin: 0.25rem 0 0.4rem 0;
}

.v-privacy-status strong { color: var(--v-text); }

/* ---------- Footer ---------- */
.v-footer-wrap {
  margin: 3rem auto 0 auto;
  padding-top: 1.35rem;
  border-top: 1px solid var(--v-border);
  text-align: center;
}

.v-footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
  gap: 0.6rem;
  margin: 0;
  padding: 0;
  border-top: none;
  color: var(--v-muted);
  font-size: 0.76rem;
  text-align: center;
}

.v-copyright {
  margin-top: 0.55rem;
  color: var(--v-faint);
  font-size: 0.73rem;
  letter-spacing: 0.01em;
}

.v-footer-sep { color: var(--v-border-strong); }

.v-footer-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--v-accent-dark);
  display: inline-block;
}

.v-footer-dot.missing { background: var(--v-high); }

[data-testid="stAlert"] {
  border-radius: 8px;
}

/* ---------- Responsive ---------- */
@media (max-width: 880px) {
  .v-steps-grid,
  .v-model-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .v-result-meta {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 720px) {
  .block-container,
  [data-testid="stMainBlockContainer"] {
    padding-left: 1rem !important;
    padding-right: 1rem !important;
    padding-top: 0.5rem !important;
  }
  .st-key-top_bar {
    padding: 0.35rem 0;
  }
  .v-header {
    min-height: 44px;
    padding: 0;
    gap: 0.75rem;
  }
  .v-nav {
    display: none !important;
  }
  .v-mobile-menu {
    display: block !important;
  }
  .v-hero {
    padding: 2rem 0.15rem 1.45rem 0.15rem;
  }
  .v-hero h1,
  [data-testid="stMarkdownContainer"] .v-hero h1 {
    font-size: 1.95rem !important;
  }
  .v-hero-copy,
  [data-testid="stMarkdownContainer"] .v-hero p {
    font-size: 0.96rem !important;
  }
  .st-key-detect_card {
    padding: 1.25rem 1.05rem 1.15rem 1.05rem !important;
  }
  .v-steps-grid,
  .v-model-grid,
  .v-info-grid,
  .v-result-meta {
    grid-template-columns: 1fr;
  }
  .v-result-main {
    flex-direction: column;
    gap: 0.75rem;
  }
  .v-section {
    margin-top: 2.4rem;
    padding-top: 1.7rem;
  }
}
"""

DARK_CSS = r"""
:root {
  /* Quiet charcoal-sage dark palette (Stille-inspired night mode) */
  --v-bg: #181A18;
  --v-surface: #202320;
  --v-surface-alt: #272B27;
  --v-text: #ECEBE4;
  --v-body: #C9C8BF;
  --v-muted: #9D9F95;
  --v-faint: #7E8077;
  --v-border: #323631;
  --v-border-strong: #424740;

  /* Muted sage accents tuned for dark background contrast */
  --v-accent: #8DA590;
  --v-accent-dark: #A5BCAA;
  --v-accent-darker: #B8CEBC;
  --v-accent-soft: #263028;
  --v-accent-border: #3B4A3E;

  /* Risk tones (calm, readable on dark charcoal) */
  --v-low: #93B096;
  --v-low-bg: #1F2821;
  --v-low-border: #344437;
  --v-medium: #C9B182;
  --v-medium-bg: #2B261C;
  --v-medium-border: #4A3F2B;
  --v-high: #D18F89;
  --v-high-bg: #2C201F;
  --v-high-border: #4D3533;
  --v-review: #B8A5C2;
  --v-review-bg: #27222B;
  --v-review-border: #42394A;

  --st-primary-color: #6B856E;
  --st-link-color: #A5BCAA;
}

.stApp {
  background-color: var(--v-bg) !important;
  background-image:
    linear-gradient(to right, rgba(236, 235, 228, 0.038) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(236, 235, 228, 0.038) 1px, transparent 1px) !important;
  color: var(--v-text) !important;
}

::selection {
  background: #354538;
  color: var(--v-text);
}

.st-key-detect_card,
.v-result {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.28);
}

.v-mobile-drawer {
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
}

[data-testid="stTextArea"] textarea {
  background: #1B1D1B !important;
  color: var(--v-text) !important;
  border-color: var(--v-border-strong) !important;
}

[data-testid="stTextArea"] textarea:focus {
  background: #232623 !important;
  border-color: var(--v-accent) !important;
  box-shadow: 0 0 0 3px rgba(141, 165, 144, 0.16) !important;
}

[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  background: #1B1D1B !important;
  border-color: var(--v-border-strong) !important;
  color: var(--v-text) !important;
}

[data-testid="stSelectbox"] div[data-baseweb="select"] svg {
  fill: var(--v-muted) !important;
}

[data-baseweb="popover"],
[data-baseweb="popover"] [role="listbox"],
[data-baseweb="menu"] {
  background: #232623 !important;
  border-color: var(--v-border-strong) !important;
  color: var(--v-text) !important;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45) !important;
}

[data-baseweb="menu"] li,
[role="option"] {
  color: var(--v-text) !important;
  background: #232623 !important;
}

[data-baseweb="menu"] li:hover,
[role="option"]:hover,
[role="option"][aria-selected="true"] {
  background: #2E342E !important;
  color: var(--v-text) !important;
}

.stButton > button {
  background: var(--v-surface-alt) !important;
  border-color: var(--v-border-strong) !important;
  color: var(--v-text) !important;
}

.stButton > button:hover:not(:disabled) {
  background: #303630 !important;
  border-color: var(--v-accent) !important;
  color: var(--v-text) !important;
}

.stButton > button[kind="primary"],
[data-testid="stBaseButton-primary"] {
  background: #556E59 !important;
  border: 1px solid #556E59 !important;
  color: #F5F5F0 !important;
}

.stButton > button[kind="primary"]:hover:not(:disabled),
[data-testid="stBaseButton-primary"]:hover:not(:disabled) {
  background: #648069 !important;
  border-color: #648069 !important;
  color: #FFFFFF !important;
}

.stButton > button[kind="primary"]:disabled,
[data-testid="stBaseButton-primary"]:disabled {
  background: #2B302B !important;
  border-color: #363C35 !important;
  color: #70736B !important;
}

.st-key-theme_toggle_btn button {
  background: var(--v-surface) !important;
  border-color: var(--v-border-strong) !important;
  color: var(--v-body) !important;
}

[data-testid="stExpander"],
[data-testid="stExpander"] details {
  background: var(--v-surface) !important;
  border-color: var(--v-border) !important;
}

[data-testid="stExpander"] summary:hover {
  color: var(--v-accent-dark) !important;
}

.v-alert-icon {
  color: #181A18;
}

.v-result-meta {
  border-top-color: rgba(236, 235, 228, 0.1);
}

.v-match,
.v-empty,
.v-indicator {
  background: #1B1D1B;
  border-color: var(--v-border-strong);
}

.v-model-badge-exp,
.v-experimental-badge {
  background: #1E1A22;
}
"""
