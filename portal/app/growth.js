"use client";
import { useState, useEffect } from "react";
import { api, inr } from "./common";
import { usePanel } from "./panel";
import { useLanguage } from "./language";

export function GoogleButton({ link = false, referral = "" }) {
  const t = useLanguage(),
    { data } = usePanel("google/config"),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  useEffect(() => {
    const result = new URLSearchParams(window.location.search).get("google");
    if (result)
      fail(
        result === "closed"
          ? t(
              "Beta registration is closed. Existing customers can sign in.",
              "बीटा पंजीकरण बंद है। मौजूदा ग्राहक साइन इन कर सकते हैं।",
            )
          : result === "link"
            ? t(
                "Sign in with your password, verify your account and link Google in Settings.",
                "पासवर्ड से प्रवेश करें, खाता सत्यापित करें और सेटिंग में Google जोड़ें।",
              )
            : t(
                "Google sign-in failed. Try again.",
                "Google प्रवेश विफल। फिर प्रयास करें।",
              ),
      );
  }, []);
  if (!data?.enabled) return null;
  return (
    <>
      <button
        className="ghost google"
        disabled={busy}
        onClick={async () => {
          try {
            wait(true);
            const result = await api("google/start", { link, referral });
            location.assign(result.url);
          } catch (e) {
            fail(e.message);
            wait(false);
          }
        }}
      >
        {link
          ? t("Link verified Google account", "सत्यापित Google खाता जोड़ें")
          : t("Continue with Google", "Google से जारी रखें")}
      </button>
      {error && <p role="alert">{error}</p>}
    </>
  );
}

export function Welcome({ show, startReport }) {
  const t = useLanguage(),
    { data, run, busy, notice } = usePanel("growth");
  if (!data?.show) return null;
  const options = {
    ledger: t("Compare sales and costs", "बिक्री और लागत"),
    bank: t("Track bank cash flow", "बैंक नकदी प्रवाह"),
    loan: t("Plan an EMI payoff", "ईएमआई योजना"),
  };
  function save(goal, finished = false) {
    run(async () => {
      await api("welcome", { goal, finished });
      if (finished && goal !== "skip") {
        if (goal === "loan") show("Loan planner");
        else startReport(goal);
      }
    });
  }
  return (
    <article className="welcome">
      <div className="split">
        <small>{data.goal ? "02 / 02" : "01 / 02"}</small>
        <button
          className="ghost"
          disabled={busy}
          onClick={() => save("skip", true)}
        >
          {t("Skip setup", "अभी छोड़ें")}
        </button>
      </div>
      {notice}
      {!data.goal ? (
        <>
          <h3>{t("What would you like to explore?", "आप क्या देखना चाहेंगे?")}</h3>
          <div className="actions">
            {Object.entries(options).map(([key, label]) => (
              <button key={key} disabled={busy} onClick={() => save(key)}>
                {label}
              </button>
            ))}
          </div>
        </>
      ) : (
        <>
          <h3>{options[data.goal]}</h3>
          <p>
            {data.goal === "loan"
              ? t(
                  "Try a sample loan balance and compare monthly payments.",
                  "काल्पनिक ऋण राशि से मासिक भुगतान की तुलना करें।",
                )
              : t(
                  "Download a sample, then select it in the report form to practise.",
                  "नमूना डाउनलोड करें और रिपोर्ट फ़ॉर्म में चुनें।",
                )}
          </p>
          <div className="actions">
            {data.goal !== "loan" && (
              <a href={"/" + data.goal + ".csv"} download>
                {t("Download sample", "नमूना डाउनलोड करें")}
              </a>
            )}
            <button disabled={busy} onClick={() => save(data.goal, true)}>
              {t("Finish setup", "सेटअप पूरा करें")}
            </button>
            <button className="ghost" disabled={busy} onClick={() => save("")}>
              {t("Back", "वापस")}
            </button>
          </div>
        </>
      )}
    </article>
  );
}

