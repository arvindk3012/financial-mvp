"use client";
import { useState, useEffect, useRef } from "react";
import { api, inr, labels } from "../common";
import { useLanguage, localize } from "../language";
import { ExtraFields } from "./tools";
import "./guide.css";
import { Single, single } from "./single";
const patterns = {
  ISO: "YYYY-MM-DD",
  DMY: "DD/MM/YYYY",
  DASH: "DD-MM-YYYY",
  MDY: "MM/DD/YYYY",
};
const standaloneFields = {
  sales: ["Date", "Sales", "Product"],
  expense: ["Date", "Expense", "Category"],
};
const aliases = {
  Expense: [
    "expenses",
    "cost",
    "costs",
    "amount",
    "expense amount",
    "expenditure",
    "खर्च",
    "राशि",
  ],
  Category: ["group", "type", "expense category", "श्रेणी"],
  Date: [
    "transaction date",
    "invoice date",
    "txn date",
    "posting date",
    "तारीख",
  ],
  Sales: ["revenue", "income", "turnover", "sales amount", "बिक्री"],
  Cost: ["expense", "expenses", "expenditure", "purchase", "costs", "लागत"],
  Product: ["item", "service", "category", "product name", "उत्पाद"],
  Description: ["narration", "particulars", "details", "remarks", "विवरण"],
  Debit: ["withdrawal", "debit amount", "dr", "निकासी"],
  Credit: ["deposit", "credit amount", "cr", "जमा"],
};
const norm = (x) =>
  x
    .toLowerCase()
    .replace(/[_\s.-]+/g, " ")
    .trim();
