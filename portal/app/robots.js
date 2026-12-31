import { site } from "./site";
export const dynamic = "force-dynamic";
export default function robots() {
  const { origin, index } = site();
  return index
    ? {
        rules: { userAgent: "*", allow: "/", disallow: ["/api/"] },
        sitemap: origin + "/sitemap.xml",
      }
    : { rules: { userAgent: "*", disallow: "/" } };
}