export function Referrals({ me, settings = false }) {
  const t = useLanguage(),
    { data, notice, busy, run } = usePanel("growth"),
    [copied, set] = useState(false);
  if (!data) return notice;
  if (settings)
    return (
      <>
        {data.linked ? (
          <p>{t("Google account connected", "Google खाता जुड़ा है")}</p>
        ) : (
          me.verified && <GoogleButton link />
        )}
      </>
    );
  const url = window.location.origin + "/signup?ref=" + data.code;
  return (
    <div className="commerce">
      <article>
        <h2>{t("Invite a business", "व्यवसाय को आमंत्रित करें")}</h2>
        <p>
          {t(
            "Earn one extra monthly report for each verified referral with a saved report. Up to five extra reports while both accounts remain eligible.",
            "हर सत्यापित आमंत्रित खाते की पहली रिपोर्ट पर प्रति माह एक अतिरिक्त रिपोर्ट। पात्र खातों के लिए अधिकतम पाँच।",
          )}
        </p>
        {notice}
        {!me.verified ? (
          <p>{t("Verify your email to invite others.", "ईमेल सत्यापित करें।")}</p>
        ) : !data.code ? (
          <button
            disabled={busy}
            onClick={() => run(() => api("partner/create", {}))}
          >
            {t("Create invite link", "लिंक बनाएँ")}
          </button>
        ) : (
          <>
            <label>
              {t("Your invite link", "आपका लिंक")}
              <input readOnly value={url} onFocus={(e) => e.target.select()} />
            </label>
            <button
              className="ghost"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(url);
                  set(true);
                } catch {
                  window.prompt(t("Copy this link", "लिंक कॉपी करें"), url);
                }
              }}
            >
              {copied ? t("Copied", "कॉपी हुआ") : t("Copy link", "लिंक कॉपी करें")}
            </button>
            <p>
              {t("Signups", "पंजीकरण")} · {data.referrals} ·{" "}
              {t("Monthly bonus", "मासिक बोनस")} +{data.bonus}
            </p>
            <h3>{t("Affiliate pilot", "एफिलिएट परीक्षण")}</h3>
            <p>
              {t(
                "After approval, share the same link. Commission applies to each new referral’s first test payment. Refunded amounts are excluded. No real payouts.",
                "स्वीकृति के बाद यही लिंक साझा करें। नए रेफरल के पहले परीक्षण भुगतान पर कमीशन मिलता है। वापसी की राशि शामिल नहीं है। वास्तविक भुगतान नहीं होगा।",
              )}
            </p>
            {data.status === "referral" ? (
              <button
                disabled={busy}
                onClick={() => run(() => api("partner/apply", {}))}
              >
                {t("Apply as affiliate", "आवेदन करें")}
              </button>
            ) : (
              <p>
                {t(
                  data.status,
                  { approved: "स्वीकृत", pending: "लंबित", declined: "अस्वीकृत" }[
                    data.status
                  ],
                )}{" "}
                · {data.percent}% · {t("Simulated credit", "परीक्षण क्रेडिट")}{" "}
                {inr(data.commission)}
              </p>
            )}
          </>
        )}
      </article>
    </div>
  );
}

