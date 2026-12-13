"""试卷记录的"教师版"导出按钮：位于 PDF 与删除之间，复用含答案解析导出。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = (ROOT / "static/js/paper.js").read_text(encoding="utf-8")
CSS = (ROOT / "static/css/app.css").read_text(encoding="utf-8")


def _section(source, start, end):
    offset = source.index(start)
    return source[offset:source.index(end, offset)]


def test_teacher_export_wrapper_uses_include_answers():
    # 对外包装函数存在，且复用同一个内部函数并开启答案解析
    assert "window.quickExportTeacherPdf = function (paperId)" in PAPER
    assert "return exportSavedPaperPdf(paperId, true);" in PAPER
    assert "window.quickExportPaperPdf = function (paperId)" in PAPER
    assert "return exportSavedPaperPdf(paperId, false);" in PAPER
    # 内部函数按 includeAnswers 开关设置 include_answers 与教师版标题
    fn = _section(PAPER, "async function exportSavedPaperPdf", "window.quickExportPaperPdf = function")
    assert "include_answers: includeAnswers" in fn
    assert "includeAnswers ? `${paper.title}（教师版·含答案解析）` : paper.title" in fn
    assert "教师版 PDF 编译中" in fn
    assert "教师版 PDF 编译失败" in fn
    # 教师版与普通版使用不同 actionKey，避免并发互斥误伤
    assert "`saved-teacher-pdf:${paperId}`" in fn
    assert "`saved-pdf:${paperId}`" in fn


def test_grid_card_has_teacher_button_between_pdf_and_delete():
    # 网格卡片（renderSavedPaperGrid）：PDF -> 教师版 -> 删除
    card = _section(PAPER, "class=\"saved-paper-card\"", "</article>")
    assert "quickExportPaperPdf(${paperId})" in card
    assert "class=\"saved-paper-teacher-action\" onclick=\"quickExportTeacherPdf(${paperId})\"" in card
    assert "class=\"saved-paper-delete-action\" onclick=\"deleteSavedPaper(${paperId})\"" in card
    assert card.index("quickExportPaperPdf(${paperId})") < card.index("quickExportTeacherPdf(${paperId})") < card.index("deleteSavedPaper(${paperId})")


def test_workspace_card_has_teacher_button_between_pdf_and_delete():
    # 工作台列表卡片：PDF -> 教师版 -> 删除
    block = _section(PAPER, "onclick=\"quickExportPaperPdf(${p.id})\"", "deleteSavedPaper(${p.id})")
    assert "quickExportTeacherPdf(${p.id})" in block
    assert block.index("quickExportPaperPdf(${p.id})") < block.index("quickExportTeacherPdf(${p.id})")


def test_teacher_button_styles_light_and_dark():
    assert ".saved-paper-teacher-action {" in CSS
    assert ".saved-paper-teacher-action:hover {" in CSS
    assert ".dark .saved-paper-teacher-action {" in CSS
    assert ".dark .saved-paper-teacher-action:hover {" in CSS


def test_plain_export_button_is_labeled_student_version():
    # 两处普通导出按钮显示名改为"学生版"，与"教师版"并列
    assert PAPER.count("导出学生版 PDF（仅题目，不含答案）") == 2
    assert "<span>学生版</span>" in PAPER
    # 显示名虽改，onclick 接口的对外函数名保持不变
    assert "quickExportPaperPdf(${paperId})" in PAPER
    assert "quickExportPaperPdf(${p.id})" in PAPER


def test_backend_pdf_endpoint_supports_include_answers():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    endpoint = _section(main, "@app.post(\"/api/paper/export/pdf\")", "@app.get(\"/api/runtime/pandoc/status\")")
    assert 'include_answers = payload.get("include_answers", False)' in endpoint
    assert "build_latex_document(" in endpoint
    assert "include_answers=include_answers" in endpoint
