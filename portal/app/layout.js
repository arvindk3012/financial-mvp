export const dynamic = "force-dynamic";
import { LanguageProvider } from "./language";
import "./style.css";
export const metadata = {
  robots: { index: false, follow: false },
  title: "Financial Data Analyzer Pro | Business reports",
  description:
    "Review INR ledgers and bank cash flow. Export Excel and PDF reports.",
};
export default function Layout({ children }) {
  return (
    <html lang="en">
      <body>
        <LanguageProvider>{children}</LanguageProvider>
      </body>
    </html>
  );
}
