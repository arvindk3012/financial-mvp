"use client";
import { createContext, useContext, useEffect, useState } from "react";
const Language = createContext(null);
export function LanguageProvider({ children }) {
  const [hi, set] = useState(false);
  useEffect(() => {
    try {
      set(localStorage.getItem("locale") === "hi");
    } catch {
      set(false);
    }
  }, []);
  useEffect(() => {
    document.documentElement.lang = hi ? "hi" : "en";
  }, [hi]);
  return (
    <Language.Provider value={(en, hindi) => (hi ? hindi : en)}>
      <div className="locale">
        <span>
          {hi
            ? "निजी परीक्षण · केवल काल्पनिक डेटा"
            : "Private pilot · Use sample data only"}
        </span>
        <button
          className="ghost"
          lang={hi ? "en" : "hi"}
          onClick={() => {
            try {
              localStorage.setItem("locale", hi ? "en" : "hi");
            } catch {
              /* Session-only switching when storage is blocked. */
            }
            set(!hi);
          }}
        >
          {hi ? "English" : "हिन्दी"}
        </button>
      </div>
      {children}
    </Language.Provider>
  );
}
export const useLanguage = () => useContext(Language);
const labels = {
  "AI Analyser": "एआई विश्लेषक",
  "Ask AI": "एआई से पूछें",
  "PDF extraction": "पीडीएफ निष्कर्षण",
  "Export & email": "निर्यात और ईमेल",
  Referrals: "रेफरल",
  "Loan planner": "ऋण योजना",
  "Support & trials": "सहायता और परीक्षण",
  Sales: "बिक्री",
  Costs: "लागत",
  Profit: "लाभ",
  Month: "महीना",
  "Net movement": "शुद्ध बदलाव",
  Inflow: "आवक",
  Outflow: "जावक",
  Overview: "सारांश",
  "Report history": "रिपोर्ट इतिहास",
  Subscription: "सदस्यता",
  Settings: "सेटिंग",
  Admin: "प्रशासन",
  "Saved reports": "सहेजी गई रिपोर्ट",
  "Reports left this month": "इस महीने शेष रिपोर्ट",
  Category: "श्रेणी",
  Product: "उत्पाद",
  Date: "तारीख",
  Description: "विवरण",
  Debit: "डेबिट",
  Credit: "क्रेडिट",
  Cost: "लागत",
};
export const localize = (tx, k) => tx(k, labels[k] || k);
