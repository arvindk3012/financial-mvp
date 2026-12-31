# Sprint 8 · Financial intelligence

The portal defaults to local processing. Live payments remain disabled. Use synthetic files while evaluating. No paid model or payment key is required.

## Upgrade safely

For the isolated Compose pilot, reuse the existing S7_PASSWORD and project volume. Back up the database first. Rebuild the application with `docker compose -f compose.sprint7.yaml up -d --build --wait`. The API runs the additive schema step before serving traffic. Run `docker compose -f compose.sprint7.yaml --profile test run --rm --build checks` on a disposable instance only.

For an existing non-Compose installation follow [the backup procedure](SPRINT-5.md) and run `scripts\portal.cmd initialize` before starting the new services. For deployment using [the release guide](SPRINT-7.3.md), back up, verify restoration on an isolated copy and run `python -m api.schema` once with an authorised migration role before starting the new runtime. Check runtime grants on portal_ai_requests and portal_ai_allowances. These are the only new tables. Health checks require both. Roll back the application pair together and retain the tables. No existing report needs to be reprocessed.

## Explore

- Open a saved report in Report history. Select a month in Financial intelligence. The local assistant supports questions about profit, costs, savings, score, unusual spending and forecasts in English and Hindi. It matches words to labelled examples by cosine similarity. It does not know prior chat turns. Choose Generate monthly review to get a short narrative and download a UTF-8 text copy. Changing period or leaving the report clears the visible exchange.
- The report score gives up to 50 points for the proportion of non-negative months in the most recent consecutive run (maximum 12) and 50 for the selected month's net-to-receipts ratio scaled from 0 to 20 percent. Without receipts no score is shown. Short histories and transfers can distort this indicator. It is not a credit score.
- Forecasts require three consecutive months ending at the selection. The same mean monthly net is accumulated over the next three periods. For bank accounts, enter the selected month's closing balance and recalculate. The default is zero. Ledger forecasts start at zero and show cumulative profit. These estimates assume complete months and no seasonal change.
- Spending flags compare each eligible month in the consecutive window against the preceding three-month median. A rise of at least 25 percent triggers review. A positive value following a zero median is also flagged. These are aggregate changes, not fraud findings. Existing month-to-month ledger alerts are unchanged.
- A 5 percent reduction is an illustrative scenario with unchanged receipts. Whole-file product losses and cost rankings are separate from selected-month figures. For new bank reports the local nearest-example model refines only unmatched debit descriptions. Original groups and exports are unchanged. The new snapshot field contains estimated totals only. Old and deduplicated reports retain their original categories.
- Loan planner compares fixed-rate monthly reducing-balance schedules in paise. Enter the annual percentage, outstanding balance, EMI and extra payment. An optional target of 1–600 months finds the smallest nonnegative extra amount by binary search. The existing EMI must repay within 600 months. No fees, taxes, lender restrictions or changes in rate are modelled. No account is modified.

## Usage and external processing

Admin shows the latest 12 UTC months grouped by model, status and plan, with token counts and estimated USD costs. The initial monthly limits are 5 for pilot, 15 for trial and 30 per paid plan. Edit them in Admin. Zero pauses requests. One question or generated review uses one unit. A row lock protects reservations. Switching tier changes the cap without resetting monthly usage. Viewing estimates, downloads and EMI comparisons do not use the assistant allowance or existing report credits.

The external option is off unless all of the following server settings are supplied privately. Keep credentials outside Git and out of public Next.js variables.

- PORTAL_AI=openai
- PORTAL_AI_KEY dedicated to this service
- PORTAL_AI_MODEL for a Chat Completions model supporting system messages, store=false and max_completion_tokens
- PORTAL_AI_INPUT_USD_PER_M and PORTAL_AI_OUTPUT_USD_PER_M set to positive USD rates per million tokens for that model

A verified user must select the external option for each request. It sends the question and selected numeric report context, including projections, to OpenAI. It does not automatically include names, product labels, raw files, transaction descriptions or loan inputs. Users can still type sensitive details, so use only synthetic questions. The server does not save prompts, answers or loan scenarios. No tools, transactions or account changes are available to model output.

Provider timeouts and malformed answers fall back to local responses without automatic retry. Attempts count even on fallback. Reserved rows can remain after interruption. Costs use reported input and output tokens and configured rates rounded up to microdollars. Missing usage, discounts, caching and provider-side adjustments can make them differ from actual billing. Configure independent provider spending limits and reconcile before enabling broader access. Test the chosen model in staging before allowing real use.

## Regression coverage

Run the existing portal and Streamlit suites plus `python -m unittest api.test_intelligence` against a disposable V1_TEST_POSTGRES database. Provider tests simulate responses, token charges and failures. The Chromium smoke test covers report creation, PDF and spreadsheet export, monthly review download, assistant and loan comparisons. Live payments stay off.
