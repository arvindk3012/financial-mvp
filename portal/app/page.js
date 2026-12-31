"use client";
import { Pricing } from "./operations";
import { useLanguage } from "./language";
import {
  ArrowRight,
  ArrowDownToLine,
  FileSpreadsheet,
  Activity,
  Landmark,
  BadgeCheck,
  Check,
} from "lucide-react";
import { Brand, Bars } from "./common";
const months = {
  "2025-01": [8000, 5000],
  "2026-01": [15000, 8500],
  "2026-02": [18000, 11000],
  "2026-03": [22000, 12000],
};
export default function Home() {
  const tx = useLanguage();
  return (
    <>
      <header>
        <nav>
          <Brand />
          <div className="links">
            <a href="#features">{tx("Features", "सुविधाएँ")}</a>
            <a href="#sample">{tx("Sample report", "नमूना रिपोर्ट")}</a>
            <a href="#pricing">{tx("Pricing", "कीमतें")}</a>
            <a href="#help">{tx("Help", "सहायता")}</a>
          </div>
          <div className="actions">
            <a href="/login">{tx("Sign in", "साइन इन करें")}</a>
            <a className="btn" href="/signup">
              {" "}
              {tx("Start free", "मुफ़्त शुरू करें")} <ArrowRight />
            </a>
          </div>
        </nav>
      </header>
      <main>
        <section className="hero">
          <div>
            <div className="kicker">
              {tx(
                "INR REPORTING FOR SMALL BUSINESSES",
                "छोटे व्यवसायों के लिए रुपये में रिपोर्ट",
              )}
            </div>
            <h1>
              {" "}
              {tx("See where your", "जानें आपका")} <br />{" "}
              {tx("business", "व्यवसाय कहाँ")} <em>{tx("earns.", "कमाता है।")}</em>
            </h1>
            <p className="lead">
              {" "}
              {tx(
                "Turn your spreadsheets into a clear picture of profit, spending and cash flow. Check the numbers by month or product, then share the report.",
                "अपनी शीट से लाभ, खर्च और नकदी प्रवाह समझें। महीने या उत्पाद के अनुसार आँकड़े देखें और रिपोर्ट साझा करें।",
              )}{" "}
            </p>
            <div className="actions">
              <a className="btn" href="/signup">
                {" "}
                {tx("Create a workspace", "कार्यक्षेत्र बनाएँ")} <ArrowRight />
              </a>
              <a className="btn ghost" href="#sample">
                {" "}
                {tx("Explore sample", "नमूना देखें")}{" "}
              </a>
            </div>
            <p className="note">
              {" "}
              {tx(
                "10 reports a month during the pilot · No card required",
                "हर महीने 10 रिपोर्ट · कार्ड आवश्यक नहीं",
              )}{" "}
            </p>
          </div>
          <article className="preview">
            <div className="split">
              <b>{tx("Profit overview", "लाभ का सारांश")}</b>
              <small className="pill">
                {tx("Sample ledger", "नमूना बहीखाता")}
              </small>
            </div>
            <p>{tx("Profit on supplied costs", "दी गई लागत के आधार पर लाभ")}</p>
            <strong>₹26,500</strong>
            <span className="percent">
              {tx("42.06% margin", "42.06% मार्जिन")}
            </span>
            <Bars
              months={Object.fromEntries(
                Object.entries(months).map(([k, v]) => [
                  k,
                  v.map((n) => n * 100),
                ]),
              )}
            />
            <div className="split foot">
              <span>
                {" "}
                {tx("Sales", "बिक्री")} <b>₹63,000</b>
              </span>
              <span>
                {" "}
                {tx("Costs", "लागत")} <b>₹36,500</b>
              </span>
            </div>
          </article>
        </section>
        <section id="features">
          <div className="kicker">{tx("HOW IT WORKS", "यह कैसे काम करता है")}</div>
          <h2>{tx("From spreadsheet to report", "शीट से रिपोर्ट तक")}</h2>
          <div className="grid">
            {[
              [
                FileSpreadsheet,
                tx("Map your columns", "कॉलम चुनें"),
                tx(
                  "Upload a CSV or Excel sheet, choose the date format and confirm which fields to use.",
                  "CSV या Excel अपलोड करें, तारीख का प्रारूप और कॉलम चुनें।",
                ),
              ],
              [
                Activity,
                tx("Review profitability", "लाभ की समीक्षा करें"),
                tx(
                  "Compare sales and costs across products. See where costs rose 25% or more in one month.",
                  "उत्पाद के अनुसार बिक्री और लागत की तुलना करें। देखें कहाँ मासिक लागत कम से कम 25% बढ़ी।",
                ),
              ],
              [
                Landmark,
                tx("Track cash flow", "नकदी प्रवाह देखें"),
                tx(
                  "Group bank movements by month and estimated category. Export PDF summaries and Excel detail.",
                  "महीने और अनुमानित श्रेणी के अनुसार लेनदेन देखें। PDF सारांश और Excel विवरण डाउनलोड करें।",
                ),
              ],
            ].map(([Icon, title, copy]) => (
              <article key={title}>
                <Icon />
                <h3>{title}</h3>
                <p>{copy}</p>
              </article>
            ))}
          </div>
        </section>
        <section id="sample" className="panel">
          <div>
            <div className="kicker">
              {tx("SYNTHETIC EXAMPLES", "काल्पनिक उदाहरण")}
            </div>
            <h2>{tx("Check a report yourself", "रिपोर्ट खुद जाँचें")}</h2>
            <p>
              {" "}
              {tx(
                "Use these practice files in a free workspace. The ledger has seven transactions and ₹26,500 profit. The bank example has ₹33,000 net inflow.",
                "मुफ़्त खाते में इन फ़ाइलों का उपयोग करें। बहीखाते में सात लेनदेन और ₹26,500 लाभ है। बैंक उदाहरण में शुद्ध आवक ₹33,000 है।",
              )}{" "}
            </p>
            <div className="actions">
              <a href="/ledger.csv" download>
                <ArrowDownToLine /> {tx("Ledger CSV", "बहीखाता CSV")}{" "}
              </a>
              <a href="/bank.csv" download>
                <ArrowDownToLine /> {tx("Bank CSV", "बैंक CSV")}{" "}
              </a>
            </div>
          </div>
          <div className="tablewrap">
            <table>
              <thead>
                <tr>
                  <th>{tx("Month", "महीना")}</th>
                  <th>{tx("Sales", "बिक्री")}</th>
                  <th>{tx("Costs", "लागत")}</th>
                  <th>{tx("Profit", "लाभ")}</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(months).map(([k, [r, c]]) => (
                  <tr key={k}>
                    <td>{k}</td>
                    {[r, c, r - c].map((v, i) => (
                      <td key={i}>₹{v.toLocaleString("en-IN")}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
        <section id="pricing" className="panel">
          <div>
            <div className="kicker">
              {tx("PILOT PRICING", "परीक्षण की कीमत")}
            </div>
            <h2>{tx("One free workspace", "एक मुफ़्त कार्यक्षेत्र")}</h2>
            <p>
              {" "}
              {tx(
                "Use synthetic data during the pilot. See Subscription for available plans.",
                "परीक्षण में काल्पनिक डेटा का उपयोग करें। उपलब्ध योजनाएँ सदस्यता में देखें।",
              )}{" "}
            </p>
          </div>
          <article>
            <h3>{tx("₹0 / month", "₹0 प्रति माह")}</h3>
            {[
              tx("10 new reports per calendar month", "हर महीने 10 नई रिपोर्ट"),
              tx("One business and one owner", "एक व्यवसाय और एक मालिक"),
              tx(
                "Saved history and unlimited downloads",
                "सहेजी गई रिपोर्ट और असीमित डाउनलोड",
              ),
            ].map((t) => (
              <p className="inline" key={t}>
                <Check />
                {t}
              </p>
            ))}
            <a className="btn" href="/signup">
              {" "}
              {tx("Join the pilot", "परीक्षण में शामिल हों")} <ArrowRight />
            </a>
          </article>
        </section>
        <Pricing />
        <section id="help">
          <h2>{tx("Help and common questions", "सहायता और सामान्य प्रश्न")}</h2>
          <details>
            <summary>
              {tx("What can I upload?", "मैं क्या अपलोड कर सकता हूँ?")}
            </summary>
            <p>
              {" "}
              {tx(
                "CSV or XLSX, first sheet only, up to 5 MB and 10,000 rows. Use positive costs, exclude subtotal rows and export formulas as values. For bank files, use separate debit and credit columns.",
                "CSV या XLSX की पहली शीट, अधिकतम 5 MB और 10,000 पंक्तियाँ। लागत धनात्मक रखें, उप-योग हटाएँ और सूत्रों को मान में बदलें। डेबिट और क्रेडिट के लिए अलग कॉलम रखें।",
              )}{" "}
            </p>
          </details>
          <details>
            <summary>{tx("What is saved?", "क्या सहेजा जाता है?")}</summary>
            <p>
              {" "}
              {tx(
                "The portal saves your business details, report titles, aggregate figures, product labels and file fingerprints. It does not archive source files or send them to an AI provider.",
                "व्यवसाय विवरण, रिपोर्ट शीर्षक, कुल आँकड़े, उत्पाद नाम और फ़ाइल की पहचान सहेजी जाती है। मूल फ़ाइलें संग्रहित या AI सेवा को नहीं भेजी जातीं।",
              )}{" "}
            </p>
          </details>
          <details>
            <summary>
              {tx("How do I correct a report?", "रिपोर्ट कैसे सुधारें?")}
            </summary>
            <p>
              {" "}
              {tx(
                "Correct your source data or mapping and submit a new report. Identical submissions reopen the saved version without consuming another credit.",
                "डेटा या कॉलम सुधारकर नई रिपोर्ट भेजें। समान रिपोर्ट दोबारा खोलने से सीमा पर असर नहीं पड़ता।",
              )}{" "}
            </p>
          </details>
        </section>
      </main>
      <footer>
        <Brand />
        <span className="inline">
          <BadgeCheck /> {tx("Private pilot · INR", "निजी परीक्षण · INR")}{" "}
        </span>
      </footer>
    </>
  );
}
