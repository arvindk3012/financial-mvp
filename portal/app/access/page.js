"use client";
import { useEffect, useState } from "react";
import { Brand, api } from "../common";
import { useLanguage } from "../language";
export default function Access() {
  const t = useLanguage(),
    [link, set] = useState(null),
    [done, finish] = useState(false),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  useEffect(() => {
    const [kind, token] = location.hash.slice(1).split("/");
    set({ kind, token });
  }, []);
  if (!link) return null;
  const { kind, token } = link,
    verify = kind === "verify";
  async function submit(e) {
    e.preventDefault();
    wait(true);
    fail("");
    try {
      const data = Object.fromEntries(new FormData(e.currentTarget));
      if (kind) {
        await api("access/" + kind, { token, ...data });
        history.replaceState(null, "", "/access");
      } else await api("forgot", data);
      finish(true);
    } catch (err) {
      fail(
        t(
          err.message,
          kind
            ? "पासवर्ड जाँचें या नया लिंक माँगें।"
            : "ईमेल सेवा उपलब्ध नहीं है। बाद में कोशिश करें।",
        ),
      );
    } finally {
      wait(false);
    }
  }
  return (
    <main className="auth">
      <Brand />
      <article>
        <h2>
          {verify
            ? t("Verify email", "ईमेल सत्यापित करें")
            : t("Reset password", "पासवर्ड बदलें")}
        </h2>
        {done ? (
          <p role="status">
            {kind
              ? t("Done. Sign in again.", "पूरा हुआ। फिर से साइन इन करें।")
              : t(
                  "If registered, check your inbox for a link valid for 20 minutes.",
                  "यदि खाता मौजूद है तो ईमेल देखें। लिंक 20 मिनट तक मान्य है।",
                )}
          </p>
        ) : (
          <form onSubmit={submit}>
            {kind ? (
              <label>
                {verify
                  ? t("Current password", "वर्तमान पासवर्ड")
                  : t(
                      "New password (12 characters minimum, 72 bytes maximum)",
                      "नया पासवर्ड (कम से कम 12 अक्षर, अधिकतम 72 बाइट)",
                    )}
                <input
                  name="password"
                  type="password"
                  required
                  minLength={12}
                  maxLength={72}
                  autoComplete={verify ? "current-password" : "new-password"}
                />
              </label>
            ) : (
              <label>
                {t("Email", "ईमेल")}
                <input name="email" type="email" required />
              </label>
            )}
            {error && <p role="alert">{error}</p>}
            <button disabled={busy}>
              {kind ? t("Confirm", "पुष्टि करें") : t("Send reset link", "लिंक भेजें")}
            </button>
          </form>
        )}
      </article>
      <a href="/login">{t("Sign in", "साइन इन करें")}</a>
    </main>
  );
}
