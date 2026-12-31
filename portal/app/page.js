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
  return (
    <>
      <header>
        <nav>
          <Brand />
          <div className="links">
            <a href="#features">Features</a>
            <a href="#sample">Sample report</a>
            <a href="#pricing">Pricing</a>
            <a href="#help">Help</a>
          </div>
          <div className="actions">
            <a href="/login">Sign in</a>
            <a className="btn" href="/signup">
              Start free <ArrowRight />
            </a>
          </div>
        </nav>
      </header>
      <main>
        <section className="hero">
          <div>
            <div className="kicker">INR REPORTING FOR SMALL BUSINESSES</div>
            <h1>
              See where your
              <br /> business <em>earns.</em>
            </h1>
            <p className="lead">
              Turn your spreadsheets into a clear picture of profit, spending
              and cash flow. Check the numbers by month or product, then share
              the report.
            </p>
            <div className="actions">
              <a className="btn" href="/signup">
                Create a workspace <ArrowRight />
              </a>
              <a className="btn ghost" href="#sample">
                Explore sample
              </a>
            </div>
            <p className="note">
              10 reports a month during the pilot · No card required
            </p>
          </div>
          <article className="preview">
            <div className="split">
              <b>Profit overview</b>
              <small className="pill">Sample ledger</small>
            </div>
            <p>Profit on supplied costs</p>
            <strong>₹26,500</strong>
            <span className="percent">42.06% margin</span>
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
                Sales <b>₹63,000</b>
              </span>
              <span>
                Costs <b>₹36,500</b>
              </span>
            </div>
          </article>
        </section>
        <section id="features">
          <div className="kicker">HOW IT WORKS</div>
          <h2>From spreadsheet to report</h2>
          <div className="grid">
            {[
              [
                FileSpreadsheet,
                "Map your columns",
                "Upload a CSV or Excel sheet, choose the date format and confirm which fields to use.",
              ],
              [
                Activity,
                "Review profitability",
                "Compare sales and costs across products. See where costs rose 25% or more in one month.",
              ],
              [
                Landmark,
                "Track cash flow",
                "Group bank movements by month and estimated category. Export PDF summaries and Excel detail.",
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
            <div className="kicker">SYNTHETIC EXAMPLES</div>
            <h2>Check a report yourself</h2>
            <p>
              Use these practice files in a free workspace. The ledger has seven
              transactions and ₹26,500 profit. The bank example has ₹33,000 net
              inflow.
            </p>
            <div className="actions">
              <a href="/ledger.csv" download>
                <ArrowDownToLine />
                Ledger CSV
              </a>
              <a href="/bank.csv" download>
                <ArrowDownToLine />
                Bank CSV
              </a>
            </div>
          </div>
          <div className="tablewrap">
            <table>
              <thead>
                <tr>
                  <th>Month</th>
                  <th>Sales</th>
                  <th>Costs</th>
                  <th>Profit</th>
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
            <div className="kicker">PILOT PRICING</div>
            <h2>One free workspace</h2>
            <p>
              Use synthetic data during the pilot. Paid plans are not yet
              available.
            </p>
          </div>
          <article>
            <h3>₹0 / month</h3>
            {[
              "10 new reports per calendar month",
              "One business and one owner",
              "Saved history and unlimited downloads",
            ].map((t) => (
              <p className="inline" key={t}>
                <Check />
                {t}
              </p>
            ))}
            <a className="btn" href="/signup">
              Join the pilot <ArrowRight />
            </a>
          </article>
        </section>
        <section id="help">
          <h2>Help and common questions</h2>
          <details>
            <summary>What can I upload?</summary>
            <p>
              CSV or XLSX, first sheet only, up to 5 MB and 10,000 rows. Use
              positive costs, exclude subtotal rows and export formulas as
              values. For bank files, use separate debit and credit columns.
            </p>
          </details>
          <details>
            <summary>What is saved?</summary>
            <p>
              The portal saves your business details, report titles, aggregate
              figures, product labels and file fingerprints. It does not archive
              source files or send them to an AI provider.
            </p>
          </details>
          <details>
            <summary>How do I correct a report?</summary>
            <p>
              Correct your source data or mapping and submit a new report.
              Identical submissions reopen the saved version without consuming
              another credit.
            </p>
          </details>
        </section>
      </main>
      <footer>
        <Brand />
        <span className="inline">
          <BadgeCheck />
          Private pilot · INR
        </span>
      </footer>
    </>
  );
}
