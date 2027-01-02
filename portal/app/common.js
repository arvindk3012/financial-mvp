"use client";
import { useLanguage, localize } from "./language";
import { ChartNoAxesColumnIncreasing } from "lucide-react";

export function Brand({ onOverview } = {}) {
  return (
    <a
      className="brand"
      href={onOverview ? "/workspace" : "/"}
      aria-label={onOverview ? "Financial Analyzer" : undefined}
      title={onOverview ? "Financial Analyzer" : undefined}
      onClick={onOverview && ((event) => {
        if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey || event.button !== 0) return;
        event.preventDefault();
        onOverview();
      })}
    >
      <i>
        <ChartNoAxesColumnIncreasing size={22} strokeWidth={3} />
      </i>
      Financial Analyzer <small>PRO</small>
    </a>
  );
}

export const inr = (v) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(v / 100);
export const labels = (bank) =>
  bank ? ["Inflow", "Outflow", "Net movement"] : ["Sales", "Costs", "Profit"];

export async function api(path, body, method) {
  const form = body instanceof FormData;
  const response = await fetch("/api/" + path, {
    method: method || (body ? "POST" : "GET"),
    cache: "no-store",
    headers: {
      "X-Portal": "1",
      "X-Language": document.documentElement.lang,
      ...(form ? {} : { "Content-Type": "application/json" }),
    },
    body: form ? body : JSON.stringify(body),
  });
  const result = await response.json().catch(() => null);
  if (response.ok && result === null)
    throw new Error(
      document.documentElement.lang === "hi"
        ? "सेवा से सही उत्तर नहीं मिला।"
        : "Invalid service response. Please retry.",
    );
  if (!response.ok) {
    const error = new Error(
      typeof result?.detail === "string"
        ? result?.detail
        : result?.detail?.[0]?.msg ||
            "Service unavailable. Check the API and try again.",
    );
    error.status = response.status;
    error.issues = result?.issues;
    error.formats = result?.formats;
    throw error;
  }
  return result;
}

export function Bars({ months, bank = false, onPick, selected }) {
  const tx = useLanguage();
  const rows = Object.entries(months).sort();
  const max = rows.reduce((m, [, v]) => Math.max(m, v[0], v[1]), 1);
  return (
    <div className="plot">
      <div className="legend">
        <span>{localize(tx, labels(bank)[0])}</span>
        <span>{localize(tx, labels(bank)[1])}</span>
      </div>
      <div className="scroll">
        <div className="bars">
          {rows.map(([date, vals]) => (
            <div
              key={date}
              className="pair"
              title={date + " · " + inr(vals[0]) + " / " + inr(vals[1])}
            >
              {onPick && (
                <button
                  type="button"
                  className="bar-pick"
                  aria-pressed={date === selected}
                  aria-label={
                    date + " · " + inr(vals[0]) + " / " + inr(vals[1])
                  }
                  onClick={() => onPick(date)}
                />
              )}
              {[0, 1].map((i) => (
                <div key={i} style={{ height: (100 * vals[i]) / max + "%" }} />
              ))}
              <small>
                {new Date(date + "-01T12:00:00Z").toLocaleString("en-GB", {
                  month: "short",
                  year: "2-digit",
                  timeZone: "UTC",
                })}
              </small>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
