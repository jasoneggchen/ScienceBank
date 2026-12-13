"""试卷预览的科目标签必须可编辑，并贯通页脚、导出与存档。"""
from pathlib import Path
import subprocess
import shutil

ROOT = Path(__file__).resolve().parents[1]
PAPER = (ROOT / "static/js/paper.js").read_text(encoding="utf-8")


def _section(source, start, end):
    offset = source.index(start)
    return source[offset:source.index(end, offset)]


def test_paper_subject_label_is_contenteditable_in_header():
    header = _section(PAPER, "function renderA4Header", "function ", ) if False else \
        PAPER[PAPER.index("function renderA4Header"):PAPER.index("function ", PAPER.index("function renderA4Header") + 10)]
    assert "canvas-meta-subject" in header, "头部科目应有可同步节点"
    assert "contenteditable=\"true\"" in header
    assert "updatePaperMeta('subject_label', this.innerText)" in header
    assert "paper-subject canvas-meta-subject" in header
    assert ">数 学</div>" not in header, "不能再硬编码不可编辑的'数 学'"


def test_left_meta_panel_has_subject_input():
    panel = _section(PAPER, "id=\"paperMetaDetails\"", "</section>")
    assert 'id="paperMetaSubjectLabel"' in panel
    assert "updatePaperMeta('subject_label', this.value)" in panel


def test_subject_label_syncs_canvas_and_input():
    sync = _section(PAPER, "function syncCanvasHeaderMeta", "window.updatePaperMeta = function")
    assert "key === 'subject_label'" in sync
    assert "querySelectorAll('.canvas-meta-subject')" in sync
    assert "getElementById('paperMetaSubjectLabel')" in sync
    upd = _section(PAPER, "window.updatePaperMeta = function", "// Reference metadata")
    assert "key === 'subject_label'" in upd


def test_subject_label_persists_in_store_and_exports():
    assert "subject_label: '数 学'" in PAPER, "meta 应有默认科目标签"
    assert "meta.subject_label = paper.subject_label || '数 学'" in PAPER, "载入试卷应恢复科目标签"
    # 四处导出 payload + 保存 + 快速导出都应携带 subject_label
    assert PAPER.count("subject_label: paperSubjectCompact(window.PaperStore.meta)") == 3  # pdf/word/bundle
    assert "subject_label: String(window.PaperStore.meta.subject_label || '数 学').replace(/\\s+/g, '')" in PAPER
    assert "subject_label: paperSubjectCompact({subject_label: paper.subject_label})" in PAPER


def test_subject_compact_and_footer_follow_subject():
    node = shutil.which("node")
    assert node, "Node is required"
    helpers = _section(PAPER, "function paperSubjectLabel(meta)", "window.paperSubjectCompact = paperSubjectCompact;") + \
        "window.paperSubjectCompact = paperSubjectCompact;"

    script = r"""
const assert=require('node:assert/strict');
const window={};
""" + helpers + r"""
assert.equal(paperSubjectLabel({subject_label:'数 学'}), '数 学');
assert.equal(paperSubjectLabel({}), '数 学');
assert.equal(paperSubjectLabel({subject_label:'  物 理  '}), '物 理');
assert.equal(paperSubjectCompact({subject_label:'数 学'}), '数学');
assert.equal(paperSubjectCompact({subject_label:'高 中 物 理'}), '高中物理');
assert.equal(paperSubjectCompact({}), '数学');
"""
    result = subprocess.run([node, "-"], input=script, capture_output=True, text=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr

    assert "paperSubjectCompact(meta))}试题第" in PAPER, "页脚应跟随科目标签"
    assert "数学试题第" not in PAPER, "不应残留硬编码数学页脚"
