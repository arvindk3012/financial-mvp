"use client";
import ThemeEditor, { themeStyle } from "./theme";
import { defaults, Preferences, PdfTools, Exports, ExtraFields } from "./tools";
import Overview from "./overview";
import "./dashboard.css";
import { Welcome, Referrals } from "../growth";
import { Intelligence, Loan } from "../intelligence";
import { Operations } from "../operations";
import { useLanguage, localize } from "../language";
import { Admin, Billing, Verification } from "../commerce";

import { useState, useEffect } from "react";
import {
  Menu,
  FileSearch,
  Send,
  Plus,
  LayoutDashboard,
  History,
  WalletCards,
  Settings,
  LifeBuoy,
  Calculator,
  Users,
  ShieldCheck,
  Search,
  FileDown,
  LogOut,
  FileSpreadsheet,
  ArrowRight,
  CheckCircle2,
  ArrowLeft,
} from "lucide-react";
import { api, Brand, inr, Bars, labels } from "../common";

function NewReport({ onSave, initial, manual }) {
  const tx = useLanguage();
  const [kind, setKind] = useState(initial),
    [meta, setMeta] = useState(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const bank = kind === "bank";
  const names = bank
    ? ["Date", "Description", "Debit", "Credit"]
    : ["Date", "Sales", "Cost", "Product"];
  async function inspect(file) {
    setMeta(null);
    setError("");
    if (!file) return;
    if (file.size > 5000000) {
      setError("Choose a file under 5 MB.");
      return;
    }
    setBusy(true);
    try {
      const form = new FormData();
      form.set("file", file);
      setMeta(await api("inspect", form));
    } catch (e) {
      if (e.status === 401) window.location.replace("/login");
      else setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(e.currentTarget);
    form.set("source", meta.digest);
    form.set("kind", kind);
    form.set("fields", JSON.stringify(form.getAll("column")));
    form.delete("column");
    const options = {};
    for (const key of ["sales", "cost", "factors"]) {
      if (!bank && form.has(key)) options[key] = form.getAll(key);
      form.delete(key);
    }
    form.set("options", JSON.stringify(options));
    try {
      const saved = await api("reports", form);
      await onSave(saved.id);
    } catch (e) {
      if (e.status === 401) window.location.replace("/login");
      else setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <article>
      <h2>{tx("New report", "नई रिपोर्ट")}</h2>
      <form onSubmit={submit}>
        <div className="actions">
          {["ledger", "bank"].map((k) => (
            <button
              type="button"
              disabled={busy}
              className={kind === k ? "" : "ghost"}
              key={k}
              onClick={() => setKind(k)}
            >
              {k === "bank"
                ? tx("Bank cash flow", "बैंक नकदी प्रवाह")
                : tx("Profit & loss", "लाभ और हानि")}
            </button>
          ))}
        </div>
        <div className="split">
          <p>
            {bank
              ? tx(
                  "One INR account with separate debit and credit fields.",
                  "एक रुपये का खाता, डेबिट और क्रेडिट के अलग कॉलम।",
                )
              : tx(
                  "One INR ledger with positive costs and no subtotal rows.",
                  "रुपये में एक बहीखाता। लागत धनात्मक रखें और उप-योग हटाएँ।",
                )}
          </p>
          <a href={bank ? "/bank.csv" : "/ledger.csv"} download>
            {" "}
            {tx("Sample CSV", "नमूना CSV")}{" "}
          </a>
        </div>
        <label>
          {" "}
          {tx("Statement or ledger", "विवरण या बहीखाता")}{" "}
          <input
            type="file"
            name="file"
            required
            accept=".csv,.xlsx"
            onChange={(e) => inspect(e.target.files[0])}
            disabled={busy}
          />
        </label>
        <small>
          {" "}
          {tx(
            "CSV or XLSX · First sheet · 5 MB · 10,000 rows. Use synthetic data.",
            "CSV या XLSX · पहली शीट · 5 MB · 10,000 पंक्तियाँ। काल्पनिक डेटा लें।",
          )}{" "}
        </small>
        {meta && (
          <div key={kind + meta.digest}>
            <p className="inline">
              <CheckCircle2 />
              {meta.rows} {tx("rows across", "पंक्तियाँ और")} {meta.columns.length}{" "}
              {tx("columns", "कॉलम")}
            </p>
            <details>
              <summary>
                {tx("Preview first three rows", "पहली तीन पंक्तियाँ")}
              </summary>
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      {meta.columns.map((c) => (
                        <th key={c}>{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {meta.preview?.map((row, i) => (
                      <tr key={i}>
                        {row.map((v, j) => (
                          <td key={j}>{v}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
            <label>
              {tx("Report title", "रिपोर्ट का शीर्षक")}{" "}
              <input
                name="title"
                required
                maxLength={100}
                placeholder={tx("e.g. March review", "जैसे मार्च की समीक्षा")}
              />
            </label>
            <div className="fields">
              {names.map((n) => (
                <label key={n}>
                  {localize(tx, n)}
                  <select
                    name="column"
                    required
                    defaultValue={
                      manual
                        ? ""
                        : meta.columns.find(
                            (c) => c.toLowerCase() === n.toLowerCase(),
                          ) || ""
                    }
                  >
                    <option value="">{tx("Choose column", "कॉलम चुनें")}</option>
                    {meta.columns.map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
            <label>
              {" "}
              {tx("Date format", "तारीख का प्रारूप")}{" "}
              <select name="pattern" defaultValue={bank ? "DMY" : "ISO"}>
                <option value="ISO">YYYY-MM-DD</option>
                <option value="DMY">DD/MM/YYYY</option>
                <option value="DASH">DD-MM-YYYY</option>
                <option value="MDY">MM/DD/YYYY</option>
              </select>
            </label>
            {!bank && <ExtraFields meta={meta} />}
            {!!meta.duplicates && (
              <label className="inline">
                <input required type="checkbox" name="accept_repeats" />
                {tx("I checked the", "मैंने जाँची गई")} {meta.duplicates}{" "}
                {tx(
                  "exact repeats in the file and want to include them.",
                  "दोहराई गई पंक्तियाँ शामिल करने का निर्णय लिया है।",
                )}
              </label>
            )}
            <label className="inline">
              <input required type="checkbox" />
              {tx(
                "I checked the source and column mapping.",
                "मैंने स्रोत और कॉलम की जाँच कर ली है।",
              )}{" "}
            </label>
            <button disabled={busy}>
              {" "}
              {tx("Generate report", "रिपोर्ट बनाएँ")} <ArrowRight />
            </button>
          </div>
        )}
        {busy && <p role="status">{tx("Processing…", "प्रक्रिया जारी है…")}</p>}
        {error && <p role="alert">{error}</p>}
      </form>
    </article>
  );
}

function Breakdown({ name, rows, bank }) {
  const tx = useLanguage();
  return (
    <article>
      <h3>{localize(tx, name)}</h3>
      <div className="tablewrap">
        <table>
          <thead>
            <tr>
              <th>{localize(tx, name)}</th>
              {labels(bank).map((t) => (
                <th key={t}>{localize(tx, t)}</th>
              ))}
              {!bank && <th>{tx("Margin", "मार्जिन")}</th>}
            </tr>
          </thead>
          <tbody>
            {Object.entries(rows).map(([k, v]) => (
              <tr key={k}>
                <td>{k}</td>
                {v.slice(0, 3).map((n, i) => (
                  <td key={i}>{inr(n)}</td>
                ))}
                {!bank && <td>{v[3]}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </article>
  );
}

function Detail({ report, back, send }) {
  const tx = useLanguage();
  const { id, title, kind, data } = report,
    bank = kind === "bank";
  return (
    <>
      <button className="ghost" onClick={back}>
        <ArrowLeft /> {tx("All reports", "सभी रिपोर्ट")}{" "}
      </button>
      <div className="split">
        <div>
          <h2>{title}</h2>
          <p>
            {data.rows} {tx("rows", "पंक्तियाँ")} · {data.duplicates}{" "}
            {tx("repeats", "दोहराव")} · {data.brand.name}
          </p>
        </div>
        <div className="actions">
          <button onClick={send}>
            {tx("Export & email", "निर्यात और ईमेल")}
          </button>
          {["pdf", "xlsx"].map((f) => (
            <a
              className="btn ghost"
              key={f}
              href={"/api/reports/" + id + "/download/" + f}
            >
              <FileDown />
              {f === "pdf" ? "PDF" : "Excel"}
            </a>
          ))}
        </div>
      </div>
      <div className="grid">
        {labels(bank).map((l, i) => (
          <article key={l}>
            <small>{localize(tx, l)}</small>
            <h3>{inr(data.total[i])}</h3>
          </article>
        ))}
      </div>
      <article>
        <div className="split">
          <h3>{tx("Monthly movement", "मासिक बदलाव")}</h3>
          {!bank && (
            <span className="pill">
              {data.total[3]} {tx("margin", "मार्जिन")}
            </span>
          )}
        </div>
        <Bars months={data.months} bank={bank} />
        <p>
          {bank
            ? tx(
                "Includes transfers. Categories are estimated from transaction descriptions.",
                "स्थानांतरण शामिल हैं। श्रेणी का अनुमान विवरण से लगाया गया है।",
              )
            : tx(
                "Profit includes only supplied costs. PDF shows monthly totals. Excel includes product detail.",
                "लाभ में केवल दी गई लागत शामिल है। PDF में मासिक कुल और Excel में उत्पाद विवरण है।",
              )}
        </p>
        {!!data.alerts.length && (
          <p>
            {" "}
            {tx(
              "Costs rose at least 25% over the previous month in",
              "पिछले महीने से कम से कम 25% लागत बढ़ी",
            )}{" "}
            {data.alerts.join(", ")}.
          </p>
        )}
      </article>
      <div className="actions jumps">
        <a href="#insights">{tx("Insights & AI", "एआई विश्लेषण")}</a>
        <a href="#tables">{tx("Breakdowns", "विवरण")}</a>
      </div>
      <div id="insights">
        <Intelligence key={id} report={report} />
      </div>
      <div id="tables">
        {Object.entries(data.factors || {}).map(([name, rows]) => (
          <Breakdown key={name} name={name} rows={rows} bank={false} />
        ))}
      </div>
      <Breakdown name="Month" rows={data.months} bank={bank} />
      <Breakdown
        name={bank ? "Category" : "Product"}
        rows={data.groups}
        bank={bank}
      />
    </>
  );
}

export default function Workspace() {
  const tx = useLanguage();
  const [initial, choose] = useState("ledger");
  const [me, setMe] = useState(null),
    [reports, setReports] = useState([]),
    [tab, go] = useState("Overview"),
    [detail, setDetail] = useState(null),
    [error, setError] = useState(""),
    [message, setMessage] = useState("");
  function fail(e) {
    if (e.status === 401) window.location.replace("/login");
    else setError(e.message);
  }
  async function refresh() {
    const [user, items] = await Promise.all([api("me"), api("reports")]);
    setMe(user);
    setReports(items);
  }
  useEffect(() => {
    refresh().catch(fail);
    const check = (e) => {
      if (e.persisted) window.location.reload();
    };
    window.addEventListener("pageshow", check);
    return () => window.removeEventListener("pageshow", check);
  }, []);
  const [draft, preview] = useState(undefined);
  const [query, search] = useState("");
  const [menu, toggle] = useState(false),
    [type, filter] = useState(""),
    [since, from] = useState(""),
    [until, to] = useState(""),
    [exportId, target] = useState("");
  const results = reports.filter((r) => {
    const day = r.created.slice(0, 10);
    return (
      r.title.toLowerCase().includes(query.trim().toLowerCase()) &&
      (!type || r.kind === type) &&
      (!since || day >= since) &&
      (!until || day <= until)
    );
  });
  function clear() {
    filter("");
    from("");
    to("");
    search("");
  }
  function show(name) {
    clear();
    toggle(false);
    target("");
    search("");
    window.scrollTo(0, 0);
    go(name);
    setError("");
    setMessage("");
  }
  async function open(id) {
    try {
      setDetail(await api("reports/" + id));
      show("Report");
      window.scrollTo(0, 0);
    } catch (e) {
      fail(e);
    }
  }
  async function save(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    try {
      setMe(
        await api("me", Object.fromEntries(new FormData(e.target)), "PATCH"),
      );
      setMessage(
        tx(
          "Saved. Existing reports retain their original business name.",
          "सहेजा गया। पुरानी रिपोर्ट में मूल नाम रहेगा।",
        ),
      );
    } catch (e) {
      fail(e);
    }
  }
  return (
    <div
      className="desk"
      style={themeStyle(draft === undefined ? me?.theme : draft)}
      data-theme={
        (draft === undefined ? me?.theme : draft) ? "custom" : "default"
      }
    >
      <aside>
        <Brand />
        {me && (
          <>
            <button
              className="mobileMenu"
              aria-controls="navigation"
              aria-expanded={menu}
              onClick={() => toggle(!menu)}
            >
              <Menu />
              {tx("Menu", "मेन्यू")}
            </button>
            <div
              id="navigation"
              className={"rail" + (menu ? " expanded" : "")}
              role="navigation"
              aria-label={tx("Workspace", "कार्यक्षेत्र")}
            >
              {[
                "Overview",
                "Report history",
                "Subscription",
                "Settings",
                "Support & trials",
                "Loan planner",
                "Referrals",
                "PDF extraction",
                "Export & email",
                ...(me.admin ? ["Admin"] : []),
              ].map((n, i) => {
                const Icon = [
                  LayoutDashboard,
                  History,
                  WalletCards,
                  Settings,
                  LifeBuoy,
                  Calculator,
                  Users,
                  FileSearch,
                  Send,
                  ShieldCheck,
                ][i];
                return (
                  <button
                    aria-pressed={tab === n}
                    className={tab === n ? "active" : ""}
                    key={n}
                    onClick={() => show(n)}
                  >
                    <Icon size={18} />
                    {localize(tx, n)}
                  </button>
                );
              })}
            </div>
          </>
        )}
        {me && (
          <div className="plan-note">
            <WalletCards size={18} />
            {me.plan}
            <progress
              aria-label={tx("Reports used", "उपयोग की गई रिपोर्ट")}
              value={me.used}
              max={me.limit}
            />
            {me.used} / {me.limit} {tx("reports", "रिपोर्ट")}
          </div>
        )}
      </aside>
      <header>
        <nav>
          <label className="quick">
            <Search size={18} />
            <input
              type="search"
              aria-label={tx("Search reports", "रिपोर्ट खोजें")}
              placeholder={tx("Search reports…", "रिपोर्ट खोजें…")}
              value={query}
              onChange={(e) => {
                toggle(false);
                filter("");
                from("");
                to("");
                go("Report history");
                search(e.target.value);
              }}
            />
          </label>
          <div className="actions">
            <a href="/#help">{tx("Help", "सहायता")}</a>
            <button
              className="ghost"
              aria-label={tx("Sign out", "साइन आउट")}
              onClick={async () => {
                try {
                  await api("logout", {});
                  window.location.replace("/");
                } catch (e) {
                  fail(e);
                }
              }}
            >
              <LogOut /> {tx("Sign out", "साइन आउट")}{" "}
            </button>
          </div>
        </nav>
      </header>
      <main className="workspace">
        {error && <p role="alert">{error}</p>}
        {!me && !error && (
          <p>{tx("Loading workspace…", "कार्यक्षेत्र खुल रहा है…")}</p>
        )}
        {me && (
          <>
            <div className="split">
              <div>
                <div className="kicker">
                  {tab === "Admin"
                    ? tx("ADMIN CONSOLE", "प्रशासन")
                    : tx("BUSINESS WORKSPACE", "व्यावसायिक कार्यक्षेत्र")}{" "}
                  {tab !== "Admin" && (
                    <>
                      {" "}
                      · {me.plan} · {me.used}/{me.limit}{" "}
                      {tx("reports", "रिपोर्ट")}
                    </>
                  )}
                </div>
                <h2>
                  {tab === "Admin"
                    ? tx("Business operations", "व्यवसाय संचालन")
                    : me.business}
                </h2>
              </div>
              {tab === "Admin" ? (
                <button onClick={() => show("Overview")}>
                  {tx("My workspace", "मेरा कार्यक्षेत्र")}
                </button>
              ) : (
                <button
                  onClick={() => {
                    choose(defaults(me.id).kind === "bank" ? "bank" : "ledger");
                    show("New");
                  }}
                >
                  <Plus /> {tx("New report", "नई रिपोर्ट")}{" "}
                </button>
              )}
            </div>
            <div className="view" key={tab}>
              {tab === "Overview" && (
                <Welcome
                  show={show}
                  startReport={(goal) => {
                    choose(goal);
                    show("New");
                  }}
                />
              )}
              {tab === "PDF extraction" && <PdfTools />}
              {tab === "Export & email" && (
                <Exports
                  initial={exportId}
                  reports={reports}
                  me={me}
                  open={open}
                />
              )}
              {tab === "Referrals" && <Referrals me={me} />}
              {tab === "Loan planner" && <Loan />}
              {tab === "New" && (
                <NewReport
                  initial={initial}
                  manual={defaults(me.id).mapping === "manual"}
                  onSave={async (id) => {
                    await refresh();
                    await open(id);
                  }}
                />
              )}
              {tab === "Report" && detail && (
                <Detail
                  send={() => {
                    show("Export & email");
                    target(detail.id);
                  }}
                  report={detail}
                  back={() => show("Report history")}
                />
              )}
              {tab === "Support & trials" && <Operations />}
              {tab === "Settings" && (
                <article>
                  <h2>{tx("Business settings", "व्यवसाय सेटिंग")}</h2>
                  <p>
                    {tx("Owner ·", "मालिक ·")} {me.email}
                  </p>
                  <small>ID · {me.id}</small>
                  <p>
                    {me.verified
                      ? tx("Email verified", "ईमेल सत्यापित")
                      : tx(
                          "Email verification pending",
                          "ईमेल सत्यापन बाकी",
                        )}{" "}
                    ·{" "}
                    {me.admin
                      ? tx("Administrator", "व्यवस्थापक")
                      : tx("Owner", "मालिक")}
                  </p>
                  <Referrals me={me} settings />
                  <form onSubmit={save}>
                    <label>
                      {" "}
                      {tx("Business name", "व्यवसाय का नाम")}{" "}
                      <input
                        name="business"
                        defaultValue={me.business}
                        required
                        maxLength={32}
                        pattern="[ -~]+"
                      />
                    </label>
                    <button>{tx("Save changes", "बदलाव सहेजें")}</button>
                    {message && <p role="status">{message}</p>}
                  </form>
                </article>
              )}
              {tab === "Settings" && <Preferences me={me} />}
              {tab === "Settings" && (
                <ThemeEditor
                  saved={me.theme}
                  draft={draft}
                  preview={preview}
                  commit={(theme) => {
                    setMe((current) => ({ ...current, theme }));
                    preview(undefined);
                  }}
                />
              )}
              {tab === "Overview" && (
                <Overview me={me} reports={reports} open={open} />
              )}
              <Verification me={me} />
              {tab === "Subscription" && <Billing me={me} />}
              {tab === "Admin" && me.admin && <Admin me={me} />}
              {["Overview", "Report history"].includes(tab) && (
                <article>
                  <h3>
                    {tab === "Overview"
                      ? tx("Recent reports", "हाल की रिपोर्ट")
                      : tx("Report history", "रिपोर्ट इतिहास")}
                  </h3>
                  {tab === "Report history" && (
                    <div className="filters">
                      <label>
                        {tx("Report type", "प्रकार")}
                        <select
                          value={type}
                          onChange={(e) => filter(e.target.value)}
                        >
                          <option value="">{tx("All types", "सभी")}</option>
                          <option value="ledger">
                            {tx("Profit & loss", "लाभ और हानि")}
                          </option>
                          <option value="bank">
                            {tx("Bank cash flow", "नकदी प्रवाह")}
                          </option>
                        </select>
                      </label>
                      <label>
                        {tx("Created from (UTC)", "आरम्भ")}
                        <input
                          type="date"
                          value={since}
                          onChange={(e) => from(e.target.value)}
                        />
                      </label>
                      <label>
                        {tx("Through (UTC)", "अंत")}
                        <input
                          type="date"
                          value={until}
                          onChange={(e) => to(e.target.value)}
                        />
                      </label>
                      <button className="ghost" onClick={clear}>
                        {tx("Clear filters", "फ़िल्टर हटाएँ")}
                      </button>
                    </div>
                  )}
                  {(query || type || since || until) && !results.length ? (
                    <p role="status">
                      {tx("No matching reports", "कोई रिपोर्ट नहीं मिली")}
                    </p>
                  ) : !reports.length ? (
                    <div className="empty">
                      <FileSpreadsheet size={38} />
                      <h3>
                        {tx("Start with a sample file", "नमूना फ़ाइल से शुरू करें")}
                      </h3>
                      <p>
                        {" "}
                        {tx(
                          "Use a sample ledger to check sales and costs, or a sample bank statement to review cash flow.",
                          "बिक्री और लागत के लिए नमूना बहीखाता या नकदी प्रवाह के लिए बैंक विवरण लें।",
                        )}{" "}
                      </p>
                      <div className="actions">
                        <button
                          onClick={() => {
                            choose(
                              defaults(me.id).kind === "bank"
                                ? "bank"
                                : "ledger",
                            );
                            show("New");
                          }}
                        >
                          {tx("Upload a file", "फ़ाइल अपलोड करें")}
                        </button>
                        <a href="/demo">{tx("Explore demo", "डेमो देखें")}</a>
                        <a href="/ledger.csv" download>
                          {" "}
                          {tx("Ledger CSV", "बहीखाता CSV")}{" "}
                        </a>
                        <a href="/bank.csv" download>
                          {" "}
                          {tx("Bank CSV", "बैंक CSV")}{" "}
                        </a>
                      </div>
                    </div>
                  ) : (
                    results
                      .slice(0, tab === "Overview" ? 5 : undefined)
                      .map((r) => (
                        <button
                          className="list"
                          key={r.id}
                          onClick={() => open(r.id)}
                        >
                          <span>
                            {r.title}
                            <small>
                              {r.kind === "ledger"
                                ? tx("Profit & loss", "लाभ और हानि")
                                : tx("Bank cash flow", "बैंक नकदी प्रवाह")}{" "}
                              ·{" "}
                              {new Date(r.created).toLocaleDateString("en-IN")}
                            </small>
                          </span>
                          <span>
                            {inr(r.total[2])}
                            <small>
                              {r.kind === "ledger"
                                ? tx("Profit", "लाभ")
                                : tx("Net movement", "शुद्ध बदलाव")}
                            </small>
                          </span>
                          <ArrowRight />
                        </button>
                      ))
                  )}
                </article>
              )}
            </div>
          </>
        )}
      </main>
    </div>
  );
}
