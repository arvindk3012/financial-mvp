"use client";
import { useState } from "react";
import { api } from "../common";
import { useLanguage } from "../language";
import { Download, Mail, FileSearch } from "lucide-react";

export function ExtraFields({ meta }) {
  const t = useLanguage();
  const [chosen, choose] = useState({});
  return (
    <details className="extra">
      <summary>
        {t("Multi-factor analysis · optional", "अतिरिक्त विश्लेषण")}
      </summary>
      <p>
        {t(
          "Choose unused columns only. Amounts are added to the primary columns. Factor names and aggregate results are saved. Avoid personal identifiers.",
          "केवल अलग कॉलम चुनें। रकम मुख्य कॉलम में जोड़ी जाएगी। निजी जानकारी न चुनें।",
        )}
      </p>
      {[
        ["sales", t("Additional sales", "अतिरिक्त बिक्री")],
        ["cost", t("Additional costs", "अतिरिक्त लागत")],
        ["factors", t("Break down by", "समूह")],
      ].map(([key, title]) => (
        <fieldset key={key}>
          <legend>{title}</legend>
          {meta.columns.map((c) => (
            <label className="inline" key={c}>
              <input
                type="checkbox"
                name={key}
                value={c}
                disabled={
                  !!chosen["field:" + c] && chosen["field:" + c] !== key
                }
                onChange={(e) =>
                  choose({
                    ...chosen,
                    ["field:" + c]: e.target.checked ? key : "",
                  })
                }
              />
              {c}
            </label>
          ))}
        </fieldset>
      ))}
    </details>
  );
}

