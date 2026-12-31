"use client";
import { useState } from "react";
import { Brand, Bars, inr, labels } from "../common";
import { useLanguage, localize } from "../language";
export default function Demo() {
  const t = useLanguage(),
    [bank, set] = useState(false),
    [cut, adjust] = useState(0);
  const sample = bank
    ? [
        [15000, 7000],
        [18000, 7500],
        [22000, 7500],
      ]
    : [
        [15000, 8500],
        [18000, 11000],
        [22000, 12000],
      ];
  const months = Object.fromEntries(
    sample.map(([a, b], i) => ["2026-0" + (i + 1), [a * 100, b * (100 - cut)]]),
  );
  const total = Object.values(months).reduce(
    ([x, y], [a, b]) => [x + a, y + b],
    [0, 0],
  );
  total.push(total[0] - total[1]);
  return (
    <main className="workspace">
      <div className="split">
        <Brand />
        <a href="/signup">{t("Start free", "मुफ़्त शुरू करें")}</a>
      </div>
      <article className="insight">
        <div className="kicker">
          {t(
            "INTERACTIVE DEMO · JAN–MAR 2026",
            "इंटरैक्टिव डेमो · जनवरी–मार्च 2026",
          )}
        </div>
        <h2>{t("Explore a sample business", "एक उदाहरण देखें")}</h2>
        <p>
          {t(
            "Synthetic figures only. No upload or account required. Your changes stay in this browser tab.",
            "काल्पनिक आँकड़े। फ़ाइल या खाता आवश्यक नहीं है। बदलाव इस टैब में रहते हैं।",
          )}
        </p>
        <div className="actions">
          {[false, true].map((v) => (
            <button
              key={String(v)}
              aria-pressed={bank === v}
              className={bank === v ? "" : "ghost"}
              onClick={() => {
                set(v);
                adjust(0);
              }}
            >
              {v
                ? t("Bank cash flow", "बैंक नकदी प्रवाह")
                : t("Profit & loss", "लाभ और हानि")}
            </button>
          ))}
        </div>
        <div aria-live="polite" className="grid">
          {labels(bank).map((k, i) => (
            <div key={k}>
              <small>{localize(t, k)}</small>
              <h3>{inr(total[i])}</h3>
            </div>
          ))}
        </div>
        <Bars months={months} bank={bank} />
        <label>
          {t("Reduce outgoings by", "खर्च घटाएँ")} {cut}%
          <input
            type="range"
            min="0"
            max="25"
            value={cut}
            onChange={(e) => adjust(Number(e.target.value))}
          />
        </label>
        <p>
          {t("Extra surplus at unchanged receipts", "समान आय पर अतिरिक्त बचत")} ·{" "}
          {inr(sample.reduce((a, v) => a + v[1] * cut, 0))}
        </p>
        <div className="actions">
          <a className="btn" href="/signup">
            {t("Create a workspace", "कार्यक्षेत्र बनाएँ")}
          </a>
          <button className="ghost" onClick={() => adjust(0)}>
            {t("Reset scenario", "रीसेट करें")}
          </button>
          <a href="/#pricing">{t("Compare plans", "योजनाएँ देखें")}</a>
        </div>
      </article>
    </main>
  );
}
