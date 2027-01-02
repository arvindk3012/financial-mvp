"use client";
import { useEffect, useState } from "react";
import { api, inr } from "./common";
import { useLanguage } from "./language";
import { usePanel } from "./panel";
import { Sparkles } from "lucide-react";

function download(text, month) {
  const url = URL.createObjectURL(
    new Blob([text], { type: "text/plain;charset=utf-8" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = "monthly-review-" + month + ".txt";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function Intelligence({ report }) {
  const t = useLanguage(),
    months = Object.keys(report.data.months).sort().reverse();
  const [month, select] = useState(months[0]),
    [balance, setBalance] = useState(0),
    [facts, set] = useState(null),
    [error, fail] = useState(""),
    [busy, wait] = useState(false),
    [external, consent] = useState(false),
    [log, record] = useState([]);
  const path = "reports/" + report.id + "/";
  useEffect(() => {
    let current = true;
    fail("");
    set(null);
    record([]);
    consent(false);
    api(path + "insights", { month, balance })
      .then((d) => {
        if (current) set(d);
      })
      .catch((e) => {
        if (current) fail(e.message);
      });
    return () => {
      current = false;
    };
  }, [path, month, balance]);
  async function ask(question) {
    wait(true);
    fail("");
    try {
      const result = await api(path + "advisor", {
        question,
        month,
        balance,
        language: t("en", "hi"),
        external,
      });
      set({ ...facts, usage: result.usage });
      record((old) => [{ question, ...result }, ...old].slice(0, 10));
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
      consent(false);
    }
  }
  const bank = report.kind === "bank";
  return (
    <article className="insight">
      <div className="split">
        <h3 className="inline">
          <Sparkles />
          {t("Financial intelligence", "वित्तीय विश्लेषण")}
        </h3>
        <select
          aria-label={t("Analysis month", "विश्लेषण माह")}
          disabled={busy}
          value={month}
          onChange={(e) => {
            select(e.target.value);
            setBalance(0);
          }}
        >
          {months.map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>
      </div>
      {error && <p role="alert">{error}</p>}
      {facts && (
        <>
          <div className="grid">
            <div>
              <small>{t("Report health", "रिपोर्ट स्वास्थ्य")}</small>
              <h3>{facts.score === null ? "—" : facts.score + " / 100"}</h3>
            </div>
            <div>
              <small>
                {bank ? t("Net movement", "शुद्ध बदलाव") : t("Profit", "लाभ")}
              </small>
              <h3>{inr(facts.net)}</h3>
            </div>
            <div>
              <small>{t("Gain if costs fall 5%", "लागत 5% घटने पर लाभ")}</small>
              <h3>{inr(facts.reduction)}</h3>
            </div>
          </div>
          <p>
            {t(
              "Check the largest costs below. A 5% cut assumes unchanged receipts. Exclude transfers and mandatory payments before planning savings.",
              "नीचे बड़े खर्च देखें। 5% बचत के अनुमान में आय स्थिर है। बचत तय करने से पहले ट्रांसफ़र और अनिवार्य भुगतान अलग करें।",
            )}
          </p>
          {facts.losses.length > 0 && (
            <>
              <b>
                {t(
                  "Products below break-even · whole file",
                  "घाटे वाले उत्पाद · पूरी फ़ाइल",
                )}
              </b>
              <p>
                {t(
                  "Check pricing and unit costs. Closing these gaps would bring each product to break-even.",
                  "कीमत और इकाई लागत जाँचें। इन राशियों से प्रत्येक उत्पाद का घाटा पूरा होगा।",
                )}
              </p>
              {facts.losses.map(([name, gap]) => (
                <p className="split" key={name}>
                  {name}
                  <b>{inr(gap)}</b>
                </p>
              ))}
            </>
          )}
          {facts.loss > 0 && (
            <p>
              {t("Gap to break even", "घाटा भरने के लिए")} · {inr(facts.loss)}
            </p>
          )}
          <details>
            <summary>{t("How is this scored?", "स्कोर कैसे बनता है?")}</summary>
            <p>
              {t(
                "Half reflects the share of non-negative months in the latest consecutive period (up to 12). Half reflects this month’s surplus ratio, capped at 20%. No score without receipts. This is a report indicator only.",
                "आधा स्कोर लगातार अधिकतम 12 महीनों में बिना घाटे वाले महीनों के अनुपात से, आधा इस महीने के अधिशेष अनुपात (अधिकतम 20%) से है। आय के बिना स्कोर उपलब्ध नहीं है।",
              )}
            </p>
          </details>
          <details open>
            <summary>
              {bank
                ? t("Projected closing balances", "अनुमानित अंतिम शेष")
                : t("Projected cumulative profit", "अनुमानित संचयी लाभ")}
            </summary>
            {Object.keys(facts.projections).length ? (
              <>
                <p>
                  {t(
                    "Uses the last three months’ average net amount. Assumes complete months and no change in activity.",
                    "पिछले तीन महीनों की औसत शुद्ध राशि पर आधारित। पूरे महीने और स्थिर गतिविधि मानी गई है।",
                  )}
                </p>
                {bank && (
                  <form
                    className="actions"
                    onSubmit={(e) => {
                      e.preventDefault();
                      setBalance(
                        Math.round(Number(e.currentTarget.amount.value) * 100),
                      );
                    }}
                  >
                    <label>
                      {t(
                        "Closing balance for selected month (₹)",
                        "चुने माह का अंतिम शेष (₹)",
                      )}
                      <input
                        name="amount"
                        type="number"
                        required
                        min="-100000000000"
                        max="100000000000"
                        step=".01"
                        defaultValue={balance / 100}
                      />
                    </label>
                    <button disabled={busy} className="ghost">
                      {t("Recalculate", "फिर गणना करें")}
                    </button>
                    <small>
                      {t("Using", "आधार")} {inr(balance)}
                    </small>
                  </form>
                )}
                <div className="grid">
                  {Object.entries(facts.projections).map(([k, v]) => (
                    <div key={k}>
                      <small>{k}</small>
                      <h3>{inr(v)}</h3>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <p>
                {t(
                  "Three consecutive months are required.",
                  "तीन लगातार महीने आवश्यक हैं।",
                )}
              </p>
            )}
          </details>
          <details>
            <summary>
              {t("Unusual spending", "असामान्य खर्च")} · {facts.flags.length}
            </summary>
            <p>
              {t(
                "Flags monthly costs at least 25% above the preceding three-month median. Review possible transfers or one-off charges.",
                "पिछले तीन महीनों की मध्यिका से कम से कम 25% अधिक खर्च दिखाता है। ट्रांसफ़र या एकमुश्त भुगतान जाँचें।",
              )}
            </p>
            {facts.consecutive < 4 && (
              <p>
                {t("Insufficient recent history.", "हाल का डेटा अपर्याप्त है।")}
              </p>
            )}
            {facts.flags.map((f) => (
              <p key={f.month}>
                {f.month} · {inr(f.actual)} {t("vs median", "मध्यिका")}{" "}
                {inr(f.baseline)}
              </p>
            ))}
          </details>
          <details>
            <summary>
              {bank
                ? t(
                    "Estimated expense categories · whole file",
                    "अनुमानित खर्च श्रेणियाँ · पूरी फ़ाइल",
                  )
                : t(
                    "Top product costs · whole file",
                    "प्रमुख उत्पाद लागत · पूरी फ़ाइल",
                  )}
            </summary>
            {facts.breakdown.map(([key, v]) => (
              <p key={key} className="split">
                <span>{key}</span>
                <b>{inr(v)}</b>
              </p>
            ))}
            {facts.remaining > 0 && (
              <p>
                {t("Remaining", "शेष")} · {inr(facts.remaining)}
              </p>
            )}
          </details>
          <h3>{t("Report assistant", "रिपोर्ट सहायक")}</h3>
          <small>
            {facts.usage.used} / {facts.usage.limit}{" "}
            {t(
              "monthly requests · Each question or review uses one. Verify estimates independently.",
              "मासिक अनुरोध · हर प्रश्न या समीक्षा पर एक अनुरोध। अनुमान स्वयं जाँचें।",
            )}
          </small>
          {facts.usage.external && (
            <label className="inline">
              <input
                type="checkbox"
                checked={external}
                disabled={busy}
                onChange={(e) => consent(e.target.checked)}
              />
              {t(
                "Send this question and aggregate figures including balance projections to OpenAI once. Avoid personal details.",
                "इस प्रश्न और अनुमानित शेष सहित कुल आँकड़े एक बार OpenAI को भेजें। व्यक्तिगत विवरण न लिखें।",
              )}
            </label>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const q = e.currentTarget.question.value.trim();
              if (q) {
                ask(q);
                e.currentTarget.reset();
              }
            }}
          >
            <label>
              {t(
                "Ask about profit, costs, score, savings, anomalies or forecast",
                "लाभ, खर्च, स्कोर, बचत, असामान्य खर्च या पूर्वानुमान पूछें",
              )}
              <input name="question" required maxLength={500} disabled={busy} />
            </label>
            <div className="actions">
              <button disabled={busy || facts.usage.used >= facts.usage.limit}>
                {t("Ask", "पूछें")}
              </button>
              <button
                className="ghost"
                type="button"
                disabled={busy || facts.usage.used >= facts.usage.limit}
                onClick={() => ask("")}
              >
                {t("Generate monthly review", "मासिक समीक्षा बनाएँ")}
              </button>
            </div>
          </form>
          <div aria-live="polite">
            {busy && <p>{t("Analysing…", "विश्लेषण जारी है…")}</p>}
            {log.map((entry, i) => (
              <div className="answer" key={i}>
                <small>
                  {entry.status === "complete"
                    ? "OpenAI"
                    : entry.status === "fallback"
                      ? t(
                          "AI unavailable · local result",
                          "AI अनुपलब्ध · स्थानीय परिणाम",
                        )
                      : t("Local assistant", "स्थानीय सहायक")}
                </small>
                <h4>{entry.question || month}</h4>
                <p>{entry.text}</p>
                {!entry.question && (
                  <button
                    className="ghost"
                    onClick={() =>
                      download(
                        month + " · " + entry.status + "\n" + entry.text,
                        month,
                      )
                    }
                  >
                    {t("Download review", "समीक्षा डाउनलोड करें")}
                  </button>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </article>
  );
}

export function Loan() {
  const t = useLanguage(),
    [result, set] = useState(null),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  async function calculate(e) {
    e.preventDefault();
    wait(true);
    fail("");
    set(null);
    const data = Object.fromEntries(
      [...new FormData(e.currentTarget)]
        .filter(([, v]) => v !== "")
        .map(([k, v]) => [
          k,
          k === "target" ? Number(v) : Math.round(Number(v) * 100),
        ]),
    );
    try {
      set(await api("loan-scenario", data));
    } catch (e) {
      fail(t(e.message, "किस्त और इनपुट जाँचें। अधिकतम अवधि 600 महीने है।"));
    } finally {
      wait(false);
    }
  }
  return (
    <article className="insight">
      <h2>{t("Loan payoff comparison", "ऋण भुगतान तुलना")}</h2>
      <p>
        {t(
          "Compare a fixed EMI with an extra monthly payment. Interest accrues monthly on the reducing balance. No fees, tax effects or rate changes. Inputs are not saved.",
          "तय ईएमआई और अतिरिक्त मासिक भुगतान की तुलना करें। घटते शेष पर मासिक ब्याज। शुल्क, कर और दर परिवर्तन शामिल नहीं हैं। इनपुट सहेजे नहीं जाते।",
        )}
      </p>
      <form onSubmit={calculate} onChange={() => set(null)}>
        <div className="fields">
          {[
            ["principal", t("Outstanding principal (₹)", "बकाया मूलधन (₹)")],
            ["rate_bps", t("Annual rate (%)", "वार्षिक दर (%)")],
            ["emi", t("Current EMI (₹)", "वर्तमान ईएमआई (₹)")],
            ["extra", t("Extra each month (₹)", "अतिरिक्त मासिक भुगतान (₹)")],
          ].map(([name, label]) => (
            <label key={name}>
              {label}
              <input
                required
                disabled={busy}
                type="number"
                min={["emi", "principal"].includes(name) ? 0.01 : 0}
                max={name === "rate_bps" ? 100 : 10000000000}
                step=".01"
                name={name}
              />
            </label>
          ))}
        </div>
        <label>
          {t(
            "Target payoff in months (optional)",
            "लक्ष्य अवधि महीनों में (वैकल्पिक)",
          )}
          <input
            type="number"
            name="target"
            min="1"
            max="600"
            disabled={busy}
          />
        </label>
        <button disabled={busy}>
          {t("Compare payments", "भुगतान तुलना करें")}
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
      {result?.minimum_extra != null && (
        <p>
          {t(
            "Minimum extra per month to meet your target",
            "लक्ष्य के लिए न्यूनतम अतिरिक्त मासिक भुगतान",
          )}{" "}
          · {inr(result.minimum_extra)}
        </p>
      )}
      {result && (
        <>
          <div className="grid">
            {[result.base, result.faster].map((s, i) => (
              <div key={i}>
                <small>
                  {i
                    ? t("With extra payment", "अतिरिक्त भुगतान सहित")
                    : t("Current EMI", "वर्तमान ईएमआई")}
                </small>
                <h3>
                  {s.months} {t("months", "महीने")}
                </h3>
                {t("Interest", "ब्याज")} · {inr(s.interest)}
              </div>
            ))}
            <div>
              <small>{t("Interest saved", "ब्याज बचत")}</small>
              <h3>{inr(result.saved)}</h3>
              {result.base.months - result.faster.months}{" "}
              {t("months earlier", "महीने पहले")}
            </div>
          </div>
        </>
      )}
    </article>
  );
}

export function AIAdmin() {
  const t = useLanguage(),
    { data, run, notice, busy } = usePanel("admin/ai");
  if (!data) return notice;
  const usd = (n) => "$" + (n / 1000000).toFixed(6);
  return (
    <article className="insight">
      <h3>
        {t("Assistant usage & estimated cost", "सहायक उपयोग और अनुमानित लागत")}
      </h3>
      {notice}
      <details>
        <summary>{t("Advanced AI settings", "उन्नत एआई सेटिंग")}</summary>
        {data.provider ? (
          <form
            key={JSON.stringify(data.provider)}
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              run(() =>
                api("admin/provider", {
                  model: f.get("model"),
                  enabled: f.has("enabled"),
                  input_rate: f.get("input_rate"),
                  output_rate: f.get("output_rate"),
                }),
              );
            }}
          >
            <p>
              {t(
                "Use an OpenAI Chat Completions model supported by your server. Rates in USD per million tokens affect estimates only. The API key stays on the server.",
                "सर्वर समर्थित OpenAI मॉडल लें। प्रति दस लाख टोकन की डॉलर दर केवल अनुमान के लिए है। कुंजी सर्वर पर रहती है।",
              )}
            </p>
            <label className="inline">
              <input
                type="checkbox"
                name="enabled"
                defaultChecked={data.provider.enabled}
              />
              {t("Allow verified users to opt in", "सत्यापित ग्राहकों को अनुमति दें")}
            </label>
            <label>
              {t("Model ID", "मॉडल आईडी")}
              <input
                required
                name="model"
                defaultValue={data.provider.model}
                maxLength={100}
              />
            </label>
            <div className="fields">
              {["input_rate", "output_rate"].map((k, i) => (
                <label key={k}>
                  {i
                    ? t("Output rate", "आउटपुट दर")
                    : t("Input rate", "इनपुट दर")}
                  <input
                    required
                    inputMode="decimal"
                    name={k}
                    defaultValue={data.provider[k]}
                  />
                </label>
              ))}
            </div>
            <button disabled={busy}>
              {t("Save AI settings", "एआई सेटिंग सहेजें")}
            </button>
          </form>
        ) : (
          <p>
            {t(
              "Local analysis only. Configure the OpenAI credentials, model and rates on the server to enable advanced controls.",
              "केवल स्थानीय विश्लेषण। उन्नत नियंत्रण के लिए सर्वर पर OpenAI कुंजी, मॉडल और दरें सेट करें।",
            )}
          </p>
        )}
      </details>
      <p>
        {data.month} UTC ·{" "}
        {usd(
          data.rows
            .filter((r) => r.month === data.month)
            .reduce((a, r) => a + r.micro_usd, 0),
        )}
      </p>
      <small>
        {t(
          "Configured token prices. Missing usage on failed requests can understate costs. Limits apply per account per UTC month.",
          "निर्धारित टोकन दरें। विफल अनुरोधों की लागत अधूरी हो सकती है। हर खाते की मासिक सीमा UTC में है।",
        )}
      </small>
      <div className="grid">
        {Object.entries(data.limits).map(([tier, n]) => (
          <form
            key={tier + n}
            onSubmit={(e) => {
              e.preventDefault();
              const allowance = Number(e.currentTarget.allowance.value);
              run(() =>
                api("admin/ai/" + encodeURIComponent(tier), { allowance }),
              );
            }}
          >
            <label>
              {tier} · {n}
              <input
                name="allowance"
                type="number"
                min="0"
                max="10000"
                required
                defaultValue={n}
              />
            </label>
            <button className="ghost" disabled={busy}>
              {t("Update limit", "सीमा अपडेट करें")}
            </button>
          </form>
        ))}
      </div>
      <div className="tablewrap">
        <table>
          <thead>
            <tr>
              {[
                "UTC",
                t("Tier", "योजना"),
                t("Model", "मॉडल"),
                t("Status", "स्थिति"),
                t("Calls", "अनुरोध"),
                t("Input tokens", "इनपुट टोकन"),
                t("Output tokens", "आउटपुट टोकन"),
                "USD",
              ].map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r, i) => (
              <tr key={i}>
                <td>{r.month}</td>
                <td>{r.tier}</td>
                <td>{r.model}</td>
                <td>{r.status}</td>
                <td>{r.count}</td>
                <td>{r.inputs}</td>
                <td>{r.outputs}</td>
                <td>{usd(r.micro_usd)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </article>
  );
}
