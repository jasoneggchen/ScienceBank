"""导入中心：解析完成后按试卷科目自动逐题 AI 分类并填入题卡。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMPORT = (ROOT / "static/js/import.js").read_text(encoding="utf-8")
INDEX = (ROOT / "static/index.html").read_text(encoding="utf-8")


def _section(source, start, end):
    offset = source.index(start)
    return source[offset:source.index(end, offset)]


def test_auto_classify_toggle_default_on():
    # 导入选项提供开关，默认勾选；文案说明按试卷科目、逐题、可修改
    idx = INDEX.index('id="importAutoClassify"')
    snippet = INDEX[idx:idx + 500]
    assert "checked" in snippet
    assert "解析后自动对每道题 AI 分类" in INDEX
    assert "所选试卷科目" in snippet
    assert "逐题消耗 AI 用量" in snippet


def test_should_auto_classify_helper():
    assert "function shouldAutoClassifyAfterParse()" in IMPORT
    assert "window.shouldAutoClassifyAfterParse" in IMPORT


def test_process_async_auto_classify_core_contract():
    fn = _section(IMPORT, "async function processAsyncAutoClassify", "window.processAsyncAutoClassify")
    # 入参含试卷科目、代次守卫
    assert "processAsyncAutoClassify(questions, subject" in fn
    assert "generation === parsedQuestionsGeneration && questions === parsedQuestionsData" in fn
    # 确保科目教材树加载后再级联填入
    assert "ensureParsedSubjectTree(classifySubject" in fn
    # 固定使用试卷科目调用分类接口（而非编辑器科目）
    assert "formData.append('subject', classifySubject)" in fn
    assert "fetch('/api/ai/classify'" in fn
    # 内容快照防覆盖：分类期间被修改的题跳过
    assert "parsedSourceReviewSnapshot(idx, q) !== snapshots[idx]" in fn
    # 并发控制
    assert "MAX_CONCURRENCY = 3" in fn
    assert "await Promise.all(workers)" in fn


def test_apply_result_fills_card_fields():
    fn = _section(IMPORT, "const applyResultToCard", "async function worker")
    # 题型、教材位置、知识点写入题卡
    assert ".card-qtype" in fn and "formToType(data.question_form)" in fn
    assert ".card-compulsory" in fn and ".card-chapter" in fn and ".card-knowledge" in fn
    assert "data.placement_valid !== false" in fn  # 不可靠定位不污染教材位置
    assert "q.knowledge_points = merged" in fn
    assert "renderParsedKnowledgePoints(card, q, idx)" in fn
    assert "updateParsedSavedState(idx)" in fn
    assert "window.MathBankDocumentImportSession?.saveSoon()" in fn


def test_question_form_mapping():
    fn = _section(IMPORT, "const formToType", "const setSelectWithCascade")
    assert "form === 'fill_in_blank') return 'fill_in_blank'" in fn
    assert "form === 'detailed_answer') return 'detailed_answer'" in fn
    assert "form === 'choice') return 'single_choice'" in fn


def test_wired_into_all_parse_paths():
    # LaTeX/Markdown 路径
    latex = _section(IMPORT, "if (generateAnswers) {", "throw new Error(data.message || '拆解失败')")
    assert "shouldAutoClassifyAfterParse()" in latex
    assert "processAsyncAutoClassify(parsedQuestionsData, importSubject" in latex
    # Word/PDF 路径
    doc = _section(IMPORT, "if (['pdf', 'docx'].includes(task.document_type) && task.generate_answers === true",
                   "runBtn.disabled = false;")
    assert "shouldAutoClassifyAfterParse()" in doc
    assert "processAsyncAutoClassify(parsedQuestionsData, window.__activeParseSubject" in doc


def test_parse_subject_captured_for_long_tasks():
    # 后台解析期间用户改选项不影响自动分类科目
    assert "window.__activeParseSubject = importSubject" in IMPORT


def test_parse_subject_linked_to_question_cards_before_render():
    # 渲染前把试卷科目写入每题，避免题卡默认数学导致物理/化学章节知识点无法填入
    helper = _section(IMPORT, "function applyParseSubjectToQuestions", "window.applyParseSubjectToQuestions")
    assert "function applyParseSubjectToQuestions(subject)" in helper
    assert "parsedQuestionsData.forEach(q =>" in helper
    assert "q.subject = resolved" in helper
    assert "SUBJECT_VERSIONS?.[subject]" in helper  # 校验合法科目，回退数学
    # LaTeX/Markdown 渲染前联动
    latex = _section(IMPORT, "题卡渲染前联动试卷科目，保证级联教材树与 AI 分类科目一致。", "renderSourceIntegrityReport(texDiagnostics)")
    assert "applyParseSubjectToQuestions(data.subject || importSubject)" in latex
    assert latex.index("applyParseSubjectToQuestions") < latex.index("renderParsedQuestionsList")
    # Word/PDF 渲染前联动（恢复工作副本时保留原科目）
    doc = _section(IMPORT, "replaceParsedQuestions(questions, {saveDraft:", "window.MathBankDocumentImportSession?.completed(task")
    assert "applyParseSubjectToQuestions(window.__activeParseSubject || getImportSubject())" in doc
    assert "!workingCopyRestore" in doc
    assert "?.isRestored()" in doc


def test_auto_classify_skips_card_with_mismatched_subject():
    # 用户若手动切换题卡科目，跳过避免串科填入
    fn = _section(IMPORT, "const applyResultToCard", "async function worker")
    assert "card.querySelector('.card-subject')?.value" in fn
    assert "cardSubject !== classifySubject" in fn
