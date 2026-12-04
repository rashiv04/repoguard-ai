"use client";
import { use, useEffect, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import Shell from "@/components/shell";
import { api } from "@/components/api";
import { Heading, ErrorBox, Loading, Badge, Empty } from "@/components/ui";
export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [severity, S] = useState("");
  const [scanner, T] = useState("");
  const [q, Q] = useState("");
  const [path, P] = useState("");
  const [offset, O] = useState(0);
  const [events, E] = useState<any[]>([]);
  const [other, C] = useState("");
  const [comparison, B] = useState<any>(null);
  const [failure, F] = useState("");
  const scan = useQuery({
    queryKey: ["scan", id],
    queryFn: () => api("/scans/" + id),
    refetchInterval: 3000,
  });
  const findings = useQuery({
    queryKey: ["findings", id, severity, scanner, q, path, offset],
    queryFn: () =>
      api(
        "/scans/" +
          id +
          "/findings?" +
          new URLSearchParams({
            severity,
            scanner,
            q,
            path,
            offset: String(offset),
          }),
      ),
    refetchInterval: 5000,
  });
  useEffect(() => {
    const s = new EventSource("/api/v1/scans/" + id + "/events", {
      withCredentials: true,
    });
    s.onmessage = (e) =>
      E((old) => {
        const n = JSON.parse(e.data);
        return old.some((v) => v.id === n.id) ? old : [...old, n];
      });
    s.addEventListener("done", () => s.close());
    return () => s.close();
  }, [id]);
  return (
    <Shell>
      <ErrorBox error={scan.error} />
      {!scan.data ? (
        <Loading />
      ) : (
        <>
          <Heading
            eyebrow="SECURITY AUDIT"
            title="Evidence, down to the line."
            description={
              "Commit " + (scan.data.commit_sha || "pending / unverified ZIP")
            }
          />
          <div className="actions">
            <Badge value={scan.data.status} />
            <a
              className="button secondary small"
              href={"/api/v1/scans/" + id + "/report?format=pdf"}
            >
              Download PDF ↗
            </a>
            <a
              className="button secondary small"
              href={"/api/v1/scans/" + id + "/report?format=json"}
            >
              Export JSON
            </a>
          </div>
          {scan.data.error && <p className="error">{scan.data.error}</p>}
          <div className="stats">
            {scan.data.tools.map((t: any) => (
              <section className="panel" key={t.id}>
                <h2>{t.tool}</h2>
                <Badge value={t.status} />
                <p>{t.version || "Version unavailable"}</p>
                <small>
                  {t.duration_ms} ms · files:{" "}
                  {t.coverage.files_scanned ?? "unknown"}
                </small>
                {t.error && <p className="error">{t.error}</p>}
                {t.coverage.limitations?.map((l: string) => (
                  <p key={l}>{l}</p>
                ))}
              </section>
            ))}
          </div>
          <details className="panel">
            <summary>
              Activity & coverage ({scan.data.file_count} inventoried files)
            </summary>
            {events.map((e) => (
              <p key={e.id} className="mono">
                {e.message}
              </p>
            ))}
            {scan.data.exclusions.map((x: string, i: number) => (
              <p key={i} className="muted">
                {x}
              </p>
            ))}
          </details>
          <section className="panel">
            <h2>
              Vulnerability explorer{" "}
              <span className="tag">{findings.data?.total ?? 0} FINDINGS</span>
            </h2>
            <div className="filters">
              <input
                aria-label="Search findings"
                placeholder="Search findings…"
                value={q}
                onChange={(e) => {
                  Q(e.target.value);
                  O(0);
                }}
              />
              <input
                aria-label="File path"
                placeholder="File path…"
                value={path}
                onChange={(e) => {
                  P(e.target.value);
                  O(0);
                }}
              />
              <select
                aria-label="Severity"
                value={severity}
                onChange={(e) => {
                  S(e.target.value);
                  O(0);
                }}
              >
                <option value="">All severities</option>
                {["critical", "high", "medium", "low", "unknown"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
              <select
                aria-label="Scanner"
                value={scanner}
                onChange={(e) => {
                  T(e.target.value);
                  O(0);
                }}
              >
                <option value="">All scanners</option>
                {["semgrep", "gitleaks", "osv-scanner"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </div>
            <ErrorBox error={findings.error} />
            {!findings.data?.items.length ? (
              <Empty text="No findings match this view; inspect scanner coverage" />
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Severity</th>
                      <th>Finding</th>
                      <th>Location</th>
                      <th>Engine</th>
                    </tr>
                  </thead>
                  <tbody>
                    {findings.data.items.map((f: any) => (
                      <tr key={f.id}>
                        <td>
                          <Badge value={f.severity} />
                        </td>
                        <td>
                          <Link href={"/findings/" + f.id}>{f.title} ↗</Link>
                        </td>
                        <td>
                          <code>
                            {f.path}:{f.line || "—"}
                          </code>
                        </td>
                        <td>{f.scanner}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <div className="actions">
              <button
                className="secondary small"
                disabled={!offset}
                onClick={() => O(offset - 100)}
              >
                Previous
              </button>
              <button
                className="secondary small"
                disabled={offset + 100 >= (findings.data?.total || 0)}
                onClick={() => O(offset + 100)}
              >
                Next
              </button>
            </div>
          </section>
          <section className="panel">
            <h2>Compare with a later scan</h2>
            <label>
              Later scan ID
              <input
                value={other}
                onChange={(e) => C(e.target.value)}
                placeholder="Scan UUID"
              />
            </label>
            <button
              onClick={async () => {
                try {
                  B(await api("/scans/" + id + "/compare/" + other));
                  F("");
                } catch (e) {
                  F((e as Error).message);
                }
              }}
            >
              Compare scans
            </button>
            {failure && <p className="error">{failure}</p>}
            {comparison && (
              <>
                <div className="stats">
                  {["new", "recurring", "not_observed", "resolved"].map((k) => (
                    <div key={k}>
                      <h3>{k.replace("_", " ")}</h3>
                      <strong>{comparison[k].length}</strong>
                    </div>
                  ))}
                </div>
                <p>{comparison.limitations.join(" ")}</p>
                <pre>
                  {JSON.stringify(comparison.severity_changes, null, 2)}
                </pre>
              </>
            )}
          </section>
        </>
      )}
    </Shell>
  );
}
