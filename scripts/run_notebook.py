"""Execute a notebook in place from the project root.

Usage:
    python scripts/run_notebook.py notebooks/01_eda_english.ipynb
"""

from __future__ import annotations

import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python scripts/run_notebook.py <notebook path>")
        return 2
    nb_path = Path(argv[1])
    if not nb_path.is_absolute():
        nb_path = ROOT / nb_path
    if not nb_path.exists():
        print(f"Notebook not found: {nb_path}")
        return 1

    nb = nbformat.read(nb_path, as_version=4)
    client = NotebookClient(
        nb,
        timeout=600,
        kernel_name="python3",
        resources={"metadata": {"path": str(ROOT)}},
    )
    client.execute()
    nbformat.write(nb, nb_path)
    print(f"Executed and saved: {nb_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
