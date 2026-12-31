import "./style.css";
export const metadata = {
  title: "Financial Data Analyzer Pro | Business reports",
  description:
    "Review INR ledgers and bank cash flow. Export Excel and PDF reports.",
};
export default function Layout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