export function GrowthAdmin({ me, section, select }) {
  const t = useLanguage(),
    { data, run, busy, notice } = usePanel("admin/growth");
  if (!data) return notice;
  const labels = {
    https: t("HTTPS origin", "HTTPS पता"),
    google: t("Google configured", "Google कॉन्फ़िगरेशन"),
    email: t("Email enabled", "ईमेल सक्रिय"),
    pricing: t("Active pricing", "सक्रिय कीमत"),
    payments_off: t("Checkout off", "भुगतान बंद"),
    live_disabled: t("Live payments blocked", "लाइव भुगतान अवरुद्ध"),
  };
  return (
    <article className="insight">
      {section === "summary" ? (
        <>
          <h3>{t("Acquisition & retention", "ग्राहक और वापसी")}</h3>
          {notice}
          <div className="grid">
            {[
              [t("Accounts", "खाते"), data.accounts],
              [t("Referred", "रेफरल"), data.referred],
              [t("Setup completed", "सेटअप पूर्ण"), data.onboarded],
              [t("Report creators", "रिपोर्ट निर्माता"), data.activated],
            ].map(([k, v]) => (
              <div key={k}>
                <small>{k}</small>
                <h3>{v}</h3>
              </div>
            ))}
          </div>
          <div className="charts adminPlots">
            <article className="trend">
              <h3>{t("Signups by month", "मासिक पंजीकरण")}</h3>
              <div className="scroll">
                <div className="bars">
                  {[...data.rows]
                    .sort((a, b) => a.month.localeCompare(b.month))
                    .map((r) => (
                      <div className="pair" key={r.month}>
                        <div
                          style={{
                            height:
                              (100 * r.joined) /
                                Math.max(1, ...data.rows.map((r) => r.joined)) +
                              "%",
                          }}
                        />
                        <small>{r.month.slice(2)}</small>
                        <b>{r.joined}</b>
                      </div>
                    ))}
                </div>
              </div>
            </article>
            <article className="usage">
              <h3>{t("Report adoption", "रिपोर्ट उपयोग")}</h3>
              <div
                className="ring"
                style={{
                  "--used":
                    (100 * data.activated) / Math.max(data.accounts, 1) + "%",
                }}
              >
                <div>
                  <b>
                    {data.accounts
                      ? Math.round((100 * data.activated) / data.accounts) + "%"
                      : "—"}
                  </b>
                  <small>
                    {data.activated} / {data.accounts}
                  </small>
                </div>
              </div>
              <button className="ghost" onClick={() => select("customers")}>
                {t("View accounts", "खाते देखें")}
              </button>
            </article>
          </div>
          <details>
            <summary>
              {t("Monthly retention & revenue", "मासिक वापसी और आय")}
            </summary>
            <p>
              {t(
                "Retention shows how many of last month’s report creators created a report again. Current month is partial. Test refunds reduce the original sale month.",
                "वापसी पिछले माह से दोबारा रिपोर्ट बनाने वाले खाते दिखाती है। चालू माह अधूरा है। रिफंड मूल बिक्री माह से घटते हैं।",
              )}
            </p>
            <div className="tablewrap">
              <table>
                <thead>
                  <tr>
                    {[
                      "UTC",
                      t("Signups", "पंजीकरण"),
                      t("Creators", "निर्माता"),
                      t("Retained", "वापसी"),
                      t("Buyers", "खरीदार"),
                      t("Test gross", "कुल परीक्षण"),
                      t("Test net", "शुद्ध परीक्षण"),
                      t("Credits", "क्रेडिट"),
                    ].map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.rows.map((r) => (
                    <tr key={r.month}>
                      <td>{r.month}</td>
                      <td>{r.joined}</td>
                      <td>{r.active}</td>
                      <td>
                        {r.prior
                          ? r.retained +
                            "/" +
                            r.prior +
                            " (" +
                            Math.round((100 * r.retained) / r.prior) +
                            "%)"
                          : "—"}
                      </td>
                      <td>{r.buyers}</td>
                      <td>{inr(r.gross)}</td>
                      <td>{inr(r.net)}</td>
                      <td>{inr(r.commission)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      ) : (
        <>
          <h3>{t("Affiliate applications", "एफिलिएट आवेदन")}</h3>
          {data.partners
            .filter((p) => p.status !== "referral")
            .map((p) => (
              <form
                className="actions"
                key={p.id + p.status + p.percent}
                onSubmit={(e) => {
                  e.preventDefault();
                  const form = e.currentTarget;
                  const percent = Number(form.percent.value),
                    status = e.nativeEvent.submitter.value;
                  run(() => api("admin/partner/" + p.id, { percent, status }));
                }}
              >
                <p>
                  {p.email} · {p.status} · {p.signups} · {inr(p.commission)}
                </p>
                {p.id !== me.id && (
                  <>
                    <label>
                      {t("New signups %", "नए पंजीकरण %")}
                      <input
                        required
                        type="number"
                        name="percent"
                        min="1"
                        max="50"
                        defaultValue={p.percent || 10}
                      />
                    </label>
                    <button disabled={busy} value="approved">
                      {t("Approve rate", "दर स्वीकारें")}
                    </button>
                    <button className="ghost" disabled={busy} value="declined">
                      {t("Decline", "अस्वीकार")}
                    </button>
                  </>
                )}
              </form>
            ))}
          <h3>{t("Launch configuration", "लॉन्च कॉन्फ़िगरेशन")}</h3>
          <p>
            {t(
              "Configuration only. Provider tests and business approval are separate.",
              "केवल कॉन्फ़िगरेशन। प्रदाता परीक्षण और व्यावसायिक स्वीकृति अलग हैं।",
            )}
          </p>
          <div className="grid">
            {Object.entries(data.checks).map(([key, value]) => (
              <div key={key}>
                {labels[key]} · {value ? t("Yes", "हाँ") : t("No", "नहीं")}
              </div>
            ))}
          </div>
        </>
      )}{" "}
    </article>
  );
}

export function Change({ data, run, busy }) {
  const t = useLanguage(),
    [quote, set] = useState(null);
  if (!data?.change) return null;
  const { change, subscription, plans } = data;
  const options = plans.filter(
    (p) =>
      p.period === subscription.terms.period &&
      p.code !== subscription.terms.code,
  );
  return (
    <article>
      <h3>{t("Change at renewal", "नवीनीकरण पर बदलें")}</h3>
      <p>
        {change.effective.slice(0, 10)} UTC ·{" "}
        {t(
          "Current access continues until renewal. Only same-cycle test plans are eligible. Existing discounts do not transfer.",
          "नवीनीकरण तक वर्तमान पहुँच जारी है। केवल समान अवधि की परीक्षण योजनाएँ पात्र हैं। छूट स्थानांतरित नहीं होगी।",
        )}
      </p>
      {change.target ? (
        <p>
          {change.target.name} · {inr(change.target.amount)} ·{" "}
          {change.status === "scheduled"
            ? t("Scheduled", "निर्धारित")
            : t("Contact support to confirm", "पुष्टि के लिए सहायता लें")}
        </p>
      ) : (
        <>
          <div className="actions">
            {options.map((p) => (
              <button
                disabled={busy}
                key={p.code}
                className="ghost"
                onClick={() => {
                  set(null);
                  run(async () => set(await api("quote", { plan: p.code })));
                }}
              >
                {p.name} · {inr(p.amount)}
              </button>
            ))}
          </div>
          {!options.length && (
            <p>{t("No other eligible plan.", "अन्य पात्र योजना नहीं है।")}</p>
          )}
          {quote && (
            <>
              <p>
                {quote.name} · {quote.quota} {t("reports/month", "रिपोर्ट/माह")}{" "}
                · {inr(quote.amount)} / {quote.period}
              </p>
              <button
                disabled={busy}
                onClick={() =>
                  confirm(
                    t(
                      "Confirm this recurring test price?",
                      "आवर्ती परीक्षण मूल्य की पुष्टि करें?",
                    ),
                  ) &&
                  run(() =>
                    api("change-plan", {
                      plan: quote.code,
                      quote: quote.quote,
                    }),
                  )
                }
              >
                {quote.amount > subscription.terms.amount
                  ? t("Schedule upgrade", "अपग्रेड तय करें")
                  : quote.amount < subscription.terms.amount
                    ? t("Schedule downgrade", "डाउनग्रेड तय करें")
                    : t("Switch plan", "योजना बदलें")}
              </button>
            </>
          )}
        </>
      )}
    </article>
  );
}
