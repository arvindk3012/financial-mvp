import { pageMeta } from "../site";
import Policies from "./policies";
export function generateMetadata() {
  return pageMeta(
    "/policies",
    "Privacy, pilot terms and refunds | Financial Analyzer Pro",
    "Read how the reporting pilot stores data, manages trials and handles test refunds.",
  );
}
export default Policies;
