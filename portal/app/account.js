"use client";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { Brand, api } from "./common";
export default function Account({ signup = false }) {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api(
        signup ? "register" : "login",
        Object.fromEntries(new FormData(event.currentTarget)),
      );
      window.location.replace("/workspace");
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }
  return (
    <main className="auth">
      <Brand />
      <article>
        <h2>{signup ? "Create your workspace" : "Welcome back"}</h2>
        <p>
          {signup
            ? "One owner and one business. Use a test account and synthetic data during this pilot."
            : "Sign in to view your reports."}
        </p>
        <form onSubmit={submit}>
          {signup && (
            <label>
              Business name
              <input
                name="business"
                required
                maxLength={32}
                pattern="[ -~]+"
                title="Use up to 32 printable ASCII characters"
                autoComplete="organization"
              />
            </label>
          )}
          <label>
            Email
            <input name="email" required type="email" autoComplete="username" />
          </label>
          <label>
            Password
            <input
              name="password"
              required
              type="password"
              minLength={12}
              maxLength={72}
              autoComplete={signup ? "new-password" : "current-password"}
            />
          </label>
          {signup && (
            <small>
              At least 12 characters, up to 72 bytes. Email recovery is
              unavailable during this pilot.
            </small>
          )}
          {error && <p role="alert">{error}</p>}
          <button disabled={busy}>
            {busy ? "Please wait…" : signup ? "Create account" : "Sign in"}{" "}
            <ArrowRight />
          </button>
        </form>
      </article>
      <a href={signup ? "/login" : "/signup"}>
        {signup ? "Already registered? Sign in" : "New here? Create an account"}
      </a>
    </main>
  );
}