function download(text, name) {
  const url = URL.createObjectURL(
    text instanceof Blob
      ? text
      : new Blob([text], { type: "text/plain;charset=utf-8" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function csv(table) {
  return table
    .map((row) =>
      row
        .map((v) => {
          let s = String(v ?? "");
          if (/^\s*[=+@-]/.test(s)) s = "'" + s;
          return '"' + s.replaceAll('"', '""') + '"';
        })
        .join(","),
    )
    .join("\r\n");
}
export function PdfTools({ onTable }) {
  const t = useLanguage(),
    [pages, set] = useState([]),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  async function submit(e) {
    e.preventDefault();
    set([]);
    wait(true);
    fail("");
    try {
      set((await api("pdf/extract", new FormData(e.currentTarget))).pages);
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <article>
      <h2>{t("PDF extraction", "पीडीएफ निष्कर्षण")}</h2>
      <p>
        {t(
          "Extract text and ruled tables. Up to 20 pages and 5 MB. Image scans need OCR first. No PDF is stored.",
          "टेक्स्ट और तालिकाएँ निकालें। 20 पृष्ठ, 5 MB तक। स्कैन को पहले OCR चाहिए। फ़ाइल सहेजी नहीं जाती।",
        )}
      </p>
      <form onSubmit={submit}>
        <label>
          {t("Source PDF", "पीडीएफ चुनें")}
          <input
            type="file"
            name="file"
            accept=".pdf"
            required
            onChange={() => set([])}
          />
        </label>
        <button disabled={busy}>
          <FileSearch />
          {busy ? t("Reading…", "पढ़ रहे हैं…") : t("Extract PDF", "पीडीएफ पढ़ें")}
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
      {pages.length > 0 && (
        <button
          className="ghost"
          onClick={() =>
            download(pages.map((p) => p.text).join("\n\n"), "extracted.txt")
          }
        >
          {t("Download text", "टेक्स्ट डाउनलोड")}
        </button>
      )}
      {pages.map((p) => (
        <details key={p.page} open={p.page === 1}>
          <summary>
            {t("Page", "पृष्ठ")} {p.page} · {p.tables.length}{" "}
            {t("tables", "तालिकाएँ")}
          </summary>
          <pre>{p.text}</pre>
          {onTable &&
            p.tables.map((table, i) => (
              <button
                type="button"
                key={"analyse" + i}
                onClick={() =>
                  onTable(
                    new File(
                      [csv(table)],
                      "pdf-table-" + p.page + "-" + (i + 1) + ".csv",
                      { type: "text/csv" },
                    ),
                  )
                }
              >
                {t("Analyse table", "तालिका विश्लेषण")} {i + 1}
              </button>
            ))}
          {p.tables.map((table, i) => (
            <button
              key={i}
              className="ghost"
              onClick={() =>
                download(csv(table), "table-" + p.page + "-" + (i + 1) + ".csv")
              }
            >
              {t("Download table", "तालिका डाउनलोड")} {i + 1} · CSV
            </button>
          ))}
        </details>
      ))}
    </article>
  );
}
const formats = ["pdf", "xlsx", "csv", "json", "html"];
export function Exports({ me, reports, initial, open }) {
  const t = useLanguage(),
    [choice, set] = useState(initial || ""),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [done, sent] = useState(false);
  const report = reports.find((r) => r.id === choice) || reports[0];
  const preferred = defaults(me.id).format || "pdf";
  if (!report)
    return (
      <>
        {" "}
        <Convert preferred={preferred} />
        <article>
          <h3>
            {t(
              "Create a report to export or email it.",
              "निर्यात के लिए पहले रिपोर्ट बनाएँ।",
            )}
          </h3>
        </article>
      </>
    );
  async function submit(e) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const selected = f.getAll("format");
    fail("");
    sent(false);
    if (!selected.length) return fail(t("Select an attachment.", "अटैचमेंट चुनें।"));
    wait(true);
    try {
      await api("reports/" + report.id + "/email", {
        recipient: f.get("recipient"),
        subject: f.get("subject"),
        formats: selected,
        chart: f.has("chart"),
      });
      sent(true);
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <article>
        <h2>{t("Export centre", "निर्यात केंद्र")}</h2>
        <label>
          {t("Saved report", "सहेजी गई रिपोर्ट")}
          <select
            value={report.id}
            disabled={busy}
            onChange={(e) => {
              set(e.target.value);
              sent(false);
              fail("");
            }}
          >
            {reports.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title} · {new Date(r.created).toLocaleDateString("en-IN")}
              </option>
            ))}
          </select>
        </label>
        <p>
          {t(
            "CSV, JSON and HTML include extra factors. JSON uses paise. PDF and Excel use the standard report layout.",
            "अतिरिक्त समूह CSV, JSON और HTML में हैं। JSON में रकम पैसों में है।",
          )}
        </p>
        <div className="actions">
          {[preferred, ...formats.filter((f) => f !== preferred), "pptx"].map(
            (f) => (
              <a
                className="btn ghost"
                key={f}
                href={"/api/reports/" + report.id + "/download/" + f}
              >
                <Download />
                {f.toUpperCase()}
              </a>
            ),
          )}
          <button onClick={() => open(report.id)}>
            {t("View report", "रिपोर्ट देखें")}
          </button>
        </div>
      </article>
      <Convert preferred={preferred} report={report} />
      <article>
        <h3>{t("Email report", "रिपोर्ट ईमेल करें")}</h3>
        {!me.mail || !me.verified ? (
          <p>
            {!me.mail
              ? t("Email is disabled on this server.", "ईमेल सेवा बंद है।")
              : t("Verify your email to send reports.", "पहले ईमेल सत्यापित करें।")}
          </p>
        ) : (
          <form key={report.id} onSubmit={submit}>
            <p>
              {t(
                "Send to your verified address or an approved recipient. Local messages go to Mailpit.",
                "सत्यापित या स्वीकृत ईमेल चुनें। स्थानीय संदेश Mailpit में जाते हैं।",
              )}
            </p>
            <label>
              {t("Recipient", "प्राप्तकर्ता")}
              <input
                type="email"
                name="recipient"
                defaultValue={me.email}
                required
              />
            </label>
            <label>
              {t("Subject", "विषय")}
              <input
                name="subject"
                defaultValue={report.title}
                maxLength={120}
                required
              />
            </label>
            <fieldset>
              <legend>{t("Attachments", "अटैचमेंट")}</legend>
              {formats.map((f) => (
                <label key={f} className="inline">
                  <input
                    type="checkbox"
                    name="format"
                    value={f}
                    defaultChecked={f === preferred}
                  />
                  {f.toUpperCase()}
                </label>
              ))}
            </fieldset>
            <label className="inline">
              <input type="checkbox" name="chart" />
              {["sales", "expense"].includes(report.kind)
                ? t("Include monthly amounts", "मासिक राशि जोड़ें")
                : t("Include monthly net chart", "मासिक चार्ट जोड़ें")}
            </label>
            <button disabled={busy}>
              <Mail />
              {t("Send report", "भेजें")}
            </button>
            {error && <p role="alert">{error}</p>}
            {done && (
              <p role="status">
                {t(
                  "Report submitted to the mail server.",
                  "रिपोर्ट मेल सर्वर को भेजी गई।",
                )}
              </p>
            )}
          </form>
        )}
      </article>
    </>
  );
}

export function defaults(id) {
  try {
    return JSON.parse(localStorage.getItem("reports-" + id)) || {};
  } catch {
    return {};
  }
}

export function Preferences({ me }) {
  const t = useLanguage(),
    pref = defaults(me.id),
    [status, set] = useState("");
  return (
    <article>
      <h3>{t("Report preferences", "रिपोर्ट प्राथमिकताएँ")}</h3>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          try {
            localStorage.setItem(
              "reports-" + me.id,
              JSON.stringify(Object.fromEntries(new FormData(e.currentTarget))),
            );
            set(t("Saved in this browser.", "इस ब्राउज़र में सहेजा गया।"));
          } catch {
            set(t("Browser storage is unavailable.", "संग्रहण उपलब्ध नहीं है।"));
          }
        }}
      >
        <label>
          {t("Default analysis", "डिफ़ॉल्ट विश्लेषण")}
          <select name="kind" defaultValue={pref.kind || "ledger"}>
            <option value="ledger">{t("Profit & loss", "लाभ और हानि")}</option>
            <option value="bank">{t("Bank cash flow", "बैंक नकदी प्रवाह")}</option>
          </select>
        </label>
        <label>
          {t("Column mapping", "कॉलम चयन")}
          <select name="mapping" defaultValue={pref.mapping || "auto"}>
            <option value="auto">{t("Match column names", "नाम से चुनें")}</option>
            <option value="manual">{t("Select manually", "स्वयं चुनें")}</option>
          </select>
        </label>
        <label>
          {t("Preferred export & attachment", "निर्यात और अटैचमेंट")}
          <select name="format" defaultValue={pref.format || "pdf"}>
            {formats.map((f) => (
              <option key={f} value={f}>
                {f.toUpperCase()}
              </option>
            ))}
          </select>
        </label>
        <button>{t("Save preferences", "प्राथमिकताएँ सहेजें")}</button>
        {status && <small role="status">{status}</small>}
      </form>
    </article>
  );
}

