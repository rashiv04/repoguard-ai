from pathlib import Path
from .safety import run, github_url, extract_zip
from .config import settings

LANG = {
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".rb": "Ruby",
    ".php": "PHP",
    ".cs": "C#",
}
MANIFESTS = {
    "requirements.txt",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
    "go.mod",
    "go.sum",
    "Cargo.lock",
    "pom.xml",
    "Gemfile.lock",
    "composer.lock",
}


def ingest(repo, scan, root):
    if repo.url:
        args = [
            "git",
            "-c",
            "http.followRedirects=false",
            "-c",
            "protocol.file.allow=never",
            "-c",
            "protocol.ext.allow=never",
            "-c",
            "core.hooksPath=/dev/null",
            "clone",
            "--no-recurse-submodules",
        ]
        if not scan.full_history:
            args += ["--depth", "1"]
        code, _, _ = run(
            args + ["--", github_url(repo.url), str(root)], cwd=root.parent
        )
        if code:
            raise ValueError("Git clone failed; verify public access and size limits")
        code, sha, _ = run(["git", "rev-parse", "HEAD"], cwd=root)
        if code:
            raise ValueError("Cannot resolve commit")
        scan.commit_sha = sha.strip()
        scan.branch = run(["git", "branch", "--show-current"], cwd=root)[1].strip()
    else:
        root.mkdir()
        extract_zip(repo.upload_path, root)
        scan.exclusions = ["ZIP upload has no verified Git history or commit SHA"]


def inventory(root):
    rows = []
    total = 0
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if ".git" in rel.parts or p.is_dir():
            continue
        reason = None
        if p.is_symlink():
            reason = "symbolic link"
        size = p.lstat().st_size
        total += size
        if len(rows) >= settings.max_files or total > settings.max_repo_bytes:
            raise ValueError("Repository inventory limit exceeded")
        if size > settings.max_file_bytes:
            reason = "file size limit"
        if any(
            x in rel.parts for x in ["node_modules", "vendor", ".venv", "dist", "build"]
        ):
            reason = "generated or vendored directory"
        if not reason:
            prefix = p.read_bytes()[:512]
            if prefix.startswith(b"version https://git-lfs.github.com/spec"):
                reason = "Git LFS pointer; content not fetched"
            elif b"\0" in prefix:
                reason = "binary file"
        rows.append(
            dict(
                path=str(rel),
                size=size,
                language=LANG.get(p.suffix, "Other"),
                manifest=p.name in MANIFESTS,
                excluded=reason,
            )
        )
    return rows
