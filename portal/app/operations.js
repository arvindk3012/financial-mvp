"use client";
import { useLanguage } from "./language";
import { api, inr } from "./common";
import { usePanel } from "./panel";

export function Pricing() {
  const { data, notice } = usePanel("pricing"),
    t = useLanguage();
  return (
    <section className="commerce">
      {notice}
      <p>
        {t(
          "Private beta · No live charges. Free pilot includes 10 reports per month.",
          "निजी बीटा · कोई वास्तविक शुल्क नहीं। मुफ़्त परीक्षण में हर महीने 10 रिपोर्ट शामिल हैं।",
        )}
      </p>
      {data?.offer.days > 0 && (
        <p>
          {data.offer.days}{" "}
          {t(
            "days free for eligible verified accounts · No card",
            "दिन मुफ़्त · पात्र सत्यापित खाते · कार्ड आवश्यक नहीं",
          )}{" "}
          · {data.offer.quota} {t("reports/month", "रिपोर्ट/माह")}
        </p>
      )}
      <div className="grid">
        {data?.plans.map((p) => (
          <article key={p.code}>
            <h3>{p.name}</h3>
            <strong>
              {inr(p.amount)} /{" "}
              {p.period === "monthly" ? t("month", "माह") : t("year", "वर्ष")}
            </strong>
            <p>
              {p.quota} {t("reports per month", "रिपोर्ट प्रति माह")}
              {data.ai_limits && (
                <>
                  {" "}
                  · {data.ai_limits[p.code]}{" "}
                  {t("AI requests/month", "एआई अनुरोध/माह")}
                </>
              )}
            </p>
            <a href="/signup">{t("Join the pilot", "परीक्षण में शामिल हों")}</a>
          </article>
        ))}
      </div>
    </section>
  );
}

