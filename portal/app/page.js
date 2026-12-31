import Home from "./home";
import { headers } from "next/headers";
import { pageMeta, site } from "./site";
export function generateMetadata() {
  return pageMeta(
    "/",
    "Profit and cash flow reports for Indian businesses | Financial Analyzer Pro",
    "Turn INR ledgers and bank statements into monthly profit and cash flow reports. Try sample CSV files and export your results to Excel or PDF.",
  );
}
export default async function Page() {
  const nonce = (await headers()).get("x-nonce");
  const app = {
    "@context": "https://schema.org",
    "@type": "WebApplication",
    name: "Financial Analyzer Pro",
    applicationCategory: "FinanceApplication",
    operatingSystem: "Web",
    inLanguage: ["en", "hi"],
    url: site().origin,
  };
  return (
    <>
      <script
        nonce={nonce}
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify(app).replace(/</g, "\\u003c"),
        }}
      />
      <Home />
    </>
  );
}
