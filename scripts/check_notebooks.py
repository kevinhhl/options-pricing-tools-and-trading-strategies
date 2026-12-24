#!/usr/bin/env python3
"""Execute the offline notebooks end-to-end and fail on any error.

Notebooks 00-04 are deterministic and offline (seeded where they use
Monte Carlo), so CI can re-execute them on every push. Notebook 05
fetches live quotes, so it is excluded here; making it reproducible
offline from a dated snapshot is a later roadmap iteration. Only
notebooks directly under ``Notebooks/`` are considered.

Executed copies are written to a temporary directory; the notebooks in
the repository are never modified by this check.

Usage:
    python scripts/check_notebooks.py [--root DIR] [--list]

Requires nbclient, nbformat and ipykernel (plus whatever the
notebooks themselves import, currently matplotlib).
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
from pathlib import Path

# Notebooks that need network access, with the reason they are skipped.
LIVE_NOTEBOOKS = {
    "05_Live_Data_MSFT.ipynb": "fetches live Yahoo Finance quotes",
}

DEFAULT_TIMEOUT_SECONDS = 600


def discover_notebooks(root: Path) -> list[Path]:
    """Offline notebooks to execute, in reading (filename) order."""
    notebook_dir = root / "Notebooks"
    return sorted(
        path
        for path in notebook_dir.glob("*.ipynb")
        if path.name not in LIVE_NOTEBOOKS
    )


def notebook_errors(notebook: dict) -> list[str]:
    """Error outputs (``ename: evalue``) from an executed notebook dict."""
    errors = []
    for cell in notebook.get("cells", []):
        for output in cell.get("outputs", []):
            if output.get("output_type") == "error":
                errors.append(
                    f"{output.get('ename', 'Error')}: "
                    f"{output.get('evalue', '')}"
                )
    return errors


def execute_notebook(path: Path, timeout: int = DEFAULT_TIMEOUT_SECONDS) -> float:
    """Execute one notebook in a real kernel; return runtime seconds.

    Raises RuntimeError listing the cell errors if execution fails.
    The executed notebook is written to a temporary directory only.
    """
    import nbformat
    from nbclient import NotebookClient

    notebook = nbformat.read(path, as_version=4)
    client = NotebookClient(
        notebook,
        timeout=timeout,
        kernel_name="python3",
        # Run with the notebook's directory as cwd so its
        # sys.path.insert(0, "..") finds the package at the repo root.
        resources={"metadata": {"path": str(path.parent)}},
    )
    start = time.monotonic()
    try:
        client.execute()
    except Exception as exc:  # CellExecutionError and friends
        errors = notebook_errors(notebook)
        detail = "; ".join(errors) if errors else str(exc)
        raise RuntimeError(f"{path.name}: {detail}") from exc
    runtime = time.monotonic() - start

    errors = notebook_errors(notebook)
    if errors:
        raise RuntimeError(f"{path.name}: {'; '.join(errors)}")

    with tempfile.TemporaryDirectory() as tmp:
        nbformat.write(notebook, Path(tmp) / path.name)
    return runtime


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="repository root (default: parent of scripts/)",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list the notebooks that would be executed, then exit",
    )
    args = parser.parse_args(argv)

    notebooks = discover_notebooks(args.root)
    for name, reason in sorted(LIVE_NOTEBOOKS.items()):
        print(f"skip {name} ({reason})")
    if args.list:
        for path in notebooks:
            print(f"check {path.relative_to(args.root)}")
        return 0
    if not notebooks:
        print("no offline notebooks found", file=sys.stderr)
        return 1

    failures = []
    total_start = time.monotonic()
    for path in notebooks:
        try:
            runtime = execute_notebook(path)
        except RuntimeError as exc:
            failures.append(str(exc))
            print(f"FAIL {path.name}: {exc}")
        else:
            print(f"ok   {path.name} ({runtime:.1f}s)")
    total = time.monotonic() - total_start
    print(
        f"{len(notebooks) - len(failures)}/{len(notebooks)} notebooks "
        f"executed with zero errors in {total:.1f}s"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
