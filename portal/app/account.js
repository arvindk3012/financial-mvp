"use client";
import { useLanguage } from "./language";

import { GoogleButton } from "./growth";
import { useState, useEffect } from "react";
import { ArrowRight } from "lucide-react";
import { Brand, api } from "./common";
export default function Account({ signup = false }) {
  const tx = useLanguage();
  const [referral, setRef] = useState("");
  useEffect(() => {
    const ref = new URLSearchParams(location.search).get("ref");
    if (ref && /^[A-Za-z0-9_-]{20}$/.test(ref)) setRef(ref);
  }, []);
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
      setError(
        signup && e.message.startsWith("Beta registration is closed")
          ? tx(e.message, "बीटा पंजीकरण बंद है। मौजूदा ग्राहक साइन इन कर सकते हैं।")
          : e.message,
      );
      setBusy(false);
    }
  }
  return (
    <main className="auth">
      <Brand />
      <article>
        <h2>
          {signup
            ? tx("Create your workspace", "कार्यक्षेत्र बनाएँ")
            : tx("Welcome back", "फिर से स्वागत है")}
        </h2>
        <p>
          {signup
            ? tx(
                "One owner and one business. Use a test account and synthetic data during this pilot.",
                "एक मालिक और एक व्यवसाय। परीक्षण के लिए काल्पनिक डेटा का उपयोग करें।",
              )
            : tx(
                "Sign in to view your reports.",
                "रिपोर्ट देखने के लिए साइन इन करें।",
              )}
        </p>
        <GoogleButton referral={referral} />
        <form onSubmit={submit}>
          {signup && <input type="hidden" name="referral" value={referral} />}
          {referral && (
            <small>
              {tx(
                "Invitation applied. The inviter may earn a pilot reward.",
                "निमंत्रण लागू है। भेजने वाले को परीक्षण पुरस्कार मिल सकता है।",
              )}
            </small>
          )}
          {signup && (
            <label>
              {" "}
              {tx("Business name", "व्यवसाय का नाम")}{" "}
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
            {" "}
            {tx("Email", "ईमेल")}{" "}
            <input name="email" required type="email" autoComplete="username" />
          </label>
          <label>
            {" "}
            {tx("Password", "पासवर्ड")}{" "}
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
              {" "}
              {tx(
                "At least 12 characters, up to 72 bytes.",
                "कम से कम 12 अक्षर, अधिकतम 72 बाइट।",
              )}{" "}
            </small>
          )}
          {error && <p role="alert">{error}</p>}
          <button disabled={busy}>
            {busy
              ? tx("Please wait…", "कृपया प्रतीक्षा करें…")
              : signup
                ? tx("Create account", "खाता बनाएँ")
                : tx("Sign in", "साइन इन करें")}{" "}
            <ArrowRight />
          </button>
        </form>
        {!signup && (
          <a href="/access">{tx("Forgot password?", "पासवर्ड भूल गए?")}</a>
        )}
      </article>
      <a
        href={
          (signup ? "/login" : "/signup") + (referral ? "?ref=" + referral : "")
        }
      >
        {signup
          ? tx("Already registered? Sign in", "खाता है? साइन इन करें")
          : tx("New here? Create an account", "नए हैं? खाता बनाएँ")}
      </a>
      <a className="note" href="/policies">
        {tx("Privacy, terms & refunds", "गोपनीयता, शर्तें और वापसी")}
      </a>
    </main>
  );
}
