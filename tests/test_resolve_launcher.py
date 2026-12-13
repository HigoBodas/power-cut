import ast
from pathlib import Path


def test_launcher_calls_gui_main_under_name_main_guard():
    source = Path("hypecut/resolve_launcher.py").read_text()
    tree = ast.parse(source)

    has_main_guard = any(
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and isinstance(node.test.left, ast.Name)
        and node.test.left.id == "__name__"
        for node in ast.walk(tree)
    )
    assert has_main_guard
    assert "from hypecut.gui.app import main" in source
