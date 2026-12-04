import re
from pathlib import PurePosixPath
from .safety import redact


def validate_patch(patch, path):
    if not patch:
        return {
            "structure": "unavailable",
            "application": "not_run",
            "tests": "not_run",
            "reason": "Provider did not supply a patch with sufficient context",
        }
    if len(patch) > 20000 or redact(patch) != patch:
        raise ValueError("Patch contains sensitive or excessive content")
    headers = re.findall(r"^(---|\+\+\+) ([^\t\n]+)", patch, re.M)
    if len(headers) != 2 or not re.search(
        r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@", patch, re.M
    ):
        raise ValueError("Invalid unified diff")
    for _, name in headers:
        name = name.removeprefix("a/").removeprefix("b/")
        p = PurePosixPath(name)
        if (
            name != path
            or p.is_absolute()
            or ".." in p.parts
            or ".git" in p.parts
            or "\\" in name
        ):
            raise ValueError("Patch escapes affected file")
    if any(
        x in patch
        for x in [
            "GIT binary patch",
            "new mode",
            "old mode",
            "rename from",
            "rename to",
        ]
    ):
        raise ValueError("Unsupported patch operation")
    return {
        "structure": "valid",
        "application": "not_run",
        "static_checks": "not_run",
        "tests": "not_run",
        "reason": "Sanitized excerpts cannot validate application to original source. Download for manual review; isolated exact-commit validation not implemented.",
    }


def check_in_copy(patch, path, root):
    """Apply only the already constrained text diff inside a disposable checkout."""
    import ast, json, shutil, tempfile
    from pathlib import Path
    from .safety import run

    validate_patch(patch, path)
    with tempfile.TemporaryDirectory(prefix="patch-", dir=root.parent) as temp:
        copy = Path(temp) / "source"
        copy.mkdir()
        source = root / path
        if (
            not source.is_file()
            or source.is_symlink()
            or not source.resolve().is_relative_to(root.resolve())
        ):
            raise ValueError("Affected source unavailable")
        destination = copy / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        diff = Path(temp) / "proposal.patch"
        diff.write_text(patch)
        code, _, _ = run(["git", "apply", "--check", str(diff)], cwd=copy)
        result = {
            "structure": "valid",
            "application": "rejected" if code else "valid",
            "static_checks": "not_run",
            "tests": "not_run",
            "reason": "Repository tests and formatters are never executed. Validation uses a disposable copy.",
        }
        if code:
            return result
        code, _, _ = run(["git", "apply", str(diff)], cwd=copy)
        if code:
            result["application"] = "rejected"
            return result
        result["application"] = "applied_to_isolated_copy"
        try:
            if destination.suffix == ".py":
                ast.parse(destination.read_text())
                result["static_checks"] = "python_syntax_passed"
            elif destination.suffix == ".json":
                json.loads(destination.read_text())
                result["static_checks"] = "json_parse_passed"
            else:
                result["reason"] += " No built-in syntax validator for this language."
        except (SyntaxError, ValueError):
            result["static_checks"] = "failed"
        return result
