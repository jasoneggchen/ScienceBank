"""知识点 picker 按题库管理/智能组卷的科目筛选映射到教材版本（P/C）。"""
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
EDITOR = (ROOT / "static/js/editor.js").read_text(encoding="utf-8")
PAPER = (ROOT / "static/js/paper.js").read_text(encoding="utf-8")


def section(source, start, end):
    offset = source.index(start)
    return source[offset:source.index(end, offset)]


VERSION_HELPERS = section(
    EDITOR,
    "function knowledgePointVersion()",
    "function knowledgePointName(code)",
)


def run_js(checks, extra=""):
    node = shutil.which("node")
    assert node, "Node is required for isolated state checks"
    result = subprocess.run(
        [node, "-"], input=("const assert=require('node:assert/strict');\n"
         + extra + "\n" + VERSION_HELPERS + "\n(async()=>{\n" + checks
         + "\n})().catch(error=>{console.error(error);process.exitCode=1;});"), encoding="utf-8",
        capture_output=True, text=True, cwd=ROOT,
    )
    assert result.returncode == 0, result.stderr + result.stdout


COMMON = """
const window={activeCurriculumVersion:'B',MathBankSubjects:{SUBJECT_DEFAULT_VERSION:{math:'A',physics:'P',chemistry:'C'}}};
const document={getElementById:id=>id==='filterSubject'?{value:documentSubject}:null};
let documentSubject='';
"""


def test_paper_picker_version_follows_subject():
    run_js(r"""
      window.PaperStore={filters:{subject:''}};
      assert.equal(knowledgePointVersionForKind('paper'),'B','数学/全部科目沿用全局版本');
      window.PaperStore.filters.subject='math';
      assert.equal(knowledgePointVersionForKind('paper'),'B','数学仍用全局版本');
      window.PaperStore.filters.subject='physics';
      assert.equal(knowledgePointVersionForKind('paper'),'P','物理→P');
      window.PaperStore.filters.subject='chemistry';
      assert.equal(knowledgePointVersionForKind('paper'),'C','化学→C');
      assert.equal(knowledgePointVersionForKind('edit'),'B','编辑器 picker 不受筛选科目影响');
    """, COMMON)


def test_bank_picker_version_follows_subject():
    run_js(r"""
      assert.equal(knowledgePointVersionForKind('bank'),'B','未选科目沿用全局版本');
      documentSubject='physics';assert.equal(knowledgePointVersionForKind('bank'),'P');
      documentSubject='chemistry';assert.equal(knowledgePointVersionForKind('bank'),'C');
      documentSubject='math';assert.equal(knowledgePointVersionForKind('bank'),'B');
    """, COMMON)


def test_curriculum_tree_follows_selected_subject():
    run_js(r"""
      window.paperSubjectTree={'必修一':{'1. 运动的描述':[]}};
      window.systemMetadata={curriculum:{'必修一':{'1. 集合':[]}}};
      assert.deepEqual(knowledgePointCurriculumForKind('paper'),window.paperSubjectTree,'物理教材树');
      assert.deepEqual(knowledgePointCurriculumForKind('bank'),window.systemMetadata.curriculum,'未选科目用全局树');
      assert.deepEqual(knowledgePointCurriculumForKind('edit'),window.systemMetadata.curriculum);
    """, COMMON)


def test_subject_change_reloads_catalog_and_clears_points():
    block = section(PAPER, "window.onPaperSubjectChange = function (value)", "window.clearPaperFilters")
    assert 'loadKnowledgePointCatalog(false, version)' in block, "切换科目应重新加载对应版本目录"
    assert "setFilter('paper', {knowledge_point_codes: []" in block, "切换科目应清空上一科目的知识点"
    assert "(value === 'physics' || value === 'chemistry')" in block, "仅物理/化学映射到 P/C"

    bank_block = section(EDITOR, "window.onBankSubjectChange = function (value)", "// Load and List Saved Questions")
    assert "loadKnowledgePointCatalog(false, knowledgePointVersionForKind('bank'))" in bank_block, \
        "题库管理切换科目应重新加载对应版本目录"
    assert "setFilter('bank', {knowledge_point_codes: []" in bank_block, "题库管理切换科目应清空知识点"
