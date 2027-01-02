"use client";
import { useLanguage } from "../language";
import { inr } from "../common";

export const single = (kind) => kind === "sales" || kind === "expense";
export const measure = (kind, t) =>
  kind === "sales" ? t("Sales", "बिक्री") : t("Expenses", "खर्च");

export function Single({ kind, data, compact = false }) {
  const t = useLanguage();
  const months = Object.entries(data.months).sort(([a], [b]) =>
    a.localeCompare(b),
  );
  const groups = Object.entries(data.groups).sort((a, b) => b[1][0] - a[1][0]);
  function chart(title, rows) {
    if (!rows.length) return null;
    const max = rows.reduce((n, [, v]) => Math.max(n, v[0]), 1);
    return (
      <section className="guideBox">
        <h3>{title}</h3>
        <div className="guideScroll" tabIndex={0} aria-label={title}>
          {rows.map(([name, [amount]]) => (
            <div key={name} style={{ padding: "8px 0" }}>
              <div
                className="split"
                style={{ flexWrap: "wrap", overflowWrap: "anywhere" }}
              >
                <span>{name}</span>
                <strong>{inr(amount)}</strong>
              </div>
              <div
                style={{ height: 7, borderRadius: 5, background: "#d2e3e4" }}
              >
                <div
                  style={{
                    height: "100%",
                    borderRadius: 5,
                    width: (amount / max) * 100 + "%",
                    background: kind === "sales" ? "#087a70" : "#b64c12",
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      </section>
    );
  }
  return (
    <article>
      <h3>
        {measure(kind, t)} · {inr(data.total[0])}
      </h3>
      <p>
        {kind === "sales"
          ? t(
              "Costs were not supplied. Profit and margin are unavailable.",
              "लागत उपलब्ध नहीं है। लाभ और मार्जिन नहीं दिखाए गए हैं।",
            )
          : t(
              "Sales were not supplied. Profit and margin are unavailable.",
              "बिक्री उपलब्ध नहीं है। लाभ और मार्जिन नहीं दिखाए गए हैं।",
            )}
      </p>
      {chart(t("By month", "माह अनुसार"), compact ? months.slice(-6) : months)}
      {chart(
        kind === "sales"
          ? t("By product", "उत्पाद अनुसार")
          : t("By category", "श्रेणी अनुसार"),
        compact ? groups.slice(0, 5) : groups,
      )}
      {compact && (months.length > 6 || groups.length > 5) && (
        <small>
          {t(
            "Showing up to six latest months and five largest groups. Open the report for all rows.",
            "अंतिम छह माह और पाँच बड़े समूह तक। सभी के लिए रिपोर्ट खोलें।",
          )}
        </small>
      )}
    </article>
  );
}
