"""试卷科目标签贯通导出端点与保存/读取。"""
from unittest.mock import patch

import pytest
from main import LOCAL_TOKEN
from mathbank.database import Question


@pytest.fixture
def one_question(db_session):
    q = Question(content="科目标签导出验证题", question_type="single_choice")
    db_session.add(q)
    db_session.commit()
    return q


@pytest.mark.parametrize(
    "endpoint",
    ("/api/paper/export/tex", "/api/paper/export/bundle", "/api/paper/export/pdf", "/api/paper/export/word"),
)
def test_export_endpoints_forward_subject_label(client, one_question, endpoint):
    payload = {
        "title": "物理卷", "subtitle": "", "subject_label": "物 理",
        "paper_type": "exam_19", "questions": [{"id": one_question.id, "score": 5}],
    }
    headers = {"X-Local-Token": LOCAL_TOKEN}
    seen = {}

    def capture_latex(*args, **kwargs):
        seen.setdefault("latex", []).append(kwargs.get("subject"))
        return "\\documentclass{exam-zh}"

    def capture_sheet(*args, **kwargs):
        seen.setdefault("sheet", []).append(kwargs.get("subject"))
        return "\\documentclass{ctexart}"

    def capture_word(*args, **kwargs):
        seen.setdefault("word", []).append(kwargs.get("subject"))
        return b"PK", {}

    with (
        patch("main.build_latex_document", side_effect=capture_latex),
        patch("main.build_answer_sheet_latex", side_effect=capture_sheet),
        patch("main.build_word_document", side_effect=capture_word),
        patch("main.collect_referenced_images", return_value=[]),
        patch("main.create_tex_zip_package", return_value=b"PK"),
        patch("main.compile_tex_to_pdf", return_value=(b"%PDF", "")),
        patch("main.create_full_bundle_zip_package", return_value=b"PK"),
        patch("main.preflight_paper_export", return_value=({"id": "x"}, [])),
        patch("main.create_word_bundle_zip", return_value=b"PK"),
    ):
        response = client.post(endpoint, json=payload, headers=headers)

    assert response.status_code == 200, (endpoint, response.text)
    if endpoint.endswith("word"):
        assert seen["word"] and all(s == "物 理" for s in seen["word"]), seen
    else:
        assert seen["latex"] and all(s == "物 理" for s in seen["latex"]), seen
        # tex/bundle 端点在 exam_19 模板下会额外生成答题卡；pdf 默认 target=paper 不生成。
        if endpoint.endswith(("tex", "bundle")):
            assert seen.get("sheet"), seen
            assert all(s == "物 理" for s in seen["sheet"]), seen


def test_export_endpoint_subject_label_falls_back_to_math(client, one_question):
    payload = {"title": "默认卷", "paper_type": "exam", "questions": [{"id": one_question.id, "score": 5}]}
    seen = []

    def capture_latex(*args, **kwargs):
        seen.append(kwargs.get("subject"))
        return "\\documentclass{exam-zh}"

    with (
        patch("main.build_latex_document", side_effect=capture_latex),
        patch("main.collect_referenced_images", return_value=[]),
        patch("main.create_tex_zip_package", return_value=b"PK"),
        patch("main.preflight_paper_export", return_value=({"id": "x"}, [])),
    ):
        response = client.post("/api/paper/export/tex", json=payload, headers={"X-Local-Token": LOCAL_TOKEN})

    assert response.status_code == 200, response.text
    assert seen and all(s == "数学" for s in seen), seen


def test_saved_paper_roundtrips_subject_label(client, one_question):
    headers = {"X-Local-Token": LOCAL_TOKEN}
    save_payload = {
        "title": "化学卷", "subtitle": "", "subject_label": "化 学", "paper_type": "exam",
        "questions": [{"id": one_question.id, "score": 5}],
    }
    saved = client.post("/api/paper/save", json=save_payload, headers=headers)
    assert saved.status_code == 200, saved.text
    paper_id = saved.json()["paper_id"]

    detail = client.get(f"/api/papers/{paper_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["data"]["subject_label"] == "化 学"