function Convert({ report, preferred }) {
  const t = useLanguage(),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  async function submit(e) {
    e.preventDefault();
    fail("");
    wait(true);
    const data = new FormData(e.currentTarget),
      format = data.get("format"),
      both = data.has("both");
    try {
      const result = await fetch(
        "/api/convert?fmt=" +
          format +
          (both ? "&report_id=" + encodeURIComponent(report.id) : ""),
        { method: "POST", headers: { "X-Portal": "1" }, body: data },
      );
      if (!result.ok) throw new Error((await result.json()).detail);
      download(await result.blob(), both ? "export.zip" : "source." + format);
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <article>
      <details open={!report}>
        <summary>{t("Convert a source file", "मूल फ़ाइल बदलें")}</summary>
        <p>
          {t(
            "Reattach a CSV or XLSX file. Original rows are never stored. For PDF, limit the source to 50 rows and 6 columns.",
            "CSV या XLSX दोबारा चुनें। मूल डेटा सहेजा नहीं जाता। PDF के लिए 50 पंक्तियाँ और 6 कॉलम तक।",
          )}
        </p>
        <form onSubmit={submit}>
          <label>
            {t("Source file", "मूल फ़ाइल")}
            <input name="file" type="file" accept=".csv,.xlsx" required />
          </label>
          <label>
            {t("Output format", "निर्यात प्रारूप")}
            <select name="format" defaultValue={preferred}>
              {formats.map((f) => (
                <option key={f} value={f}>
                  {f.toUpperCase()}
                </option>
              ))}
            </select>
          </label>
          {report && (
            <label className="inline">
              <input type="checkbox" name="both" />
              {t(
                "Bundle with selected report in a ZIP",
                "चुनी रिपोर्ट के साथ ZIP बनाएँ",
              )}
            </label>
          )}
          <button disabled={busy}>
            {t("Convert & download", "बदलें और डाउनलोड करें")}
          </button>
          {error && <p role="alert">{error}</p>}
        </form>
      </details>
    </article>
  );
}
