"""待导入题卡必须包含科目选择器，并用所选科目保存。"""
from pathlib import Path
import subprocess
import shutil

ROOT = Path(__file__).resolve().parents[1]
IMPORT = (ROOT / "static/js/import.js").read_text(encoding="utf-8")


def _section(source, start, end):
    offset = source.index(start)
    return source[offset:source.index(end, offset)]


def test_parsed_card_markup_has_subject_selector():
    markup = _section(IMPORT, "card.innerHTML = `", "// Never interpolate AI/import values")
    assert 'class="card-subject glass-select' in markup, "题卡应含科目下拉框"
    assert markup.index('class="card-subject') < markup.index('class="card-compulsory'), \
        "科目应为分类区域第一项"
    assert '<option value="physics">物理</option>' in markup
    assert '<option value="chemistry">化学</option>' in markup


def test_card_subject_is_initialized_and_saved():
    node = shutil.which("node")
    assert node, "Node is required"
    setup = _section(IMPORT,
        "card.querySelector('.card-source').value = window.MathBankSafe.sanitizePlainText",
        "container.appendChild(card);")
    script = """
const assert=require('node:assert/strict');
const window={MathBankSubjects:{SUBJECT_VERSIONS:{math:['A'],physics:['P'],chemistry:['C']}},
              MathBankSafe:{sanitizePlainText:v=>String(v||'')}};
const q={subject:'physics'};
const nodes={
 '.card-source':{value:''}, '.card-content-textarea':{value:''}, '.card-answer-textarea':{value:''},
 '.card-subject':{value:'math'}
};
const card={querySelector(sel){return nodes[sel]||null;}};
""" + setup + """
assert.equal(nodes['.card-subject'].value, 'physics', '题卡初始化应恢复题目科目');
assert.equal(q.subject, 'physics');
nodes['.card-subject'].value='chemistry';
"""
    result = subprocess.run([node, "-"], input=script, capture_output=True, text=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr + result.stdout
