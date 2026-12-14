"""陈旧导出任务不得锁死分享面板的回归检查。

后端导出/导入能力正常，但一次服务中断会在浏览器留下 unknown/interrupted
的导出任务回执。守卫若把这类无副作用的导出记录当成活动任务，会让用户再也无法
发起新的导出或导入（表现为"导出导入完全失效"）。本测试锁定该修复的结构。
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
API_JS = PROJECT_ROOT / "static" / "js" / "api.js"


def _source() -> str:
    return API_JS.read_text(encoding="utf-8")


def test_render_busy_releases_stale_export_task():
    source = _source()
    assert "const staleExport = task.operation === 'export' && uncertain;" in source
    assert "libraryTransferTerminal.has(status) || staleExport" in source


def test_start_guard_allows_stale_export_task():
    source = _source()
    assert "const staleExport = stored && stored.operation === 'export'" in source
    assert "['unknown', 'interrupted'].includes(stored.status)" in source
    assert "!libraryTransferTerminal.has(stored.status) && !staleExport" in source


def test_poll_404_clears_stale_export_receipt():
    source = _source()
    assert "if (libraryTransferTask.operation === 'export') {" in source
    assert "stopLibraryTransferPolling();" in source
    # 导入的 404 仍保留核实锁，安全语义不被放宽。
    assert "未找到原任务回执，导入结果仍需核实" in source


def test_import_unknown_guard_semantics_are_unchanged():
    """导入的 unknown/interrupted 仍属于非终止状态，必须保留核实锁。"""
    source = _source()
    assert "const libraryTransferTerminal = new Set(['completed', 'failed']);" in source
    # staleExport 仅对 export 放宽，未把 import 加进放行条件。
    start = source.index("const guarded = async () => {")
    guard = source[start:source.index("if (libraryTransferBusy) return;", start)]
    assert "stored.operation" in guard
    assert "'export'" in guard
    assert "'import'" not in guard
