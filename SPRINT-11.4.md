# AI Financial Intelligence Centre

The workspace sidebar opens AI Analyser or Ask AI. Existing report pages and the legacy Streamlit analyser remain available. The local launcher keeps paid AI and live payments disabled.

## Data and deployment

Back up the database following SPRINT-5.md. The API startup uses the existing additive schema initializer. It creates portal_saved_analysis and portal_ai_settings. There is no report rewrite or new required environment variable. For a non-Compose setup initialize the schema before starting the updated API. To roll back, run the earlier build and leave the additional tables intact.

## Customer workflow

- Analyse document accepts the same CSV and first-sheet Excel data as New report. For a text PDF, extract one ruled table at a time and confirm the header, amounts and dates. Scans need separate OCR. Files are processed in memory. A new saved report consumes one report credit. Basic analysis and comparison use no assistant requests.
- Choose a saved report and month. Changes compare against the previous calendar month. Forecasts use the mean of the selected and previous two consecutive months. A movement of at least 25% against the median of three earlier consecutive months is flagged. Any positive movement from a zero median is flagged. These are descriptive estimates. Transfers remain part of bank cash flow. Rankings and product losses cover the full report. No missing sales or expenses are inferred.
- Compare two reports of the same kind at a time. Select a baseline month explicitly when periods differ. The analysis download includes the selected figures, comparison and current answers in plain text.
- Local questions and reviews count toward the same monthly allowance as the report advisor. Each request uses the selected report and month independently. Local mode matches topics and calculates answers. Unsaved exchanges are transient. Select Save this exchange before sending to retain a private question and answer in PostgreSQL. Delete it in AI history. Usage counters remain for quota enforcement. Database backups may contain previously saved entries.

## Optional advanced mode

Follow SPRINT-8.md for server credentials, model, and positive input and output rates. The server switch is authoritative. Admin → AI controls can pause external access, select the model ID, and update rate estimates when the provider is configured. Settings persist across restarts. Use a supported model and validate pricing separately. Rate changes affect future usage estimates only. No keys are returned to the browser.

Each advanced request requires verification and one-time consent. The server sends the current question and numerical context, excluding raw files, identifiers, group names, history and baseline reports. Avoid identifying details in questions. Remote failures use a local response and still consume an assistant request. Integration tests use a simulated provider.
