"use client";
import { useState } from "react";
import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { api } from "./api";
export default function AuthForm({ register = false }: { register?: boolean }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return (
    <div className="auth">
      <Link href="/" className="brand">
        <ShieldCheck />
        RepoGuard AI
      </Link>
      <form
        className="panel"
        onSubmit={async (e) => {
          e.preventDefault();
          setBusy(true);
          setError("");
          const data = new FormData(e.currentTarget);
          try {
            await api("/auth/" + (register ? "register" : "login"), {
              method: "POST",
              body: JSON.stringify(Object.fromEntries(data)),
            });
            location.href = "/dashboard";
          } catch (e) {
            setError((e as Error).message);
          } finally {
            setBusy(false);
          }
        }}
      >
        <div className="eyebrow">YOUR SECURITY WORKSPACE</div>
        <h1>{register ? "Create your account" : "Welcome back."}</h1>
        <label>
          Email
          <input type="email" name="email" autoComplete="email" required />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            minLength={12}
            maxLength={128}
            autoComplete={register ? "new-password" : "current-password"}
            required
          />
        </label>
        <p className="muted">Use at least 12 characters.</p>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button disabled={busy}>
          {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
        </button>
        <p>
          <Link href={register ? "/login" : "/register"}>
            {register
              ? "Already have an account? Sign in"
              : "Create an account →"}
          </Link>
        </p>
      </form>
    </div>
  );
}
