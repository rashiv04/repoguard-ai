"use client";
import { use, useState } from "react";
import dynamic from "next/dynamic";
import { useQuery } from "@tanstack/react-query";
import Shell from "@/components/shell";
import { api, download } from "@/components/api";
import { Heading, Badge, ErrorBox, Loading } from "@/components/ui";
const Editor = dynamic(() => import("@monaco-editor/react"), { ssr: false });
export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { data, error, refetch } = useQuery({
    queryKey: ["finding", id],
    queryFn: () => api("/findings/" + id),
    refetchInterval: 5000,
  });
  const [busy, B] = useState(false);
  const [failure, F] = useState("");
  async function action(kind: string) {
    B(true);
    F("");
    try {
      await api("/findings/" + id + "/" + kind, { method: "POST" });
      await refetch();
    } catch (e) {
      F((e as Error).message);
    } finally {
      B(false);
    }
  }
  return (
    <Shell>
      <ErrorBox error={error} />
      {!data ? (
        <Loading />
      ) : (
        <>
          <Heading
            eyebrow={data.scanner + " / " + data.rule_id}
            title={data.title}
            description={data.path + ":" + (data.line || "unknown line")}
          />
          <Badge value={data.severity} />
          <section className="panel">
            <h2>Sanitized evidence</h2>
            <p>
              String literals and comments are withheld before cloud analysis.
              Review original source locally.
            </p>
            <Editor
              height="260px"
              theme="vs-dark"
              value={data.evidence || "Evidence not available"}
              options={{
                readOnly: true,
                minimap: { enabled: false },
                fontSize: 13,
                scrollBeyondLastLine: false,
                automaticLayout: true,
              }}
            />
            <pre>{JSON.stringify(data.details, null, 2)}</pre>
          </section>
          <section className="panel">
            <h2>
              AI remediation <span className="tag">HUMAN REVIEW REQUIRED</span>
            </h2>
            <div className="actions">
              <button disabled={busy} onClick={() => action("explain")}>
                {busy ? "Working…" : "Explain this finding"}
              </button>
              <button
                disabled={busy}
                className="secondary"
                onClick={() => action("suggest-fix")}
              >
                Suggest a patch
              </button>
            </div>
            {failure && (
              <p className="error" role="alert">
                {failure}
              </p>
            )}
            {data.analyses.map((a: any) => (
              <div key={a.id}>
                <h3>Explanation</h3>
                <p>{a.content.explanation}</p>
                <h3>Potential impact</h3>
                <p>{a.content.impact}</p>
                <h3>Remediation</h3>
                <p>{a.content.remediation}</p>
                <h3>Limitations</h3>
                {a.content.limitations.map((l: string, i: number) => (
                  <p key={i}>{l}</p>
                ))}
                <small>
                  {a.provider} / {a.model}
                </small>
              </div>
            ))}
          </section>
          {data.fixes.map((f: any) => (
            <section className="panel" key={f.id}>
              <h2>Proposed diff</h2>
              <pre>{JSON.stringify(f.validation, null, 2)}</pre>
              <Editor
                height="300px"
                theme="vs-dark"
                language="diff"
                value={f.patch || "No patch generated"}
                options={{ readOnly: true, minimap: { enabled: false } }}
              />
              <button
                disabled={!f.patch}
                onClick={() => download(f.patch, "repoguard-proposed.patch")}
              >
                Download for review
              </button>
            </section>
          ))}
        </>
      )}
    </Shell>
  );
}
