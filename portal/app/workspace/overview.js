"use client";
import { useEffect, useState } from "react";
import {
  ArrowDownLeft,
  ArrowUpRight,
  ChartNoAxesCombined,
  Files,
} from "lucide-react";
import { api, Bars, inr, labels } from "../common";
import { localize, useLanguage } from "../language";

const example = {
  kind: "ledger",
  data: {
    total: [6300000, 3650000, 2650000],
    months: {
      "2025-01": [800000, 500000],
      "2026-01": [1500000, 850000],
      "2026-02": [1800000, 1100000],
      "2026-03": [2200000, 1200000],
    },
  },
};

export default function Overview({ reports, me, open }) {
  const t = useLanguage();
  const [selected, select] = useState("");
  const id = selected || reports[0]?.id;
  const [loaded, set] = useState(null);
  const [attempt, retry] = useState(0);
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
  }, [id, attempt]);
  const report = !id ? example : loaded?.id === id ? loaded : null;
  const bank = report?.kind === "bank";
  const remaining = Math.max(0, me.limit - me.used);
  const percent = me.limit ? Math.min(100, (100 * me.used) / me.limit) : 0;
  const names = labels(bank);
  return (
    <section className="snapshot">
      <div className="charts">
        <article className="trend">
          <div className="chart-title">
            <h3>{t("Monthly movement", "मासिक बदलाव")}</h3>
            {id ? (
              <select
                aria-label={t("Choose report", "रिपोर्ट चुनें")}
                value={id}
                onChange={(e) => select(e.target.value)}
              >
                {reports.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title} ·{" "}
                    {new Date(r.created).toLocaleDateString("en-IN")}
                  </option>
                ))}
              </select>
            ) : (
              <span className="pill">{t("Sample ledger", "नमूना बहीखाता")}</span>
            )}
          </div>
          {!report ? (
            <p role="status">{t("Loading report…", "रिपोर्ट खुल रही है…")}</p>
          ) : report.error ? (
            <button
              onClick={() => {
                set(null);
                retry(attempt + 1);
              }}
            >
              {t("Retry loading report", "फिर प्रयास करें")}
            </button>
          ) : (
            <>
              <Bars months={report.data.months} bank={bank} />
              {id && (
                <button className="inspect" onClick={() => open(id)}>
                  {t("View report", "रिपोर्ट देखें")} <ArrowUpRight size={16} />
                </button>
              )}
            </>
          )}
        </article>
        <article className="usage">
          <h3>{t("Monthly allowance", "मासिक सीमा")}</h3>
          <div className="ring" style={{ "--used": percent + "%" }}>
            <div>
              <b>{remaining}</b>
              <small>{t("Reports left", "रिपोर्ट शेष")}</small>
            </div>
          </div>
          <div className="usage-key">
            <span>
              {t("Used", "उपयोग")} <b>{me.used}</b>
            </span>
            <span>
              {t("Limit", "सीमा")} <b>{me.limit}</b>
            </span>
          </div>
          <small>
            {localize(t, "Subscription")} · {me.plan}
          </small>
        </article>
      </div>
      <div className="figures">
        {[ArrowDownLeft, ArrowUpRight, ChartNoAxesCombined, Files].map(
          (Icon, i) => (
            <article key={i}>
              <Icon size={34} />
              <small>
                {i === 3
                  ? localize(t, "Saved reports")
                  : report?.data
                    ? localize(t, names[i]) +
                      (!id ? t(" · Sample", " · नमूना") : "")
                    : "—"}
              </small>
              <strong>
                {i === 3
                  ? reports.length
                  : report?.data
                    ? inr(report.data.total[i])
                    : "—"}
              </strong>
            </article>
          ),
        )}
      </div>
    </section>
  );
}
