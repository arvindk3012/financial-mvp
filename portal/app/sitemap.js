import { site } from "./site";
export const dynamic = "force-dynamic";
export default function sitemap() {
  const { origin, index } = site();
  return index
    ? ["/", "/policies", "/demo"].map((path) => ({ url: origin + path }))
    : [];
}
