"use client";
import { useState } from "react";
import Shell from "@/components/shell";
import { api } from "@/components/api";
import { Heading } from "@/components/ui";
export default function Page() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>, upload = false) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(e.currentTarget);
    try {
      const r = await api(upload ? "/repositories/upload" : "/repositories", {
        method: "POST",
        body: upload ? form : JSON.stringify({ url: form.get("url") }),
      });
      location.href = "/repositories/" + r.id;
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Shell>
      <Heading
        eyebrow="NEW AUDIT TARGET"
        title="Bring your source into focus."
        description="Source is read as untrusted data. Repository scripts are never executed."
      />
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <div className="two-col">
        <form className="panel" onSubmit={(e) => submit(e)}>
          <h2>Connect a public repository</h2>
          <label>
            GitHub URL
            <input
              type="url"
              name="url"
              placeholder="https://github.com/owner/repository"
              required
            />
          </label>
          <p>
            Git CLI retrieval. No token required. Submodules and Git LFS
            downloads are disabled.
          </p>
          <button disabled={busy}>Add repository →</button>
        </form>
        <form className="panel" onSubmit={(e) => submit(e, true)}>
          <h2>Upload source</h2>
          <label>
            ZIP archive
            <input type="file" name="file" accept=".zip" required />
          </label>
          <p>
            50 MiB upload limit. Archive paths and expansion are checked. ZIP
            scans have no verified Git history.
          </p>
          <button disabled={busy} className="secondary">
            Upload snapshot →
          </button>
        </form>
      </div>
    </Shell>
  );
}
