import os, re, stat, subprocess, signal, tempfile, time, zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from .config import settings

SECRET = re.compile(
    r"(?i)(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{16,}|(?:password|secret|token|api[_-]?key)\s*[:=]\s*[^\s,;]+)"
)


def redact(text):
    return SECRET.sub("[REDACTED]", str(text))


def sanitize_code(text):
    # Do not disclose arbitrary string literals/comments to a remote provider.
    text = redact(text)
    text = re.sub(
        r"(?s)\"\"\".*?\"\"\"",
        lambda m: "[MULTILINE REDACTED]" + "\n" * m[0].count("\n"),
        text,
    )
    text = re.sub(
        r"(?s)''' .*? '''".replace(" ", ""),
        lambda m: "[MULTILINE REDACTED]" + "\n" * m[0].count("\n"),
        text,
    )
    text = re.sub(
        r"(?s)([\"'])(.*?)(\1)", lambda m: m[1] + "[STRING REDACTED]" + m[1], text
    )
    return "\n".join(
        line.split("#", 1)[0].split("//", 1)[0] for line in text.splitlines()
    )[:12000]


def github_url(value):
    u = urlsplit(value)
    if u.scheme != "https" or u.netloc != "github.com" or u.query or u.fragment:
        raise ValueError("Use https://github.com/owner/repository")
    p = u.path.rstrip("/")
    if p.endswith(".git"):
        p = p[:-4]
    if not re.fullmatch(
        r"/[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}", p
    ) or p.split("/")[-1] in (".", ".."):
        raise ValueError("Invalid GitHub repository path")
    return "https://github.com" + p + ".git"


def run(args, cwd=None, timeout=None):
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": "/tmp",
        "LANG": "C.UTF-8",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_LFS_SKIP_SMUDGE": "1",
        "SEMGREP_SEND_METRICS": "off",
        "SEMGREP_ENABLE_VERSION_CHECK": "0",
    }
    for key in (
        "HTTPS_PROXY",
        "HTTP_PROXY",
        "ALL_PROXY",
        "NO_PROXY",
        "https_proxy",
        "http_proxy",
        "all_proxy",
        "no_proxy",
        "SSL_CERT_FILE",
        "SSL_CERT_DIR",
        "REQUESTS_CA_BUNDLE",
    ):
        if key in os.environ:
            env[key] = os.environ[key]
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p = subprocess.Popen(
            args, cwd=cwd, env=env, stdout=out, stderr=err, start_new_session=True
        )
        deadline = time.monotonic() + (timeout or settings.process_timeout)
        try:
            while p.poll() is None:
                if time.monotonic() > deadline:
                    raise TimeoutError("Process timeout")
                if out.tell() + err.tell() > 32 * 1024 * 1024:
                    raise ValueError("Scanner output limit")
                if (
                    cwd
                    and sum(
                        f.stat().st_size
                        for f in Path(cwd).rglob("*")
                        if f.is_file() and not f.is_symlink()
                    )
                    > settings.max_repo_bytes
                ):
                    raise ValueError("Workspace size limit")
                time.sleep(0.1)
            out.seek(0)
            err.seek(0)
            return (
                p.returncode,
                out.read(32 * 1024 * 1024).decode(errors="replace"),
                err.read(4096).decode(errors="replace"),
            )
        finally:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()


def extract_zip(source, dest):
    seen = set()
    total = 0
    with zipfile.ZipFile(source) as z:
        if len(z.infolist()) > settings.max_files:
            raise ValueError("Archive file limit")
        for item in z.infolist():
            p = PurePosixPath(item.filename)
            mode = item.external_attr >> 16
            if (
                p.is_absolute()
                or ".." in p.parts
                or "\\" in item.filename
                or ":" in item.filename
                or ".git" in p.parts
                or stat.S_ISLNK(mode)
            ):
                raise ValueError("Unsafe archive entry")
            if str(p) in seen:
                raise ValueError("Duplicate archive entry")
            seen.add(str(p))
            total += item.file_size
            if (
                total > settings.max_repo_bytes
                or item.file_size > 100 * 1024 * 1024
                or item.file_size / max(item.compress_size, 1) > 200
            ):
                raise ValueError("Archive expansion limit")
            target = Path(dest) / p
            if item.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(item) as src, target.open("xb") as dst:
                count = 0
                while chunk := src.read(65536):
                    count += len(chunk)
                    if count > item.file_size:
                        raise ValueError("Archive size mismatch")
                    dst.write(chunk)
