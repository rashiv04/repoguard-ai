"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import Shell from "@/components/shell";
import { api } from "@/components/api";
import { Heading, Badge, ErrorBox } from "@/components/ui";
export default function Page() {
  const { data, error } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api("/dashboard"),
  });
  return (
    <Shell>
      <Heading
        eyebrow="AUDIT TRAIL"
        title="Scan history"
        description="Open a scan to inspect coverage, compare snapshots, and export reports."
      />
      <ErrorBox error={error} />
      <section className="panel">
        {data?.recent_scans.map((s: any) => (
          <div className="list-row" key={s.id}>
            <Link href={"/scans/" + s.id}>{s.id}</Link>
            <span>{new Date(s.created_at).toLocaleString()}</span>
            <Badge value={s.status} />
          </div>
        ))}
        <p className="muted">
          Most recent 20 scans. Full per-repository history is available on each
          repository page.
        </p>
      </section>
    </Shell>
  );
}
