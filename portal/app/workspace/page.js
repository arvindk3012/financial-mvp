"use client";
import { useState, useEffect } from "react";
import {
  Plus,
  FileDown,
  LogOut,
  FileSpreadsheet,
  ArrowRight,
  CheckCircle2,
  ArrowLeft,
} from "lucide-react";
import { api, Brand, inr, Bars, labels } from "../common";

function NewReport({ onSave }) {
  const [kind, setKind] = useState("ledger"),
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
      <h2>New report</h2>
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
              {k === "bank" ? "Bank cash flow" : "Profit & loss"}
            </button>
          ))}
        </div>
        <div className="split">
          <p>
            {bank
              ? "One INR account with separate debit and credit fields."
              : "One INR ledger with positive costs and no subtotal rows."}
          </p>
          <a href={bank ? "/bank.csv" : "/ledger.csv"} download>
            Sample CSV
          </a>
        </div>
        <label>
          Statement or ledger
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
          CSV or XLSX · First sheet · 5 MB · 10,000 rows. Use synthetic data.
        </small>
        {meta && (
          <div key={kind + meta.digest}>
            <p className="inline">
              <CheckCircle2 />
              {meta.rows} rows across {meta.columns.length} columns
            </p>
            <label>
              Report title
              <input
                name="title"
                required
                maxLength={100}
                placeholder="e.g. March review"
              />
            </label>
            <div className="fields">
              {names.map((n) => (
                <label key={n}>
                  {n}
                  <select
                    name="column"
                    required
                    defaultValue={
                      meta.columns.find(
                        (c) => c.toLowerCase() === n.toLowerCase(),
                      ) || ""
                    }
                  >
                    <option value="">Choose column</option>
                    {meta.columns.map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
            <label>
              Date format
              <select name="pattern" defaultValue={bank ? "DMY" : "ISO"}>
                <option value="ISO">YYYY-MM-DD</option>
                <option value="DMY">DD/MM/YYYY</option>
                <option value="DASH">DD-MM-YYYY</option>
                <option value="MDY">MM/DD/YYYY</option>
              </select>
            </label>
            {!!meta.duplicates && (
              <label className="inline">
                <input required type="checkbox" name="accept_repeats" />I
                checked the {meta.duplicates} exact repeats in the file and want
                to include them.
              </label>
            )}
            <label className="inline">
              <input required type="checkbox" />I checked the source and column
              mapping.
            </label>
            <button disabled={busy}>
              Generate report <ArrowRight />
            </button>
          </div>
        )}
        {busy && <p role="status">Processing…</p>}
        {error && <p role="alert">{error}</p>}
      </form>
    </article>
  );
}

function Breakdown({ name, rows, bank }) {
  return (
    <article>
      <h3>{name}</h3>
      <div className="tablewrap">
        <table>
          <thead>
            <tr>
              <th>{name}</th>
              {labels(bank).map((t) => (
                <th key={t}>{t}</th>
              ))}
              {!bank && <th>Margin</th>}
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

function Detail({ report, back }) {
  const { id, title, kind, data } = report,
    bank = kind === "bank";
  return (
    <>
      <button className="ghost" onClick={back}>
        <ArrowLeft />
        All reports
      </button>
      <div className="split">
        <div>
          <h2>{title}</h2>
          <p>
            {data.rows} rows · {data.duplicates} repeats · {data.brand.name}
          </p>
        </div>
        <div className="actions">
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
            <small>{l}</small>
            <h3>{inr(data.total[i])}</h3>
          </article>
        ))}
      </div>
      <article>
        <div className="split">
          <h3>Monthly movement</h3>
          {!bank && <span className="pill">{data.total[3]} margin</span>}
        </div>
        <Bars months={data.months} bank={bank} />
        <p>
          {bank
            ? "Includes transfers. Categories are estimated from transaction descriptions."
            : "Profit includes only supplied costs. PDF shows monthly totals. Excel includes product detail."}
        </p>
        {!!data.alerts.length && (
          <p>
            Costs rose at least 25% over the previous month in{" "}
            {data.alerts.join(", ")}.
          </p>
        )}
      </article>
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
  function show(name) {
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
        "Saved. Existing reports retain their original business name.",
      );
    } catch (e) {
      fail(e);
    }
  }
  return (
    <>
      <header>
        <nav>
          <Brand />
          <div className="actions">
            <a href="/#help">Help</a>
            <button
              className="ghost"
              onClick={async () => {
                try {
                  await api("logout", {});
                  window.location.replace("/");
                } catch (e) {
                  fail(e);
                }
              }}
            >
              <LogOut />
              Sign out
            </button>
          </div>
        </nav>
      </header>
      <main className="workspace">
        {error && <p role="alert">{error}</p>}
        {!me && !error && <p>Loading workspace…</p>}
        {me && (
          <>
            <div className="split">
              <div>
                <div className="kicker">BUSINESS WORKSPACE</div>
                <h2>{me.business}</h2>
              </div>
              <button onClick={() => show("New")}>
                <Plus />
                New report
              </button>
            </div>
            <div className="tabs">
              {["Overview", "Report history", "Subscription", "Settings"].map(
                (n) => (
                  <button
                    className={tab === n ? "active" : ""}
                    key={n}
                    onClick={() => show(n)}
                  >
                    {n}
                  </button>
                ),
              )}
            </div>
            {tab === "New" && (
              <NewReport
                onSave={async (id) => {
                  await refresh();
                  await open(id);
                }}
              />
            )}
            {tab === "Report" && detail && (
              <Detail report={detail} back={() => show("Report history")} />
            )}
            {tab === "Settings" && (
              <article>
                <h2>Business settings</h2>
                <p>Owner · {me.email}</p>
                <form onSubmit={save}>
                  <label>
                    Business name
                    <input
                      name="business"
                      defaultValue={me.business}
                      required
                      maxLength={32}
                      pattern="[ -~]+"
                    />
                  </label>
                  <button>Save changes</button>
                  {message && <p role="status">{message}</p>}
                </form>
              </article>
            )}
            {tab === "Subscription" && (
              <article>
                <h2>Free pilot</h2>
                <p>₹0 / month · No payment method required</p>
                <progress max={me.limit} value={me.used} />
                <p>
                  {me.used} of {me.limit} monthly reports used. The allowance
                  resets at the start of each month in UTC. Downloads and
                  identical reports do not count.
                </p>
              </article>
            )}
            {tab === "Overview" && (
              <div className="grid">
                {[
                  ["Saved reports", reports.length],
                  ["Reports left this month", me.limit - me.used],
                  ["Subscription", me.plan],
                ].map(([k, v]) => (
                  <article key={k}>
                    <small>{k}</small>
                    <h3>{v}</h3>
                  </article>
                ))}
              </div>
            )}
            {["Overview", "Report history"].includes(tab) && (
              <article>
                <h3>
                  {tab === "Overview" ? "Recent reports" : "Report history"}
                </h3>
                {!reports.length ? (
                  <div className="empty">
                    <FileSpreadsheet size={38} />
                    <h3>Start with a sample file</h3>
                    <p>
                      Use a sample ledger to check sales and costs, or a sample
                      bank statement to review cash flow.
                    </p>
                    <div className="actions">
                      <a href="/ledger.csv" download>
                        Ledger CSV
                      </a>
                      <a href="/bank.csv" download>
                        Bank CSV
                      </a>
                    </div>
                  </div>
                ) : (
                  reports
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
                              ? "Profit & loss"
                              : "Bank cash flow"}{" "}
                            · {new Date(r.created).toLocaleDateString("en-IN")}
                          </small>
                        </span>
                        <span>
                          {inr(r.total[2])}
                          <small>
                            {r.kind === "ledger" ? "Profit" : "Net movement"}
                          </small>
                        </span>
                        <ArrowRight />
                      </button>
                    ))
                )}
              </article>
            )}
          </>
        )}
      </main>
    </>
  );
}
