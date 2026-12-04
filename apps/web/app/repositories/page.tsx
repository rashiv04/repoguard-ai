"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import Shell from "@/components/shell";
import { api } from "@/components/api";
import { Heading, Loading, ErrorBox, Empty } from "@/components/ui";
export default function Page() {
  const { data, error, isLoading } = useQuery({
    queryKey: ["repositories"],
    queryFn: () => api("/repositories"),
  });
  return (
    <Shell>
      <Heading
        eyebrow="SOURCE INVENTORY"
        title="Repositories"
        description="Public GitHub repositories and securely uploaded source snapshots."
      />
      <ErrorBox error={error} />
      {isLoading ? (
        <Loading />
      ) : data?.length ? (
        <div className="repo-grid">
          {data.map((r: any) => (
            <Link
              className="panel repo-card"
              href={"/repositories/" + r.id}
              key={r.id}
            >
              <span className="eyebrow">
                {r.url ? "GITHUB / PUBLIC" : "ZIP / SNAPSHOT"}
              </span>
              <h2>{r.name}</h2>
              <p>Added {new Date(r.created_at).toLocaleDateString()}</p>
              <span className="accent">Inspect repository ↗</span>
            </Link>
          ))}
        </div>
      ) : (
        <Empty text="No repositories yet" />
      )}
    </Shell>
  );
}