export function Operations({ admin = false, section }) {
  const { data, notice, busy, run } = usePanel(
    admin ? "admin/service" : "service",
  );
  const t = useLanguage();
  if (!data) return notice;
  function submit(path, convert = (d) => d) {
    return (e) => {
      e.preventDefault();
      const form = e.currentTarget;
      const values = Object.fromEntries(new FormData(form));
      run(async () => {
        await api(path, convert(values));
        form.reset();
      });
    };
  }
  const save = <button disabled={busy}>{t("Save", "सहेजें")}</button>;
  return (
    <div className="commerce">
      {notice}
      {(!admin || section === "support") && (
        <article>
          <h3>{t("Support tickets", "सहायता अनुरोध")}</h3>
          {!admin && (
            <form onSubmit={submit("service/tickets")}>
              <label>
                {t(
                  "Question · Leave out financial data and passwords",
                  "प्रश्न · वित्तीय जानकारी और पासवर्ड न दें",
                )}
                <textarea required name="text" maxLength={1500} />
              </label>
              <button disabled={busy}>{t("Send question", "प्रश्न भेजें")}</button>
            </form>
          )}
          {data.tickets.map((item) => (
            <div key={item.id}>
              <p>
                {admin && item.email} ·{" "}
                {item.closed ? t("Closed", "बंद") : t("Open", "खुला")}
              </p>
              <b>{item.question}</b>
              <p>{item.reply}</p>
              {admin && (
                <form
                  key={JSON.stringify(item)}
                  onSubmit={submit("admin/tickets/" + item.id, (d) => ({
                    ...d,
                    closed: !!d.closed,
                  }))}
                >
                  <label>
                    {t("Response", "उत्तर")}
                    <textarea
                      name="text"
                      defaultValue={item.reply}
                      required
                      maxLength={1500}
                    />
                  </label>
                  <label className="inline">
                    <input
                      type="checkbox"
                      name="closed"
                      defaultChecked={item.closed}
                    />
                    {t("Resolved", "हल किया गया")}
                  </label>
                  {save}
                </form>
              )}
            </div>
          ))}
        </article>
      )}
      {admin ? (
        <>
          {section === "summary" && (
            <article>
              <h3>{t("Sandbox analytics", "परीक्षण विश्लेषण")}</h3>
              <div className="grid">
                {[
                  [t("Gross sales", "कुल बिक्री"), inr(data.gross)],
                  [t("Refunded", "वापसी"), inr(data.refunded)],
                  [t("Net receipts", "शुद्ध प्राप्ति"), inr(data.net)],
                  [t("Active subscriptions", "सक्रिय सदस्यताएँ"), data.active],
                  [t("Open trial periods", "जारी परीक्षण"), data.trials],
                  [
                    t("Open tickets", "खुले अनुरोध"),
                    data.tickets.filter((x) => !x.closed).length,
                  ],
                ].map(([k, v]) => (
                  <div key={k}>
                    <small>{k}</small>
                    <h3>{v}</h3>
                  </div>
                ))}
              </div>
            </article>
          )}
          {section === "catalog" && (
            <article>
              <h3>{t("Free trial", "मुफ़्त परीक्षण")}</h3>
              <form
                key={JSON.stringify(data.offer)}
                onSubmit={submit("admin/offer", (d) => ({
                  days: +d.days,
                  quota: +d.quota,
                }))}
              >
                <label>
                  {t(
                    "Days (0 disables new trials)",
                    "दिन (0 नए परीक्षण बंद करता है)",
                  )}
                  <input
                    name="days"
                    type="number"
                    min="0"
                    max="90"
                    defaultValue={data.offer.days}
                    required
                  />
                </label>
                <label>
                  {t("Monthly report limit", "मासिक रिपोर्ट सीमा")}
                  <input
                    name="quota"
                    type="number"
                    min="10"
                    max="10000"
                    defaultValue={data.offer.quota}
                    required
                  />
                </label>
                {save}
              </form>
            </article>
          )}
          {section === "billing" && (
            <article>
              <h3>{t("Test refund requests", "परीक्षण वापसी अनुरोध")}</h3>
              {data.refunds.map((r) => (
                <div key={r.id}>
                  <p>
                    {r.buyer} · {r.payment} · {inr(r.amount)} · {r.status}{" "}
                    {r.remote}
                  </p>
                  <p>{r.reason}</p>
                  <div className="actions">
                    {(r.status === "requested"
                      ? ["approve", "reject"]
                      : r.status === "pending"
                        ? ["refresh"]
                        : []
                    ).map((action) => (
                      <button
                        key={action}
                        disabled={busy}
                        onClick={() =>
                          confirm(
                            action +
                              " · " +
                              r.payment +
                              " · " +
                              inr(r.amount) +
                              "?",
                          ) &&
                          run(() =>
                            api("admin/refunds/" + r.id + "/" + action, {}),
                          )
                        }
                      >
                        {t(
                          action,
                          {
                            approve: "स्वीकृत करें",
                            reject: "अस्वीकार करें",
                            refresh: "स्थिति देखें",
                          }[action],
                        )}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </article>
          )}
        </>
      ) : (
        <>
          {!admin && (
            <article>
              <h3>{t("Trial access", "परीक्षण सुविधा")}</h3>
              {data.expires ? (
                <p>
                  {t("Trial end date", "परीक्षण समाप्ति")} ·{" "}
                  {data.expires.slice(0, 10)} UTC
                </p>
              ) : data.eligible && data.offer.days > 0 ? (
                <>
                  <p>
                    {data.offer.quota}{" "}
                    {t(
                      "reports/month · No automatic charge",
                      "रिपोर्ट प्रति माह · स्वतः भुगतान नहीं",
                    )}
                  </p>
                  <button
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        await api("service/trial", {});
                        location.reload();
                      })
                    }
                  >
                    {t("Start free trial", "मुफ़्त परीक्षण शुरू करें")} ·{" "}
                    {data.offer.days} {t("days", "दिन")}
                  </button>
                </>
              ) : (
                <p>
                  {t(
                    "No trial available for this account.",
                    "इस खाते के लिए परीक्षण उपलब्ध नहीं है।",
                  )}
                </p>
              )}
            </article>
          )}
          <article>
            <h3>{t("Billing profile", "बिलिंग विवरण")}</h3>
            <p>
              {t(
                "For future test invoices only. Use synthetic details in English.",
                "भावी परीक्षण चालानों के लिए अंग्रेज़ी में काल्पनिक जानकारी दें।",
              )}
            </p>
            <form
              key={JSON.stringify(data.profile)}
              onSubmit={submit("service/profile")}
            >
              {[
                ["name", t("Legal name", "नाम"), 70],
                ["address", t("Billing address", "पता"), 150],
                [
                  "state",
                  t(
                    "Place of supply (2-digit state code)",
                    "आपूर्ति राज्य कोड (2 अंक)",
                  ),
                  2,
                ],
                ["gstin", t("GSTIN (optional)", "GSTIN (वैकल्पिक)"), 15],
              ].map(([k, label, max]) => (
                <label key={k}>
                  {label}
                  <input
                    name={k}
                    maxLength={max}
                    defaultValue={data.profile[k]}
                    required={k !== "gstin"}
                  />
                </label>
              ))}
              {save}
            </form>
            {data.profile.name && (
              <small>
                {t("Saved profile", "सहेजा गया विवरण")} · {data.profile.name}
              </small>
            )}
          </article>
          {data.payments.length > 0 && (
            <article>
              <h3>{t("Test refunds", "परीक्षण वापसी")}</h3>
              <p>
                {t(
                  "A full refund request does not cancel automatic renewal.",
                  "पूरी वापसी का अनुरोध नवीनीकरण बंद नहीं करता।",
                )}
              </p>
              {data.payments.map((i) => (
                <div key={i.id}>
                  <p>
                    {i.date.slice(0, 10)} · {inr(i.amount)} · {i.id} {i.status}
                  </p>
                  {!i.status && (
                    <form onSubmit={submit("service/refunds/" + i.id)}>
                      <label>
                        {t("Reason", "कारण")}
                        <input required name="text" maxLength={500} />
                      </label>
                      <button disabled={busy}>
                        {t("Request refund", "वापसी का अनुरोध करें")}
                      </button>
                    </form>
                  )}
                </div>
              ))}
            </article>
          )}
        </>
      )}
    </div>
  );
}
