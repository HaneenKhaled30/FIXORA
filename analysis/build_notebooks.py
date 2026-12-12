"""Build Jupyter notebooks (.ipynb) from the '# %%' cell scripts, WITH executed outputs (text and figures).

Usage (project root):  python analysis/build_notebooks.py
Needs only the standard library plus the packages the scripts already use (no jupyter / nbformat required).
Cells are executed in one shared namespace, in order. Figures are the PNG files that save_fig() wrote.
"""
import base64
import contextlib
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
(ROOT / "notebooks").mkdir(exist_ok=True)


def split_cells(text):
    parts = re.split(r"^# %%(.*)$", text, flags=re.M)
    cells = []
    for i in range(1, len(parts), 2):
        head, body = parts[i].strip(), parts[i + 1].strip("\n")
        if head.startswith("[markdown]"):
            md = "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in body.splitlines())
            cells.append(("markdown", md))
        else:
            if head:
                cells.append(("markdown", f"## {head}"))
            cells.append(("code", body))
    return cells


def build(script, out):
    ns = {"__name__": "__nb__"}
    cwd_before = Path.cwd()
    import os
    os.chdir(ROOT)
    nb_cells, count = [], 0
    for kind, src in split_cells(Path(script).read_text(encoding="utf-8")):
        if kind == "markdown":
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": src.splitlines(True)})
            continue
        count += 1
        buf, before = io.StringIO(), len(ns.get("_SAVED", []))
        with contextlib.redirect_stdout(buf):
            exec(compile(src, f"{script}:cell{count}", "exec"), ns)
        outputs = []
        if buf.getvalue():
            outputs.append({"output_type": "stream", "name": "stdout", "text": buf.getvalue().splitlines(True)})
        for p in ns.get("_SAVED", [])[before:]:
            outputs.append({"output_type": "display_data", "metadata": {},
                            "data": {"image/png": base64.b64encode(Path(p).read_bytes()).decode(), "text/plain": ["<Figure>"]}})
        nb_cells.append({"cell_type": "code", "metadata": {}, "execution_count": count, "outputs": outputs,
                         "source": src.splitlines(True)})
    nb = {"cells": nb_cells, "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python"}}}
    Path(out).write_text(json.dumps(nb, indent=1), encoding="utf-8")
    os.chdir(cwd_before)
    print(f"{out}: {count} code cells executed")


if __name__ == "__main__":
    build(ROOT / "analysis" / "stage4_eda.py", ROOT / "notebooks" / "stage4_eda.ipynb")
    build(ROOT / "mining" / "stage5_mining.py", ROOT / "notebooks" / "stage5_mining.ipynb")
