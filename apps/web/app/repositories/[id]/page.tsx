"use client";
import { use } from "react";
import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import Shell from "@/components/shell";
import { api } from "@/components/api";
import { Heading, ErrorBox, Loading, Badge } from "@/components/ui";
export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [full, setFull] = useState(false);
  const [failure, setFailure] = useState("");
  const [busy, setBusy] = useState(false);
  const { data, error } = useQuery({
    queryKey: ["repository", id],
    queryFn: () => api("/repositories/" + id),
    refetchInterval: 5000,
  });
  const files = useQuery({
    queryKey: ["files", id],
    queryFn: () => api("/repositories/" + id + "/files"),
  });
  return (
    <Shell>
      <ErrorBox error={error} />
      {!data ? (
        <Loading />
      ) : (
        <>
          <Heading
            eyebrow="REPOSITORY"
            title={data.name}
            description={data.url || "Uploaded source snapshot"}
          />
          <section className="panel">
            <label className="check">
              <input
                type="checkbox"
                checked={full}
                onChange={(e) => setFull(e.target.checked)}
              />
              Full history (larger clone; enables history secret scan)
            </label>
            <button
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                try {
                  const s = await api("/repositories/" + id + "/scans", {
                    method: "POST",
                    body: JSON.stringify({ full_history: full }),
                  });
                  location.href = "/scans/" + s.id;
                } catch (e) {
                  setFailure((e as Error).message);
                  setBusy(false);
                }
              }}
            >
              Run security audit →
            </button>
            {failure && (
              <p role="alert" className="error">
                {failure}
              </p>
            )}
          </section>
          <section className="panel">
            <h2>Scan history</h2>
            {data.scans.map((s: any) => (
              <div className="list-row" key={s.id}>
                <Link href={"/scans/" + s.id}>
                  {s.commit_sha?.slice(0, 10) || s.id.slice(0, 8)}
                </Link>
                <span>{new Date(s.created_at).toLocaleString()}</span>
                <Badge value={s.status} />
              </div>
            ))}
          </section>
          <section className="panel">
            <h2>
              Latest inventory <span className="tag">FIRST 100 FILES</span>
            </h2>
            {files.data?.map((f: any) => (
              <div className="list-row" key={f.id}>
                <code>{f.path}</code>
                <span>{f.language}</span>
                <small>{f.excluded || `${f.size} bytes`}</small>
              </div>
            ))}
          </section>
        </>
      )}
    </Shell>
  );
}
