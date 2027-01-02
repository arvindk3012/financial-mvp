"use client";
import { useState, useEffect } from "react";
import { Sparkles, Download, MessageCircle, Files } from "lucide-react";
import { api, inr } from "../common";
import { useLanguage } from "../language";
import { defaults, PdfTools } from "./tools";
import NewReport from "./guide";
import "./centre.css";

function save(text) {
  const url = URL.createObjectURL(
    new Blob([text], { type: "text/plain;charset=utf-8" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "financial-review.txt";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function History({ resume }) {
  const t = useLanguage(),
    [rows, set] = useState(null),
    [error, fail] = useState("");
  useEffect(() => {
    api("centre/history")
      .then(set)
      .catch((e) => fail(e.message));
  }, []);
  async function remove(id) {
    if (!confirm(t("Delete this saved answer?", "यह सहेजा जवाब हटाएँ?"))) return;
    try {
      await api("centre/history/" + id + "/remove", {});
      set((old) => old.filter((x) => x.id !== id));
    } catch (e) {
      fail(e.message);
    }
  }
  return (
    <article>
      <h3>{t("Saved conversations", "सहेजे गए संवाद")}</h3>
      {error && <p role="alert">{error}</p>}
      {!rows && !error && <p>…</p>}
      {rows?.length === 0 && (
        <p>
          {t(
            "Choose Save this exchange before asking to keep a copy here.",
            "यहाँ रखने के लिए प्रश्न से पहले संवाद सहेजें चुनें।",
          )}
        </p>
      )}
      {rows?.map((r) => (
        <details key={r.id}>
          <summary>
            {r.title} · {r.period} ·{" "}
            {r.question || t("Executive summary", "कार्यकारी सारांश")}
          </summary>
          <small>
            {new Date(r.created).toLocaleString()} · {r.status}
          </small>
          <p className="aiAnswer">{r.answer}</p>
          <div className="actions">
            <button onClick={() => resume(r)}>
              {t("Reopen report", "रिपोर्ट खोलें")}
            </button>
            <button
              className="ghost"
              onClick={() =>
                save([r.title, r.period, r.question, r.answer].join("\n"))
              }
            >
              {t("Download", "डाउनलोड")}
            </button>
            <button className="ghost" onClick={() => remove(r.id)}>
              {t("Delete", "हटाएँ")}
            </button>
          </div>
        </details>
      ))}
    </article>
  );
}
export default function Centre({ me, reports, refresh, chat = false }) {
  const t = useLanguage(),
    [view, go] = useState(chat ? "chat" : reports.length ? "basic" : "upload"),
    [id, select] = useState(reports[0]?.id || ""),
    [period, month] = useState(""),
    [report, set] = useState(null),
    [file, load] = useState(null),
    [error, fail] = useState("");
  useEffect(() => {
    let active = true;
    set(null);
    fail("");
    if (id)
      api("reports/" + id)
        .then((r) => {
          if (active) set(r);
        })
        .catch((e) => {
          if (active) fail(e.message);
        });
    return () => {
      active = false;
    };
  }, [id]);
  const months = Object.keys(report?.data.months || {})
      .sort()
      .reverse(),
    chosen = period || months[0];
  function switchReport(key, m = "") {
    select(key);
    month(m);
  }
  const analysis = ["basic", "chat"].includes(view);
  return (
    <section className="aiCentre">
      <article className="aiIntro">
        <h2>
          <Sparkles />
          {t("AI Financial Intelligence Centre", "एआई वित्तीय विश्लेषण केंद्र")}
        </h2>
        <p>
          {t(
            "Start with saved figures. Basic analysis runs locally and uses no assistant requests.",
            "सहेजे आँकड़ों से शुरू करें। मूल विश्लेषण स्थानीय है और सहायक कोटा नहीं लेता।",
          )}
        </p>
        <div className="actions">
          {[
            ["basic", t("Basic analysis", "मूल विश्लेषण")],
            ["chat", t("Conversation", "बातचीत")],
            ["upload", t("Analyse document", "दस्तावेज़ विश्लेषण")],
            ["history", t("AI history", "एआई इतिहास")],
          ].map(([k, title]) => (
            <button
              key={k}
              className={view === k ? "" : "ghost"}
              aria-pressed={view === k}
              onClick={() => go(k)}
            >
              {title}
            </button>
          ))}
        </div>
      </article>
      {view === "history" && (
        <History
          resume={(r) => {
            switchReport(r.report, r.period);
            go("chat");
          }}
        />
      )}
      {view === "upload" && (
        <>
          <article>
            <h3>
              <Files /> {t("Document analyser", "दस्तावेज़ विश्लेषक")}
            </h3>
            <p>
              {t(
                "Use CSV or Excel below, or extract a table from a PDF first. Check its headings and amounts before saving. Saving a new report uses one report credit and opens analysis.",
                "CSV या Excel चुनें या PDF से तालिका लें। कॉलम और राशि जाँचें। नई रिपोर्ट सहेजने पर एक क्रेडिट लगेगा और विश्लेषण खुलेगा।",
              )}
            </p>
            <details>
              <summary>{t("Import a PDF table", "PDF तालिका लें")}</summary>
              <PdfTools
                onTable={(f) => {
                  load(f);
                  document.getElementById("centreUpload")?.scrollIntoView();
                }}
              />
            </details>
          </article>
          <div id="centreUpload">
            <NewReport
              sourceFile={file}
              me={me}
              initial="ledger"
              manual={defaults(me.id).mapping === "manual"}
              onSave={async (key) => {
                await refresh();
                switchReport(key);
                load(null);
                go("basic");
              }}
            />
          </div>
        </>
      )}
      {analysis && (
        <>
          {!reports.length ? (
            <article>
              <button onClick={() => go("upload")}>
                {t("Import your first report", "पहली रिपोर्ट लें")}
              </button>
            </article>
          ) : (
            <article className="fields">
              <label>
                {t("Analysis report", "विश्लेषण रिपोर्ट")}
                <select
                  value={id}
                  onChange={(e) => switchReport(e.target.value)}
                >
                  {reports.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.title} ·{" "}
                      {new Date(r.created).toLocaleDateString("en-IN")}
                    </option>
                  ))}
                </select>
              </label>
              {report?.id === id && (
                <label>
                  {t("Analysis month", "विश्लेषण माह")}
                  <select
                    value={chosen}
                    onChange={(e) => month(e.target.value)}
                  >
                    {months.map((m) => (
                      <option key={m}>{m}</option>
                    ))}
                  </select>
                </label>
              )}
            </article>
          )}
          {error && <p role="alert">{error}</p>}
          {report?.id === id && (
            <Analysis
              key={id + chosen + t("en", "hi")}
              report={report}
              reports={reports}
              month={chosen}
              chat={view === "chat"}
              go={go}
            />
          )}
        </>
      )}
    </section>
  );
}
function Analysis({ report, reports, month, chat, go }) {
  const t = useLanguage(),
    language = t("en", "hi"),
    [data, set] = useState(null),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [answers, log] = useState([]),
    [question, write] = useState(""),
    [remember, keep] = useState(false),
    [external, consent] = useState(false),
    [other, compare] = useState(null),
    [pick, choose] = useState(""),
    [baseMonth, baseline] = useState("");
  const path = "reports/" + report.id + "/";
  useEffect(() => {
    api(path + "centre", { month, language })
      .then(set)
      .catch((e) => fail(e.message));
  }, [path, month, language]);
  useEffect(() => {
    let active = true;
    compare(null);
    if (pick)
      api("reports/" + pick)
        .then((r) => {
          if (active) {
            compare(r);
            baseline(
              r.data.months[month]
                ? month
                : Object.keys(r.data.months).sort().pop(),
            );
          }
        })
        .catch((e) => {
          if (active) fail(e.message);
        });
    return () => {
      active = false;
    };
  }, [pick, month]);
  const summary = t("Executive summary", "कार्यकारी सारांश");
  async function ask(q) {
    if (busy) return;
    wait(true);
    fail("");
    consent(false);
    keep(false);
    try {
      const r = await api(path + "advisor", {
        month,
        question: q,
        language,
        centre: true,
        remember,
        external,
      });
      set((old) => ({ ...old, usage: r.usage }));
      write("");
      log((old) => [{ q: q || summary, ...r, remember }, ...old]);
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  if (!data) return <p role="status">{error || "…"}</p>;
  const usage = data.usage,
    disabled = busy || usage.used >= usage.limit;
  const peers = reports.filter(
    (r) => r.kind === report.kind && r.id !== report.id,
  );
  const prior = other?.id === pick && other.data.months[baseMonth];
  const comparison = prior
    ? [
        other.title + " · " + baseMonth,
        ...data.series.map(
          (s, i) =>
            s.label + " " + inr(prior[i]) + " · Δ " + inr(s.amount - prior[i]),
        ),
      ]
    : [];
  const review = [
    report.title,
    month,
    data.summary,
    data.forecast,
    data.action,
    data.alert,
    t("Full report", "पूरी रिपोर्ट"),
    ...data.ranks.flatMap((r) => [
      r.label,
      ...r.items.map(([k, v]) => k + " · " + inr(v)),
    ]),
    ...comparison,
    ...answers.flatMap((r) => [r.q, r.status, r.text]),
  ].join("\n\n");
  return (
    <>
      <article>
        <div className="split">
          <h3>{summary}</h3>
          <button className="ghost" onClick={() => save(review)}>
            <Download />
            {t("Download analysis", "विश्लेषण डाउनलोड")}
          </button>
        </div>
        <p>{data.summary}</p>
        <div className="aiFigures">
          {data.series.map((s) => (
            <div key={s.label}>
              <small>{s.label}</small>
              <strong>{inr(s.amount)}</strong>
              <small>
                {s.delta === null
                  ? t("No prior month", "पिछला माह नहीं")
                  : t("Monthly change ", "मासिक बदलाव ") + inr(s.delta)}
              </small>
            </div>
          ))}
        </div>
      </article>
      {!chat && (
        <>
          <article>
            <h3>{t("Forecast and opportunities", "अनुमान और अवसर")}</h3>
            <p>{data.forecast}</p>
            <p>{data.action}</p>
            <h3>{t("Unusual movements", "असामान्य बदलाव")}</h3>
            <p>{data.alert}</p>
            {data.ranks.map((r) => (
              <div key={r.label}>
                <h3>
                  {r.label} ·{" "}
                  {t("Full report leaders", "पूरी रिपोर्ट के प्रमुख समूह")}
                </h3>
                {r.items.map(([k, v]) => (
                  <div className="split" key={k}>
                    <span>{k}</span>
                    <strong>{inr(v)}</strong>
                  </div>
                ))}
              </div>
            ))}
          </article>
          <article>
            <h3>{t("Compare reports", "रिपोर्ट तुलना")}</h3>
            {!peers.length ? (
              <p>
                {t(
                  "Save another report of the same type to compare months.",
                  "माह की तुलना के लिए इसी प्रकार की दूसरी रिपोर्ट सहेजें।",
                )}
              </p>
            ) : (
              <>
                <div className="fields">
                  <label>
                    {t("Baseline report", "आधार रिपोर्ट")}
                    <select
                      value={pick}
                      onChange={(e) => choose(e.target.value)}
                    >
                      <option value="">
                        {t("Select a report", "रिपोर्ट चुनें")}
                      </option>
                      {peers.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.title} ·{" "}
                          {new Date(r.created).toLocaleDateString("en-IN")}
                        </option>
                      ))}
                    </select>
                  </label>
                  {prior && (
                    <label>
                      {t("Baseline month", "आधार माह")}
                      <select
                        value={baseMonth}
                        onChange={(e) => baseline(e.target.value)}
                      >
                        {Object.keys(other.data.months)
                          .sort()
                          .map((m) => (
                            <option key={m}>{m}</option>
                          ))}
                      </select>
                    </label>
                  )}
                </div>
                {prior && (
                  <>
                    <small>
                      {t(
                        "Δ shows the selected month minus the baseline.",
                        "Δ चयनित माह और आधार माह का अंतर है।",
                      )}
                    </small>
                    {comparison.slice(1).map((l) => (
                      <p key={l}>{l}</p>
                    ))}
                  </>
                )}
              </>
            )}
          </article>
          <button onClick={() => go("chat")}>
            <MessageCircle />
            {t("Ask about this report", "इस रिपोर्ट के बारे में पूछें")}
          </button>
        </>
      )}
      {chat && (
        <article>
          <h3>{t("AI conversation", "एआई संवाद")}</h3>
          <p>
            {report.title} · {month} · {usage.used}/{usage.limit}{" "}
            {t("monthly requests used", "मासिक अनुरोध उपयोग हुए")}
          </p>
          <div className="actions">
            {[
              t("Forecast", "अनुमान"),
              t("Top groups", "प्रमुख समूह"),
              report.kind === "sales"
                ? t("Increase sales", "बिक्री सुधार")
                : t("Savings", "बचत"),
              t("Unusual changes", "असामान्य बदलाव"),
            ].map((x) => (
              <button
                className="ghost"
                key={x}
                disabled={busy}
                onClick={() => {
                  write(x);
                  consent(false);
                }}
              >
                {x}
              </button>
            ))}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (question.trim()) ask(question.trim());
            }}
          >
            <label>
              {t("Question for this month", "इस माह का प्रश्न")}
              <textarea
                required
                maxLength={500}
                value={question}
                disabled={busy}
                onChange={(e) => {
                  write(e.target.value);
                  consent(false);
                }}
              />
            </label>
            <small>
              {t(
                "Each answer uses this report and month independently. Local answers use calculation rules. Avoid personal information.",
                "हर उत्तर इसी रिपोर्ट और माह पर आधारित है। स्थानीय उत्तर गणना नियमों से मिलते हैं। निजी जानकारी न दें।",
              )}
            </small>
            {usage.external ? (
              <label className="inline">
                <input
                  type="checkbox"
                  checked={external}
                  onChange={(e) => consent(e.target.checked)}
                  disabled={busy}
                />
                {t(
                  "Advanced AI · Send this question and monthly aggregate metrics to OpenAI once.",
                  "उन्नत एआई · प्रश्न और मासिक आँकड़े एक बार OpenAI को भेजें।",
                )}
              </label>
            ) : (
              <p>
                {t(
                  "Basic mode · Advanced AI requires server configuration and a verified email.",
                  "मूल मोड · उन्नत एआई के लिए सर्वर सेटिंग और सत्यापित ईमेल चाहिए।",
                )}
              </p>
            )}
            <label className="inline">
              <input
                type="checkbox"
                checked={remember}
                onChange={(e) => keep(e.target.checked)}
                disabled={busy}
              />
              {t(
                "Save this exchange in my AI history",
                "यह संवाद एआई इतिहास में सहेजें",
              )}
            </label>
            <div className="actions">
              <button disabled={disabled || !question.trim()}>
                {t("Send question", "प्रश्न भेजें")}
              </button>
              <button
                type="button"
                className="ghost"
                onClick={() => ask("")}
                disabled={disabled}
              >
                {t("Generate executive review", "कार्यकारी समीक्षा बनाएँ")}
              </button>
            </div>
          </form>
          {busy && <p role="status">{t("Analysing…", "विश्लेषण जारी…")}</p>}
          {answers.map((r, i) => (
            <div className="guideBox" key={i}>
              <strong>{r.q}</strong>
              <p className="aiAnswer">{r.text}</p>
              <small>
                {r.status === "complete"
                  ? "OpenAI"
                  : r.status === "fallback"
                    ? t(
                        "OpenAI unavailable · local answer",
                        "OpenAI अनुपलब्ध · स्थानीय उत्तर",
                      )
                    : t("Local", "स्थानीय")}{" "}
                · {r.remember ? t("Saved", "सहेजा गया") : t("Unsaved", "असहेजा")}
              </small>
            </div>
          ))}
        </article>
      )}
      {error && <p role="alert">{error}</p>}
    </>
  );
}
