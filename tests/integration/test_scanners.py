from pathlib import Path
import pytest
from repoguard.scanners import execute, parse

FIXTURE = Path(__file__).parents[1] / "fixtures" / "vulnerable"


def test_failure_is_not_clean(tmp_path):
    run, findings = execute(
        "missing-scanner-binary", tmp_path, False, tmp_path / "out.json"
    )
    assert run["status"] == "failed"
    assert not findings


@pytest.mark.real
@pytest.mark.parametrize("tool", ["semgrep", "gitleaks", "osv-scanner"])
def test_real_scanner(tool, tmp_path):
    run, findings = execute(tool, FIXTURE, False, tmp_path / "out.json")
    assert run["status"] == "completed", run
    assert findings, run
    assert all(f["scanner"] == tool for f in findings)
    assert all("sk_test_51H8" not in f["evidence"] for f in findings)


@pytest.mark.real
def test_osv_without_manifests_is_not_failure(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "solution.py").write_text("print(1)\n")
    run, findings = execute("osv-scanner", source, False, tmp_path / "out.json")
    assert run["status"] == "completed", run
    assert not findings
    assert "No supported dependency manifests" in run["coverage"]["limitations"][0]


def test_osv_fixed_version(tmp_path):
    data = {
        "results": [
            {
                "source": {"path": "requirements.txt"},
                "packages": [
                    {
                        "package": {"name": "django", "version": "2.2.0"},
                        "vulnerabilities": [
                            {
                                "id": "TEST-1",
                                "affected": [
                                    {"ranges": [{"events": [{"fixed": "2.2.28"}]}]}
                                ],
                            }
                        ],
                    }
                ],
            }
        ]
    }
    f = parse("osv-scanner", data, tmp_path)[0]
    assert f["details"]["fixed_versions"] == ["2.2.28"]
    assert f["severity"] == "unknown"
