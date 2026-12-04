from io import BytesIO
from html import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from .safety import redact


def pdf_report(data):
    out = BytesIO()
    styles = getSampleStyleSheet()
    flow = []

    def line(text, style="BodyText"):
        flow.append(Paragraph(escape(redact(text)), styles[style]))
        flow.append(Spacer(1, 8))

    line("RepoGuard AI | Security audit", "Title")
    line(data["repository"]["name"], "Heading1")
    line("Scan " + data["scan"]["id"] + " • " + data["scan"]["status"])
    line("Commit: " + str(data["scan"].get("commit_sha") or "Unverified ZIP snapshot"))
    line("Created: " + str(data["scan"]["created_at"]))
    for tool in data["tools"]:
        line(
            f"{tool['tool']} | {tool['status']} | {tool['version']} | {tool['duration_ms']} ms"
        )
    line("Findings", "Heading1")
    for f in data["findings"]:
        line(f"{f['severity'].upper()} — {f['title']}", "Heading2")
        line(f"{f['scanner']} / {f['rule_id']} — {f['path']}:{f['line'] or '-'}")
        line(f["evidence"] or "Evidence withheld or unavailable")
        line(str(f["details"]))
        for a in data["analyses"]:
            if a["finding_id"] == f["id"]:
                line(str(a["content"]))
    line("Coverage and limitations", "Heading1")
    for limitation in data["limitations"]:
        line(limitation)
    SimpleDocTemplate(out, title="RepoGuard AI Security Audit").build(flow)
    return out.getvalue()
