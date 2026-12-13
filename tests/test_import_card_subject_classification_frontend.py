"""待导入题卡的科目分类必须按题目科目选择教材目录树。"""
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
IMPORT = (ROOT / "static/js/import.js").read_text(encoding="utf-8")


def _section(source, start, end):
    offset = source.index(start)
    return source[offset:source.index(end, offset)]


HELPERS = _section(
    IMPORT,
    "// 待导入题目的分类必须按题目所属科目使用对应教材目录树",
    "function parsedQuestionNeedsClassificationReview",
)

PREAMBLE = r"""
const assert = require('node:assert/strict');
const window = { MathBankSubjects: {
  SUBJECT_VERSIONS: {math:['A'], physics:['P'], chemistry:['C']},
  SUBJECT_DEFAULT_VERSION: {math:'A', physics:'P', chemistry:'C'}
}};
let parsedQuestionsData = [];
window.categoryTree = {'必修一': {'集合': ['集合的概念']}};
window.MathBankDocumentImportSession = {saveSoon(){}, refreshCatalogs(){}};
"""


def run_js(checks, extra=""):
    node = shutil.which("node")
    assert node, "Node is required"
    source = PREAMBLE + "\n" + HELPERS + "\n" + extra + "\n(async()=>{\n" + checks + "\n})().catch(e=>{console.error(e);process.exitCode=1;});"
    result = subprocess.run([node, "-"], input=source, capture_output=True, text=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr + result.stdout


def test_subject_selector_and_tree_drive_classification():
    run_js(r"""
      // 数学：使用当前启用的 categoryTree
      assert.equal(parsedClassificationSubject(null, {subject:'math'}), 'math');
      assert.deepEqual(Object.keys(parsedClassificationCatalog('math')), ['必修一']);

      // 物理/化学题：加载各自教材目录后才参与分类校验
      let physicsTree = parsedClassificationCatalog('physics');
      assert.deepEqual(Object.keys(physicsTree), [], '预设尚未加载时物理目录为空');
      window.parsedSubjectTrees.physics = {'必修一': {'运动的描述': ['质点 参考系']}};
      physicsTree = parsedClassificationCatalog('physics');
      assert.ok(physicsTree['必修一']['运动的描述'], '物理目录来自 P 预设');

      const physicsValues = {subject:'physics', category_compulsory:'必修一',
        category_chapter:'运动的描述', category_knowledge:'质点 参考系'};
      assert.equal(parsedClassificationProblem(physicsValues), '', '物理分类在物理目录有效');
      const mathValues = {...physicsValues, subject:'math'};
      assert.equal(parsedClassificationProblem(mathValues), 'chapter', '物理章节在数学目录无效');

      // 卡上的科目选择器决定分类科目
      const card = {querySelector(sel){
        if(sel === '.card-subject') return {value:'chemistry'};
        if(sel === '.card-compulsory') return {value:'必修一'};
        if(sel === '.card-chapter') return {value:'运动的描述'};
        if(sel === '.card-knowledge') return {value:'质点 参考系'};
        return null;
      }};
      const values = parsedClassificationValues(card, {subject:'physics'});
      assert.equal(values.subject, 'chemistry', '科目选择器优先于题目原科目');
    """)


def test_subject_is_part_of_catalog_signature():
    run_js(r"""
      window.parsedSubjectTrees.physics = {'必修一': {'运动的描述': ['质点 参考系']}};
      const mathSig = parsedClassificationCatalogSignature('math');
      const physicsSig = parsedClassificationCatalogSignature('physics');
      assert.ok(mathSig);
      assert.ok(physicsSig);
      assert.notEqual(mathSig, physicsSig, '不同科目目录必须使用不同签名');
      const changed = parsedClassificationCatalogSignature('physics');
      assert.equal(physicsSig, changed, '同科目同目录签名稳定');
    """)
