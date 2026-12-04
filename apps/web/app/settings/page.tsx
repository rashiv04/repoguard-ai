"use client";
import { useQuery } from "@tanstack/react-query";
import Shell from "@/components/shell";
import { api } from "@/components/api";
import { Heading, ErrorBox } from "@/components/ui";
export default function Page() {
  const { data, error } = useQuery({
    queryKey: ["settings"],
    queryFn: () => api("/settings"),
  });
  return (
    <Shell>
      <Heading
        eyebrow="WORKSPACE CONFIGURATION"
        title="Settings"
        description="Provider credentials and resource policies are configured on the server."
      />
      <ErrorBox error={error} />
      {data && (
        <section className="panel">
          <h2>Cloud intelligence</h2>
          <p>
            Provider: {data.ai_provider} / {data.ai_model}
          </p>
          <p>
            Credentials: {data.ai_configured ? "Configured" : "Not configured"}
          </p>
          <h2>Resource policy</h2>
          <p>
            Repository limit: {Math.round(data.max_repo_bytes / 1024 / 1024)}{" "}
            MiB · {data.max_files.toLocaleString()} files
          </p>
          <p>
            Patch application and syntax validation run in disposable worker
            copies. Repository tests and scripts are never run.
          </p>
          <p>
            Update server environment variables and restart the API to change
            these settings. Never paste API keys into repository forms.
          </p>
        </section>
      )}
    </Shell>
  );
}
