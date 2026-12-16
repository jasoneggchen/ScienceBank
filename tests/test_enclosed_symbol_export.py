"""Export-only fallback for enclosed scoring labels and safe XeLaTeX decoding.

Run directly with any Python 3.10+ (no pytest required):
    python -B tests/test_enclosed_symbol_export.py
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import mathbank.paper_helper as paper_helper  # noqa: E402
from mathbank.geometry_symbols import normalize_school_math_symbols  # noqa: E402


def test_prose_enclosed_labels_use_export_font_command():
    result = normalize_school_math_symbols("得分 ⑪ ⑫ ⑬", target="latex")
    assert r"\mathbankenclosedfont{⑪}" in result
    assert r"\mathbankenclosedfont{⑫}" in result
    assert r"\mathbankenclosedfont{⑬}" in result


def test_authored_math_keeps_its_enclosed_characters():
    inline = normalize_school_math_symbols(r"$x_{⑪}$ 与 ⑭", target="latex")
    assert r"$x_{⑪}$" in inline
    assert r"\mathbankenclosedfont{⑭}" in inline
    environment = normalize_school_math_symbols(
        r"\begin{equation}x=⑪\end{equation} ⑮", target="latex")
    assert r"\begin{equation}x=⑪\end{equation}" in environment
    assert r"\mathbankenclosedfont{⑮}" in environment
    text_group = normalize_school_math_symbols(
        r"$$v\qquad\text{--------⑯}\qquad（1 分）$$", target="latex")
    assert r"\text{--------\mathbankenclosedfont{⑯}}" in text_group


def test_word_export_keeps_native_enclosed_characters():
    assert normalize_school_math_symbols("得分 ⑪", target="word") == "得分 ⑪"


def test_wrap_is_idempotent():
    source = r"\mathbankenclosedfont{⑪}"
    assert normalize_school_math_symbols(source, target="latex") == source


def test_build_latex_document_declares_conditional_symbol_font():
    source = pathlib.Path(paper_helper.__file__).read_text(encoding="utf-8")
    assert r"\providecommand{\mathbankenclosedfont}[1]{#1}" in source
    assert r"\IfFontExistsTF{Segoe UI Symbol}" in source


def test_xelatex_capture_uses_explicit_utf8_decoding():
    class FakeCompleted:
        args = ["xelatex"]
        returncode = 0
        stdout = "ok"
        stderr = ""

    captured = {}

    def fake_run(*args, **kwargs):
        captured.update(kwargs)
        return FakeCompleted()

    original = paper_helper.subprocess.run
    paper_helper.subprocess.run = fake_run
    try:
        result = paper_helper._run_xelatex(
            ["xelatex"], cwd=".", env={}, timeout=1,
        )
    finally:
        paper_helper.subprocess.run = original
    assert result.returncode == 0
    assert captured["text"] is True
    assert captured["encoding"] == "utf-8"
    assert captured["errors"] == "replace"



if __name__ == "__main__":
    tests = [value for name, value in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")
    print(f"All {len(tests)} tests passed")
