import io, zipfile, stat, sys
from pathlib import Path
import pytest
from repoguard.safety import github_url, extract_zip, redact, sanitize_code, run
from repoguard.patches import validate_patch


@pytest.mark.parametrize(
    "value",
    [
        "http://github.com/a/b",
        "https://github.com.evil/a/b",
        "https://user@github.com/a/b",
        "https://github.com/a/b?x=1",
        "file:///etc/passwd",
        "https://github.com/a/../b",
        "https://github.com:443/a/b",
        "https://127.0.0.1/a/b",
    ],
)
def test_reject_urls(value):
    with pytest.raises(ValueError):
        github_url(value)


def test_normalize():
    assert (
        github_url("https://github.com/octocat/Hello-World/")
        == "https://github.com/octocat/Hello-World.git"
    )


@pytest.mark.parametrize(
    "name",
    ["../escape", "/absolute", "a/../../escape", "a\\evil", "C:/evil", ".git/config"],
)
def test_zip_paths(tmp_path, name):
    z = tmp_path / "bad.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr(name, "content")
    with pytest.raises(ValueError):
        extract_zip(z, tmp_path / "out")


def test_symlink(tmp_path):
    z = tmp_path / "bad.zip"
    info = zipfile.ZipInfo("link")
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(z, "w") as f:
        f.writestr(info, "/etc/passwd")
    with pytest.raises(ValueError):
        extract_zip(z, tmp_path / "out")


def test_bomb(tmp_path):
    z = tmp_path / "bad.zip"
    with zipfile.ZipFile(z, "w", compression=zipfile.ZIP_DEFLATED) as f:
        f.writestr("bomb", "0" * 1000000)
    with pytest.raises(ValueError):
        extract_zip(z, tmp_path / "out")


def test_redaction():
    assert "testpassword" not in redact("password=testpassword")
    assert "confidential" not in sanitize_code('x = "confidential" # confidential')


def test_timeout():
    with pytest.raises(TimeoutError):
        run([sys.executable, "-c", "import time;time.sleep(10)"], timeout=0.1)


def test_patch_escape():
    with pytest.raises(ValueError):
        validate_patch(
            "--- a/../escape\n+++ b/../escape\n@@ -1 +1 @@\n-a\n+b\n", "app.py"
        )


def test_valid_patch_not_claimed_tested():
    r = validate_patch("--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-a\n+b\n", "app.py")
    assert r["structure"] == "valid"
    assert r["tests"] == "not_run"


def test_patch_applies_only_to_copy(tmp_path):
    from repoguard.patches import check_in_copy

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    patch = "--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-x = 1\n+x = 2\n"
    result = check_in_copy(patch, "app.py", root)
    assert result["application"] == "applied_to_isolated_copy"
    assert result["static_checks"] == "python_syntax_passed"
    assert (root / "app.py").read_text() == "x = 1\n"
    assert not list(tmp_path.glob("patch-*"))


def test_patch_syntax_failure(tmp_path):
    from repoguard.patches import check_in_copy

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    result = check_in_copy(
        "--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-x = 1\n+x = (\n", "app.py", root
    )
    assert result["static_checks"] == "failed"
