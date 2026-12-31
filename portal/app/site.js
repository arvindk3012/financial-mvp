export function site() {
  const url = new URL(process.env.PORTAL_ORIGIN || "http://localhost:3000");
  return {
    origin: url.origin,
    index: process.env.PORTAL_INDEX === "yes" && url.protocol === "https:",
  };
}
export function pageMeta(path, title, description) {
  const { origin, index } = site();
  const url = origin + path;
  return {
    title,
    description,
    alternates: { canonical: url },
    robots: { index, follow: index },
    openGraph: {
      title,
      description,
      url,
      type: "website",
      locale: "en_IN",
      siteName: "Financial Analyzer Pro",
    },
    twitter: { card: "summary", title, description },
  };
}
