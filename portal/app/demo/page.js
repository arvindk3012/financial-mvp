import Demo from "./demo";
import { pageMeta } from "../site";
export function generateMetadata() {
  return pageMeta(
    "/demo",
    "Interactive finance demo | Financial Analyzer Pro",
    "Explore synthetic sales, costs and cash flow. Compare a cost reduction without uploading any data.",
  );
}
export default Demo;
