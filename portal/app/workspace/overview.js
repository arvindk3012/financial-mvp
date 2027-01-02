"use client";
import { Single, single } from "./single";
import { useEffect, useState } from "react";
import {
  ArrowDownLeft,
  ArrowUpRight,
  ChartNoAxesCombined,
  Percent,
  SlidersHorizontal,
} from "lucide-react";
import { api, Bars, inr, labels } from "../common";
import { localize, useLanguage } from "../language";

export default function Overview({ reports, me, open }) {
  const t = useLanguage(),
    [choice, select] = useState(""),
    [loaded, set] = useState(null),
    [retry, refresh] = useState(0);
  const id = choice || reports[0]?.id;
  useEffect(() => {
    if (!id) return;
    let current = true;
    api("reports/" + id)
      .then((r) => {
        if (current) set(r);
      })
      .catch(() => {
        if (current) set({ id, error: true });
      });
    return () => {
      current = false;
    };
  }, [id, retry]);
  if (!id) return null;
  return (
    <section className="snapshot">
      <div className="report-picker">
        <label>
          {t("Report", "रिपोर्ट")}
          <select
            aria-label={t("Choose report", "रिपोर्ट चुनें")}
            value={id}
            onChange={(e) => select(e.target.value)}
          >
            {reports.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title} · {new Date(r.created).toLocaleDateString("en-IN")}
              </option>
            ))}
          </select>
        </label>
        <button className="ghost" onClick={() => open(id)}>
          {t("View report", "रिपोर्ट देखें")}
          <ArrowUpRight />
        </button>
      </div>
      {loaded?.id !== id ? (
        <p role="status">{t("Loading report…", "रिपोर्ट खुल रही है…")}</p>
      ) : loaded.error ? (
        <button onClick={() => refresh(retry + 1)}>
          {t("Retry loading report", "पुनः प्रयास करें")}
        </button>
      ) : single(loaded.kind) ? (
        <Single kind={loaded.kind} data={loaded.data} compact />
      ) : (
        <Metrics key={id} report={loaded} me={me} />
      )}
    </section>
  );
}

function Metrics({ report, me }) {
  const t = useLanguage(),
    bank = report.kind === "bank",
    names = labels(bank),
    data = report.data;
  const months = Object.keys(data.months).sort();
  const [period, change] = useState(""),
    [hidden, hide] = useState([]);
  const key = "dashboard-widgets-" + me.id;
  useEffect(() => {
    try {
      const h = JSON.parse(localStorage.getItem(key));
      if (Array.isArray(h)) hide(h);
    } catch {}
  }, [key]);
  const amounts = period ? data.months[period] : data.total;
  const [incoming, outgoing, net] = amounts;
  const prior = period
    ? new Date(
        Date.UTC(Number(period.slice(0, 4)), Number(period.slice(5)) - 2, 1),
      )
        .toISOString()
        .slice(0, 7)
    : "";
  const previous = data.months[prior];
  const share = incoming
    ? Math.round((1000 * (bank ? outgoing : net)) / incoming) / 10 + "%"
    : "—";
  const costData = Object.entries(data.groups)
    .filter(([, v]) => v[1] > 0)
    .sort((a, b) => b[1][1] - a[1][1]);
  const items = costData.slice(0, 3).map(([k, v]) => [k, v[1]]);
  if (costData.length > 3)
    items.push([
      t("Other", "अन्य"),
      costData.slice(3).reduce((v, [, r]) => v + r[1], 0),
    ]);
  const palette = [
    "var(--first,#078b81)",
    "var(--middle,#f1a043)",
    "var(--last,#4168be)",
    "#adbfd3",
  ];
  let offset = 0;
  const slices = items.map(([, v], i) => {
    const from = offset;
    offset += (100 * v) / data.total[1];
    return palette[i] + " " + from + "% " + offset + "%";
  });
  const widgets = [
    t("Monthly movement", "मासिक बदलाव"),
    bank
      ? t("Outflow by category", "श्रेणी के अनुसार खर्च")
      : t("Cost by product", "उत्पाद की लागत"),
  ];
  return (
    <>
      <div className="period-control">
        <strong>
          {bank
            ? t("Bank cash flow", "बैंक नकदी प्रवाह")
            : t("Profit & loss", "लाभ और हानि")}
        </strong>
        <select
          aria-label={t("Reporting period", "रिपोर्ट अवधि")}
          value={period}
          onChange={(e) => change(e.target.value)}
        >
          <option value="">
            {t("Full report", "पूरी रिपोर्ट")} · {months[0]} – {months.at(-1)}
          </option>
          {months.map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>
        <details>
          <summary>
            <SlidersHorizontal size={15} /> {t("Widgets", "विजेट")}
          </summary>
          {widgets.map((v, i) => (
            <label className="inline" key={i}>
              <input
                type="checkbox"
                checked={!hidden.includes(i)}
                onChange={() => {
                  let next = hidden.includes(i)
                    ? hidden.filter((n) => n !== i)
                    : [...hidden, i];
                  hide(next);
                  try {
                    localStorage.setItem(key, JSON.stringify(next));
                  } catch {}
                }}
              />
              {v}
            </label>
          ))}
        </details>
      </div>
      <div className="figures">
        {[ArrowDownLeft, ArrowUpRight, ChartNoAxesCombined, Percent].map(
          (Icon, i) => (
            <article key={i}>
              <Icon size={34} />
              <small>
                {i === 3
                  ? bank
                    ? t("Outflow / inflow", "खर्च / आवक")
                    : t("Net margin", "लाभ मार्जिन")
                  : localize(t, names[i])}
              </small>
              <strong>{i === 3 ? share : inr(amounts[i])}</strong>
              {i < 3 && previous && (
                <small>
                  {inr(amounts[i] - previous[i])}{" "}
                  {t("vs previous month", "पिछले माह से")}
                </small>
              )}
            </article>
          ),
        )}
      </div>
      <div className="charts">
        {!hidden.includes(0) && (
          <article className="trend">
            <div className="chart-title">
              <h3>{widgets[0]}</h3>
              <small>
                {t("Select a bar to inspect a month", "माह देखने के लिए बार चुनें")}
              </small>
            </div>
            <Bars
              bank={bank}
              months={data.months}
              selected={period}
              onPick={(m) => change(period === m ? "" : m)}
            />
            <p aria-live="polite">
              {period || t("Full report", "पूरी रिपोर्ट")} ·{" "}
              {localize(t, names[2])} <b>{inr(net)}</b>
            </p>
          </article>
        )}
        {!hidden.includes(1) && (
          <article className="usage">
            <h3>{widgets[1]}</h3>
            <small>{t("Full report", "पूरी रिपोर्ट")}</small>
            {items.length ? (
              <>
                <div
                  className="ring"
                  style={{
                    background: "conic-gradient(" + slices.join(",") + ")",
                  }}
                >
                  <div>
                    <b>{Math.round((items[0][1] * 100) / data.total[1])}%</b>
                    <small>{t("Top share", "सबसे बड़ा हिस्सा")}</small>
                  </div>
                </div>
                {items.map(([name, n], i) => (
                  <div key={i} className="distribution">
                    <i style={{ background: palette[i] }} />
                    <span>{name}</span>
                    <b>{inr(n)}</b>
                  </div>
                ))}
              </>
            ) : (
              <p>{t("No costs recorded", "खर्च दर्ज नहीं है")}</p>
            )}
          </article>
        )}
      </div>
    </>
  );
}
