"""分享包必须保留新科目字段与带科目段的本地知识点编码。"""
import json
import re

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from mathbank import library_transfer as transfer
from mathbank.curriculums import SUBJECT_NAMES
from mathbank.database import Base, KnowledgePoint, Question, QuestionKnowledgePoint


def _local_code_pattern():
    return r"local:(?:(?:" + "|".join(re.escape(code) for code in SUBJECT_NAMES) + r"):)?[A-Za-z0-9_-]+"


def test_subject_in_export_whitelist_and_local_subject_code_valid():
    assert "subject" in transfer._RECORD_FIELDS
    pattern = _local_code_pattern()
    for code in ("local:physics:k0017", "local:chemistry:k0001", "local:math:k0002", "local:legacy123"):
        assert re.fullmatch(pattern, code), code
    # 非法科目段仍然拒绝
    assert not re.fullmatch(pattern, "local:biology:k0001")


def test_validate_record_accepts_subject_and_rejects_unknown():
    record = {
        "id": 1, "subject": "physics", "content": "题干", "question_type": "single_choice",
        "category_compulsory": "", "category_chapter": "", "category_knowledge": "",
        "difficulty": "", "source": "", "answer_markdown": "", "review": "",
        "association_group_id": "", "tikz_code": "", "tags": "",
        "image_paths": [], "content_tikz_assets": [], "answer_tikz_assets": [],
        "image_layouts": {}, "knowledge_points": [], "curriculum_mappings": [],
        "question_references": [], "source_labels": [],
    }
    transfer._RecordValidator().validate(record)
    legacy = dict(record, id=2)
    legacy.pop("subject")
    transfer._RecordValidator().validate(legacy)
    bad = dict(record, id=3, subject="biology")
    try:
        transfer._RecordValidator().validate(bad)
        raise AssertionError("非法科目应被拒绝")
    except ValueError:
        pass


def test_export_and_import_roundtrip_preserve_subject_and_subject_scoped_points(tmp_path):
    source_engine = create_engine(f"sqlite:///{tmp_path / 'source.db'}")
    Base.metadata.create_all(source_engine)
    archive = tmp_path / "sharing.zip"
    with Session(source_engine) as source:
        for index, (subject, code) in enumerate(
            (("physics", "local:physics:k0017"), ("chemistry", "local:chemistry:k0001")), 1
        ):
            point = KnowledgePoint(code=code, name=f"知识点{index}", original_name=f"知识点{index}", source="local")
            source.add(point)
            question = Question(content=f"第{index}题", subject=subject)
            question.knowledge_points = [QuestionKnowledgePoint(
                point=point, role="main", status="confirmed", position=0,
            )]
            source.add(question)
        source.commit()
        transfer.export_library_zip(source, archive, uploads_dir=tmp_path)
    source_engine.dispose()

    target_engine = create_engine(f"sqlite:///{tmp_path / 'dest.db'}")
    Base.metadata.create_all(target_engine)
    with transfer.prepare_library_import(archive, workspace_dir=tmp_path) as prepared:
        with Session(target_engine) as target:
            result = transfer.import_library_zip(target, archive, uploads_dir=tmp_path, prepared=prepared)
    with Session(target_engine) as target:
        subjects = sorted(row.subject for row in target.query(Question).all())
        codes = sorted(row.code for row in target.query(KnowledgePoint).all())
    assert subjects == ["chemistry", "physics"], subjects
    assert any(code.startswith("local:physics:") for code in codes), codes
    assert any(code.startswith("local:chemistry:") for code in codes), codes
