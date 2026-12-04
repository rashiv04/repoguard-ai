from types import SimpleNamespace
from pathlib import Path
import pytest
from repoguard.ingestion import ingest, inventory


@pytest.mark.real
def test_real_github_clone(tmp_path):
    repo = SimpleNamespace(
        url="https://github.com/octocat/Hello-World", upload_path=None
    )
    scan = SimpleNamespace(full_history=False, exclusions=[])
    root = tmp_path / "checkout"
    ingest(repo, scan, root)
    assert len(scan.commit_sha) == 40
    rows = inventory(root)
    assert any(r["path"] == "README" for r in rows)


def test_inventory_excludes_symlinks(tmp_path):
    (tmp_path / "app.py").write_text("print(1)")
    (tmp_path / "link").symlink_to("/etc/passwd")
    rows = inventory(tmp_path)
    assert next(r for r in rows if r["path"] == "link")["excluded"] == "symbolic link"