function guess(meta, names, guide) {
  const cols = meta.columns;
  if (
    guide &&
    cols.length === names.length &&
    cols.every((c, i) => c === guide.headers[i])
  )
    return [...cols];
  const choices = names.map((n, i) => {
    const exact = cols.filter((c) => norm(c) === norm(n));
    const possible = cols.filter((c) =>
      [
        ...aliases[n],
        ...(names.length === 3 && n === "Sales" ? ["amount", "राशि"] : []),
        guide?.headers[i] || "",
      ].some((a) => norm(a) === norm(c)),
    );
    return exact.length === 1
      ? exact[0]
      : possible.length === 1
        ? possible[0]
        : "";
  });
  return choices.map((v) =>
    choices.filter((x) => x === v).length === 1 ? v : "",
  );
}
function detect(rows, index) {
  const dates = rows.map((r) => r[index] || "");
  if (dates.every((d) => /^\d{4}-\d\d?-\d\d?/.test(d))) return "ISO";
  if (dates.every((d) => /^\d\d?-\d\d?-\d{4}$/.test(d))) return "DASH";
  if (dates.every((d) => /^\d\d?\/\d\d?\/\d{4}$/.test(d))) {
    const d = dates.some((x) => Number(x.split("/")[0]) > 12),
      m = dates.some((x) => Number(x.split("/")[1]) > 12);
    if (d !== m) return d ? "DMY" : "MDY";
  }
  return "";
}
export function Focus({ data }) {
  const t = useLanguage(),
    f = data.focus;
  if (!f) return null;
  const cash = f === "cash",
    i = cash ? 2 : f === "sales" ? 0 : 1;
  let rows = Object.entries(cash ? data.months : data.groups);
  rows = cash
    ? rows.sort(([a], [b]) => a.localeCompare(b))
    : rows.sort((a, b) => b[1][i] - a[1][i]).slice(0, 5);
  let sum = 0;
  return (
    <section className="guideBox">
      <h3>
        {cash
          ? t("Cumulative net movement", "संचयी शुद्ध प्रवाह")
          : i
            ? t("Top expenses by product", "उत्पाद अनुसार प्रमुख खर्च")
            : t("Top sales by product", "उत्पाद अनुसार प्रमुख बिक्री")}
      </h3>
      {rows.map(([k, v]) => {
        sum += v[i];
        return (
          <div className="split" key={k}>
            <span>{k}</span>
            <strong>{inr(cash ? sum : v[i])}</strong>
          </div>
        );
      })}
    </section>
  );
}
export default function NewReport({ onSave, initial, manual, me, sourceFile }) {
  const t = useLanguage(),
    input = useRef(),
    formRef = useRef();
  const [mode, choose] = useState(initial === "bank" ? "bank" : "ledger"),
    [meta, set] = useState(null),
    [guides, config] = useState({}),
    [busy, wait] = useState(false),
    [error, fail] = useState(null),
    [mapped, map] = useState([]),
    [fmt, format] = useState(""),
    [preview, show] = useState(null),
    [remembered, recall] = useState(false),
    [ambiguous, warn] = useState(false);
  const bank = ["bank", "cash"].includes(mode),
    solo = single(mode),
    kind = solo ? mode : bank ? "bank" : "ledger",
    focus = solo || ["ledger", "bank"].includes(mode) ? "standard" : mode;
  const names = solo
    ? standaloneFields[kind]
    : bank
      ? ["Date", "Description", "Debit", "Credit"]
      : ["Date", "Sales", "Cost", "Product"];
  const descriptions = [
    [
      "sales",
      t("Sales only", "केवल बिक्री"),
      t(
        "Date and sales amount. Product is optional.",
        "तारीख और बिक्री राशि। उत्पाद वैकल्पिक है।",
      ),
    ],
    [
      "expense",
      t("Expenses only", "केवल खर्च"),
      t(
        "Date and expense amount. Category is optional.",
        "तारीख और खर्च राशि। श्रेणी वैकल्पिक है।",
      ),
    ],
    [
      "ledger",
      t("Profit & loss", "लाभ और हानि"),
      t("Compare revenue and costs.", "बिक्री और लागत की तुलना करें।"),
    ],
    [
      "bank",
      t("Bank cash flow", "बैंक नकदी प्रवाह"),
      t("Categorise bank transactions.", "बैंक लेनदेन वर्गीकृत करें।"),
    ],
    [
      "expense",
      t("Expense analysis", "खर्च विश्लेषण"),
      t("Rank products by ledger cost.", "लागत के आधार पर उत्पाद देखें।"),
    ],
    [
      "sales",
      t("Sales analysis", "बिक्री विश्लेषण"),
      t("Find top earners in a ledger.", "सबसे अधिक बिक्री वाले उत्पाद देखें।"),
    ],
    [
      "cash",
      t("Cash flow", "नकदी प्रवाह"),
      t("Track cumulative bank movement.", "संचयी बैंक प्रवाह देखें।"),
    ],
  ];
  const label = descriptions.find((d) => d[0] === mode)[1];
  const guide = guides[kind];
  const notice = useRef();
  useEffect(() => {
    if (error) notice.current?.focus();
  }, [error]);
  useEffect(() => {
    api("guides").then(config).catch(fail);
  }, []);
  const tips = {
    Expense: t("Expense in ₹, e.g. 450", "खर्च ₹ में, जैसे 450"),
    Category: t("Optional group, e.g. Travel", "वैकल्पिक श्रेणी, जैसे यात्रा"),
    Date: t("Transaction day, e.g. 2027-01-25", "लेनदेन की तारीख, जैसे 2027-01-25"),
    Product: t("Item or service, e.g. Consulting", "उत्पाद या सेवा, जैसे परामर्श"),
    Sales: t("Revenue in ₹, e.g. 10000", "आय ₹ में, जैसे 10000"),
    Cost: t("Expense in ₹, e.g. 6000", "खर्च ₹ में, जैसे 6000"),
    Description: t("Bank narration, e.g. Rent", "बैंक विवरण, जैसे किराया"),
    Debit: t("Money out, e.g. 500", "खाते से निकले, जैसे 500"),
    Credit: t("Money in, e.g. 1500", "खाते में आए, जैसे 1500"),
  };
  const why = {
    amount: t(
      "Enter a non-negative INR amount with up to two decimals. Use 0 only for a genuine zero.",
      "शून्य या धनात्मक राशि, अधिकतम दो दशमलव।",
    ),
    date: t("Check the date and selected format.", "तारीख और प्रारूप जाँचें।"),
    pair: t(
      "Only one of debit or credit may be positive. Leave the other blank or zero.",
      "डेबिट या क्रेडिट में एक धनात्मक रखें, दूसरा खाली या शून्य।",
    ),
  };
  const key = (m) =>
    "report-map:" + me.id + ":" + kind + ":" + JSON.stringify(m.columns);
  function reset() {
    show(null);
    fail(null);
  }
  function invalidate() {
    reset();
    if (formRef.current?.elements.review)
      formRef.current.elements.review.checked = false;
  }
  function useSingle(next) {
    reset();
    const cols = manual
      ? ["", "", ""]
      : guess(meta, standaloneFields[next], guides[next]);
    const pattern = detect(meta.preview, meta.columns.indexOf(cols[0]));
    map(cols);
    recall(false);
    warn(!pattern);
    format(pattern || "ISO");
    choose(next);
  }
  async function inspect(file) {
    set(null);
    reset();
    if (!file) return;
    wait(true);
    try {
      const body = new FormData();
      body.set("file", file);
      const m = await api("inspect", body);
      let saved;
      try {
        if (!manual) saved = JSON.parse(localStorage.getItem(key(m)));
      } catch {}
      const match =
        saved?.cols?.length === names.length &&
        saved.cols.every(
          (c, i) => (solo && i === 2 && c === "") || m.columns.includes(c),
        );
      const cols = manual
        ? names.map(() => "")
        : match
          ? saved.cols
          : guess(m, names, guide);
      const detected = detect(m.preview, m.columns.indexOf(cols[0]));
      map(cols);
      recall(!!match);
      warn(!detected);
      format(detected || saved?.fmt || (bank ? "DMY" : "ISO"));
      set(m);
    } catch (e) {
      fail(e);
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    if (!sourceFile) return;
    const transfer = new DataTransfer();
    transfer.items.add(sourceFile);
    input.current.files = transfer.files;
    inspect(sourceFile);
  }, [sourceFile]);
  async function demo() {
    wait(true);
    try {
      const r = await fetch("/api/templates/" + kind + "/csv");
      if (!r.ok) throw Error(t("Template unavailable", "नमूना उपलब्ध नहीं"));
      const dt = new DataTransfer();
      dt.items.add(
        new File([await r.blob()], kind + ".csv", { type: "text/csv" }),
      );
      input.current.files = dt.files;
      await inspect(dt.files[0]);
    } catch (e) {
      fail(e);
      wait(false);
    }
  }
  async function submit(e) {
    e.preventDefault();
    reset();
    const test = e.nativeEvent.submitter?.value === "preview",
      body = new FormData(e.currentTarget);
    if (!body.get("title")?.trim())
      return fail(Error(t("Enter a report title.", "शीर्षक भरें।")));
    const fields = solo && !mapped[2] ? mapped.slice(0, 2) : mapped;
    if (fields.some((x) => !x) || new Set(fields).size !== fields.length)
      return fail(
        Error(
          solo
            ? t(
                "Choose separate date and amount columns.",
                "तारीख और राशि के लिए अलग कॉलम चुनें।",
              )
            : t("Choose four different columns.", "चार अलग कॉलम चुनें।"),
        ),
      );
    if (meta.duplicates && !body.has("accept_repeats"))
      return fail(
        Error(
          t("Review repeated rows before continuing.", "दोहराई पंक्तियाँ जाँचें।"),
        ),
      );
    if (!test && !body.has("review"))
      return fail(
        Error(
          t(
            "Confirm the column mapping before saving.",
            "सहेजने से पहले कॉलम की पुष्टि करें।",
          ),
        ),
      );
    body.set("kind", kind);
    body.set("focus", focus);
    body.set("preview", String(test));
    body.set("source", meta.digest);
    body.set("fields", JSON.stringify(fields));
    body.set("pattern", fmt);
    const opts = {};
    for (const k of ["sales", "cost", "factors"]) {
      if (body.has(k)) opts[k] = body.getAll(k);
      body.delete(k);
    }
    const all = [...fields, ...Object.values(opts).flat()];
    if (
      new Set(all).size !== all.length ||
      Object.values(opts).some((v) => v.length > 8)
    )
      return fail(
        Error(
          t(
            "Use each column once, up to eight per section.",
            "हर कॉलम एक बार, प्रति भाग अधिकतम आठ।",
          ),
        ),
      );
    body.set("options", JSON.stringify(opts));
    wait(true);
    try {
      const r = await api("reports", body);
      if (test) {
        show({ ...r, focus: focus === "standard" ? null : focus });
        return;
      }
      try {
        if (!manual)
          localStorage.setItem(
            key(meta),
            JSON.stringify({ cols: mapped, fmt }),
          );
      } catch {}
      await onSave(r.id);
    } catch (e) {
      if (e.status === 401) location.replace("/login");
      else fail(e);
    } finally {
      wait(false);
    }
  }
  return (
    <article className="guided">
      <h2>{t("New report", "नई रिपोर्ट")}</h2>
      <h3>1 · {t("Choose a report", "रिपोर्ट चुनें")}</h3>
      <div className="guideCards">
        {descriptions.map(([k, name, desc]) => (
          <button
            type="button"
            key={k}
            aria-label={name}
            aria-pressed={mode === k}
            disabled={busy}
            className={mode === k ? "" : "ghost"}
            onClick={() => {
              if (meta && single(k) && k !== mode) return useSingle(k);
              if (k !== mode) {
                choose(k);
                set(null);
                input.current.value = "";
                reset();
              }
            }}
          >
            {name}
            <span>{desc}</span>
          </button>
        ))}
      </div>
      <form
        ref={formRef}
        onSubmit={submit}
        noValidate
        onChange={(e) => {
          if (!["review", "file"].includes(e.target.name)) invalidate();
        }}
      >
        <fieldset disabled={busy}>
          <h3>2 · {t("Upload or try a sample", "फ़ाइल या नमूना चुनें")}</h3>
          <p>
            {solo
              ? t(
                  "Select a date and one non-negative INR amount per row, with up to two decimals. Omit subtotals. Profit requires the full ledger.",
                  "तारीख और शून्य या धनात्मक राशि चुनें। अधिकतम दो दशमलव रखें और उप-योग हटाएँ। लाभ के लिए पूरा बहीखाता चाहिए।",
                )
              : bank
                ? t(
                    "Use a bank statement with separate debit and credit. Only one positive amount per row.",
                    "बैंक विवरण में अलग डेबिट और क्रेडिट रखें। प्रति पंक्ति एक धनात्मक राशि।",
                  )
                : t(
                    "Use a sales ledger with both sales and costs. Exclude subtotals. Enter non-negative INR amounts with up to two decimals.",
                    "बिक्री और लागत दोनों वाली बही लें। उप-योग हटाएँ। शून्य या धनात्मक राशि, अधिकतम दो दशमलव।",
                  )}
          </p>
          {guide && <p>{t(guide.en, guide.hi || guide.en)}</p>}
          <div className="actions">
            <button type="button" className="ghost" onClick={demo}>
              {t("Try demo data", "नमूना आज़माएँ")}
            </button>
            {["csv", "xlsx"].map((f) => (
              <a key={f} download href={"/api/templates/" + kind + "/" + f}>
                {t("Sample", "नमूना")} {f.toUpperCase()}
              </a>
            ))}
          </div>
          <label>
            {t("Statement or ledger", "विवरण या बहीखाता")}
            <input
              ref={input}
              type="file"
              name="file"
              accept=".csv,.xlsx"
              onChange={(e) => inspect(e.target.files[0])}
            />
          </label>
          <small>
            {t(
              "CSV or XLSX · First sheet · 5 MB · 10,000 rows. Use synthetic data.",
              "CSV या XLSX · पहली शीट · 5 MB · 10,000 पंक्तियाँ। काल्पनिक डेटा लें।",
            )}
          </small>
          {meta && (
            <div key={mode + meta.digest}>
              <h3>
                3 · {t("Check all required fields", "सभी ज़रूरी फ़ील्ड जाँचें")} ·{" "}
                {meta.rows} {t("rows", "पंक्तियाँ")}
              </h3>
              {!solo && meta.columns.length < 4 && (
                <div className="guideBox" role="status">
                  <p>
                    {t(
                      "This report needs four columns. Keep this file and choose the amount it contains.",
                      "इस रिपोर्ट में चार कॉलम ज़रूरी हैं। इसी फ़ाइल के लिए राशि का प्रकार चुनें।",
                    )}
                  </p>
                  <div className="actions">
                    <button type="button" onClick={() => useSingle("sales")}>
                      {t("Use as sales", "बिक्री के रूप में लें")}
                    </button>
                    <button type="button" onClick={() => useSingle("expense")}>
                      {t("Use as expenses", "खर्च के रूप में लें")}
                    </button>
                  </div>
                </div>
              )}
              <details>
                <summary>
                  {t("Preview first three rows", "पहली तीन पंक्तियाँ")}
                </summary>
                <div className="guideScroll">
                  <table>
                    <thead>
                      <tr>
                        {meta.columns.map((c) => (
                          <th key={c}>{c}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {meta.preview.map((r, i) => (
                        <tr key={i}>
                          {r.map((v, j) => (
                            <td key={j}>{v}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
              <label>
                {t("Report title", "रिपोर्ट का शीर्षक")}
                <input
                  required
                  maxLength={100}
                  name="title"
                  defaultValue={
                    label + " · " + new Date().toLocaleDateString("en-IN")
                  }
                />
              </label>
              <small>
                {t(
                  "Name this report for your history, e.g. March review. Avoid personal details.",
                  "इतिहास के लिए नाम दें, जैसे मार्च समीक्षा। निजी जानकारी न डालें।",
                )}
              </small>
              <div className="fields">
                {names.map((n, i) => {
                  const optional = solo && i === 2,
                    c = mapped[i],
                    j = meta.columns.indexOf(c);
                  return (
                    <label key={n} title={tips[n]}>
                      {n === "Expense"
                        ? t("Expense", "खर्च")
                        : n === "Category"
                          ? t("Category", "श्रेणी")
                          : localize(t, n)}{" "}
                      {optional && t("(optional)", "(वैकल्पिक)")}
                      <select
                        aria-label={
                          n === "Expense"
                            ? t("Expense", "खर्च")
                            : n === "Category"
                              ? t("Category", "श्रेणी")
                              : localize(t, n)
                        }
                        required={!optional}
                        value={c}
                        onChange={(e) => {
                          const a = [...mapped];
                          a[i] = e.target.value;
                          map(a);
                          recall(false);
                          if (!i) {
                            const f = detect(
                              meta.preview,
                              meta.columns.indexOf(a[i]),
                            );
                            warn(!f);
                            if (f) format(f);
                          }
                        }}
                      >
                        <option value="">
                          {optional
                            ? t("No grouping", "समूह नहीं")
                            : t("Choose column", "कॉलम चुनें")}
                        </option>
                        {meta.columns.map((x) => (
                          <option
                            disabled={x !== c && mapped.includes(x)}
                            key={x}
                          >
                            {x}
                          </option>
                        ))}
                      </select>
                      <small>{tips[n]}</small>
                      <small>
                        {!c
                          ? optional
                            ? t("Optional", "वैकल्पिक")
                            : t("Needs selection", "चुनें")
                          : remembered
                            ? t("Remembered", "सहेजा गया")
                            : norm(c) === norm(n)
                              ? t("Exact match", "सटीक मिलान")
                              : t("Review match", "मिलान जाँचें")}{" "}
                        ·{" "}
                        {meta.preview
                          .map((r) => r[j])
                          .filter(Boolean)
                          .join(" · ")
                          .slice(0, 70)}
                      </small>
                    </label>
                  );
                })}
              </div>
              <label>
                {t("Date format", "तारीख का प्रारूप")}
                <select
                  aria-label={t("Date format", "तारीख का प्रारूप")}
                  value={fmt}
                  onChange={(e) => {
                    format(e.target.value);
                    warn(false);
                  }}
                >
                  {Object.entries(patterns).map(([k, v]) => (
                    <option value={k} key={k}>
                      {v} ·{" "}
                      {
                        {
                          ISO: "2027-01-25",
                          DMY: "25/01/2027",
                          DASH: "25-01-2027",
                          MDY: "01/25/2027",
                        }[k]
                      }
                    </option>
                  ))}
                </select>
              </label>
              <small>
                {ambiguous
                  ? t(
                      "Check day and month order against your source. The sample is ambiguous.",
                      "स्रोत से दिन और माह का क्रम जाँचें।",
                    )
                  : t(
                      "Check that all dates use the same format.",
                      "सभी तारीखों का प्रारूप एक रखें।",
                    )}
              </small>
              {!solo &&
                !bank &&
                meta.columns.some((c) => !mapped.includes(c)) && (
                  <ExtraFields
                    key={JSON.stringify(mapped)}
                    meta={{
                      columns: meta.columns.filter((c) => !mapped.includes(c)),
                    }}
                  />
                )}
              <h3>4 · {t("Preview and save", "जाँचें और सहेजें")}</h3>
              {!!meta.duplicates && (
                <label className="inline">
                  <input type="checkbox" name="accept_repeats" />
                  {meta.duplicates}{" "}
                  {t(
                    "repeated rows. Include these intentional repeats.",
                    "दोहराई पंक्तियाँ। इन्हें जानबूझकर शामिल करें।",
                  )}
                </label>
              )}
              <button className="ghost" value="preview">
                {t("Preview without using quota", "कोटा खर्च किए बिना देखें")}
              </button>
              {preview && (
                <div className="guideBox" role="status">
                  {solo ? (
                    <Single data={preview} kind={kind} compact />
                  ) : (
                    labels(bank).map((x, i) => (
                      <p key={x}>
                        {localize(t, x)} ·{" "}
                        <strong>{inr(preview.total[i])}</strong>
                      </p>
                    ))
                  )}
                  <Focus data={preview} />
                </div>
              )}
              <label className="inline">
                <input type="checkbox" name="review" />
                {t(
                  "I checked the source and column mapping.",
                  "मैंने स्रोत और कॉलम की जाँच कर ली है।",
                )}
              </label>
              <small>
                {t(
                  "A new saved report uses one credit. Automatic mapping remembers confirmed headings on this browser.",
                  "नई रिपोर्ट एक क्रेडिट लेती है। स्वचालित मिलान इस ब्राउज़र में शीर्षक याद रखता है।",
                )}
              </small>
              <button value="save">
                {t("Generate report", "रिपोर्ट बनाएँ")}
              </button>
            </div>
          )}
        </fieldset>
        {busy && <p role="status">{t("Processing…", "प्रक्रिया जारी है…")}</p>}
        {error && (
          <div ref={notice} tabIndex={-1} role="alert" className="guideBox">
            {error.issues
              ? t(
                  "Check these rows, counting the header as row 1. First five shown. Download up to 100.",
                  "शीर्षक को पंक्ति 1 मानकर जाँचें। अधिकतम 100 त्रुटियाँ।",
                )
              : error.message}
            {error.formats?.length === 1 && error.formats[0] !== fmt && (
              <button
                type="button"
                onClick={() => {
                  format(error.formats[0]);
                  warn(false);
                  invalidate();
                }}
              >
                {t("Apply suggested format", "सुझाया प्रारूप लगाएँ")} ·{" "}
                {patterns[error.formats[0]]}
              </button>
            )}
            {error.issues?.slice(0, 5).map(([r, c, x], i) => (
              <p key={i}>
                {r} · {c} — {why[x]}
              </p>
            ))}
            <a
              download="validation.txt"
              href={
                "data:text/plain;charset=utf-8," +
                encodeURIComponent(
                  error.issues
                    ?.map(([r, c, x]) => [r, c, why[x]].join(" · "))
                    .join("\n") || error.message,
                )
              }
            >
              {t("Download validation report", "त्रुटि रिपोर्ट डाउनलोड करें")}
            </a>
          </div>
        )}
      </form>
    </article>
  );
}
export function ImportAdmin({ me }) {
  const t = useLanguage(),
    [data, set] = useState(null),
    [q, find] = useState(""),
    [kind, pick] = useState("ledger"),
    [busy, wait] = useState(false),
    [msg, tell] = useState("");
  async function run(path, body) {
    wait(true);
    tell("");
    try {
      if (path) await api("admin/" + path, body);
      set(await api("admin/imports"));
      if (path) tell(t("Saved", "सहेजा गया"));
    } catch (e) {
      tell(e.message);
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    run();
  }, []);
  if (!data) return <p role="status">{msg || "…"}</p>;
  const g = data.guides[kind],
    list = data.accounts.filter((a) =>
      a.email.includes(q.trim().toLowerCase()),
    );
  return (
    <article className="guided">
      <h3>{t("Upload diagnostics", "अपलोड जाँच")}</h3>
      <p>
        {t(
          "All-time attempts, including previews and retries. No uploaded values are logged.",
          "पूर्वावलोकन और दोबारा प्रयास शामिल हैं। फ़ाइल के मान लॉग नहीं होते।",
        )}
      </p>
      <div className="guideCards">
        {[
          ["inspected", t("Files read", "फ़ाइलें पढ़ीं")],
          ["file", t("Unreadable files", "अमान्य फ़ाइल")],
          ["date", t("Invalid date", "गलत तारीख")],
          ["amount", t("Invalid amount", "गलत राशि")],
          ["pair", t("Debit / credit", "डेबिट / क्रेडिट")],
          ["mapping", t("Mapping or limits", "कॉलम या सीमाएँ")],
        ].map(([k, v]) => (
          <div className="guideBox" key={k}>
            {v} <strong>{data.counts[k] || 0}</strong>
          </div>
        ))}
      </div>
      <h3>{t("Template and instructions", "नमूना और निर्देश")}</h3>
      <select
        aria-label={t("Template", "नमूना")}
        value={kind}
        onChange={(e) => pick(e.target.value)}
      >
        <option value="sales">{t("Sales only", "केवल बिक्री")}</option>
        <option value="expense">{t("Expenses only", "केवल खर्च")}</option>
        <option value="ledger">{t("Ledger", "बहीखाता")}</option>
        <option value="bank">{t("Bank", "बैंक")}</option>
      </select>
      <form
        key={kind + JSON.stringify(g)}
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          run("guides", {
            kind,
            headers: f.getAll("heading"),
            en: f.get("en"),
            hi: f.get("hi"),
          });
        }}
      >
        <div className="fields">
          {(single(kind)
            ? standaloneFields[kind]
            : kind === "ledger"
              ? ["Date", "Sales", "Cost", "Product"]
              : ["Date", "Description", "Debit", "Credit"]
          ).map((c, i) => (
            <label key={c}>
              {localize(t, c)}
              <input
                required
                maxLength={50}
                name="heading"
                defaultValue={g.headers[i]}
              />
            </label>
          ))}
        </div>
        {["en", "hi"].map((k) => (
          <label key={k}>
            {k === "en" ? "English" : "हिन्दी"}
            <textarea name={k} maxLength={450} defaultValue={g[k]} />
          </label>
        ))}
        <button disabled={busy}>
          {t("Publish template", "नमूना प्रकाशित करें")}
        </button>
      </form>
      <p role="status">{msg}</p>
      <h3>{t("Administrator access", "प्रशासक पहुँच")}</h3>
      <p>
        {t(
          "Verify your email first. For local setup put your ID in %LOCALAPPDATA%\\FinancialAnalyzer-UI\\admin.txt and restart the launcher. Only configured administrators can delegate access.",
          "ईमेल सत्यापित करें। स्थानीय सेटअप में अपनी आईडी admin.txt में डालकर लॉन्चर पुनः चलाएँ। केवल मूल प्रशासक अधिकार दे सकते हैं।",
        )}
      </p>
      <code>{me.id}</code>
      <input
        type="search"
        aria-label="Account email"
        placeholder={t("Search email", "ईमेल खोजें")}
        value={q}
        onChange={(e) => find(e.target.value)}
      />
      <div className="guideScroll">
        {list.map((a) => (
          <div className="split" key={a.id}>
            <span>
              {a.email} ·{" "}
              {a.verified
                ? t("Verified", "सत्यापित")
                : t("Unverified or blocked", "असत्यापित या अवरुद्ध")}{" "}
              · {a.role}
            </span>
            {data.root &&
              a.role !== "root" &&
              (a.verified || a.role === "admin") && (
                <button
                  disabled={busy}
                  className="ghost"
                  onClick={() => {
                    const grant = a.role === "user";
                    if (
                      confirm(
                        (grant
                          ? t(
                              "Grant full administrator access to ",
                              "पूर्ण अधिकार दें ",
                            )
                          : t(
                              "Revoke administrator access for ",
                              "अधिकार हटाएँ ",
                            )) +
                          a.email +
                          "?",
                      )
                    )
                      run("grants", { target: a.id, grant });
                  }}
                >
                  {a.role === "admin"
                    ? t("Revoke", "हटाएँ")
                    : t("Grant admin", "अधिकार दें")}
                </button>
              )}
          </div>
        ))}
      </div>
      <h3>{t("Recent template and access changes", "नमूना और अधिकार बदलाव")}</h3>
      {data.audit.map((x, i) => (
        <p key={i}>
          {new Date(x.at).toLocaleString()} ·{" "}
          {data.accounts.find((a) => a.id === x.actor)?.email || x.actor} ·{" "}
          {x.action} ·{" "}
          {data.accounts.find((a) => a.id === x.target)?.email || x.target}
        </p>
      ))}
    </article>
  );
}
