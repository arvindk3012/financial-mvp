"use client";
import { ImportAdmin } from "./workspace/guide";
import { Change, GrowthAdmin } from "./growth";
import { AIAdmin } from "./intelligence";
import { useState } from "react";
import { api, inr } from "./common";
import { useLanguage } from "./language";

import { usePanel } from "./panel";
import { Operations } from "./operations";
export function Verification({ me }) {
  const t = useLanguage(),
    [sent, set] = useState("");
  if (me.verified || !me.mail) return null;
  return (
    <article>
      <p>
        {t(
          "Verify your email before subscribing. Links expire in 20 minutes.",
          "सदस्यता लेने से पहले अपना ईमेल सत्यापित करें। लिंक 20 मिनट तक मान्य है।",
        )}
      </p>
      <button
        className="ghost"
        onClick={async () => {
          try {
            await api("verification", {});
            set(
              t(
                "Check your email. Allow a minute between requests.",
                "ईमेल देखें। दो अनुरोधों के बीच एक मिनट रुकें।",
              ),
            );
          } catch (e) {
            set(t(e.message, "फिर कोशिश करें।"));
          }
        }}
      >
        {t("Resend verification", "लिंक फिर भेजें")}
      </button>{" "}
      <span role="status">{sent}</span>
    </article>
  );
}
const period = (p, t) =>
  p === "monthly" ? t("month", "माह") : t("year", "वर्ष");
export function Billing({ me }) {
  const t = useLanguage(),
    { data, run, busy, notice } = usePanel("billing"),
    [q, quote] = useState(null);
  const s = data?.subscription;
  const recurring =
    s &&
    [
      "created",
      "active",
      "pending",
      "authenticated",
      "paused",
      "halted",
    ].includes(s.status);
  const available =
    !s ||
    (["cancelled", "expired", "completed", "rejected"].includes(s.status) &&
      (!s.until || Date.parse(s.until) <= Date.now()));
  return (
    <div className="commerce">
      <article>
        <h2>{me.plan}</h2>
        <progress max={me.limit} value={me.used} />
        <p>
          {t(
            me.used + " of " + me.limit + " monthly reports used.",
            me.limit + " में से " + me.used + " मासिक रिपोर्ट उपयोग की गईं।",
          )}{" "}
          {t(
            "Resets monthly in UTC. Downloads and identical reports do not count.",
            "सीमा हर महीने UTC के अनुसार रीसेट होती है। डाउनलोड और समान रिपोर्ट की गिनती नहीं होती।",
          )}
        </p>
        {!me.verified && (
          <p>
            {t(
              "A verified email is required for checkout.",
              "भुगतान के लिए सत्यापित ईमेल आवश्यक है।",
            )}
          </p>
        )}
        {data?.mode === "off" && (
          <p>{t("Checkout is disabled.", "भुगतान बंद है।")}</p>
        )}
        {data?.mode === "test" && (
          <b>
            {t(
              "TEST MODE · No real payments",
              "परीक्षण मोड · वास्तविक भुगतान नहीं",
            )}
          </b>
        )}
        {s && (
          <>
            <p>
              {s.terms.name} · {s.status} · {inr(s.terms.amount)} /{" "}
              {period(s.terms.period, t)}{" "}
              {s.until &&
                t(" · Paid through ", " · भुगतान अवधि ") +
                  new Date(s.until).toLocaleDateString("en-IN")}
            </p>
            <div className="actions">
              {s.checkout && data.mode === s.terms.mode && (
                <a href={s.checkout}>{t("Resume checkout", "भुगतान जारी रखें")}</a>
              )}
              {recurring && (
                <button
                  className="ghost"
                  disabled={busy}
                  onClick={() =>
                    confirm(
                      t(
                        "Stop renewal? Paid access continues through the paid period.",
                        "नवीनीकरण रोकें? भुगतान की अवधि तक सुविधा जारी रहेगी।",
                      ),
                    ) && run(() => api("cancel/" + s.id, {}))
                  }
                >
                  {t("Cancel subscription", "सदस्यता रद्द करें")}
                </button>
              )}
            </div>
          </>
        )}
        <button
          className="ghost"
          disabled={busy}
          onClick={() => location.reload()}
        >
          {t("Refresh status", "स्थिति देखें")}
        </button>
        {notice}
      </article>
      <Change data={data} run={run} busy={busy} />
      {available &&
        data?.plans.map((p) => (
          <article key={p.code}>
            <h3>
              {p.name} · {inr(p.amount)} / {period(p.period, t)}
            </h3>
            <p>
              {p.quota} {t("reports per month", "रिपोर्ट प्रति माह")}
            </p>
            <form
              onChange={() => quote(null)}
              onSubmit={(e) => {
                e.preventDefault();
                const coupon = e.currentTarget.coupon.value;
                quote(null);
                run(async () =>
                  quote(await api("quote", { plan: p.code, coupon })),
                );
              }}
            >
              <label>
                {t("Coupon (optional)", "कूपन (वैकल्पिक)")}
                <input name="coupon" maxLength={32} />
              </label>
              <button disabled={busy}>{t("Review price", "कीमत देखें")}</button>
            </form>
            {q?.code === p.code && (
              <>
                <p>
                  {q.percent}% {t("off each cycle", "हर भुगतान पर छूट")} ·{" "}
                  {inr(q.amount)} / {period(q.period, t)} × {q.cycles}{" "}
                  {t(
                    "automatic payments unless cancelled",
                    "स्वचालित भुगतान, रद्द करने तक",
                  )}
                </p>
                <button
                  disabled={busy || !me.verified || data.mode === "off"}
                  onClick={() =>
                    run(async () => {
                      const row = await api("checkout", {
                        plan: q.code,
                        coupon: q.coupon,
                        quote: q.quote,
                      });
                      location.assign(row.checkout);
                    })
                  }
                >
                  {t("Continue to Razorpay", "Razorpay पर जाएँ")}
                </button>
              </>
            )}
          </article>
        ))}
      <article>
        <h3>{t("Invoices", "चालान")}</h3>
        {data?.invoices.length
          ? data.invoices.map((i) => (
              <p key={i.id}>
                <a href={"/api/invoices/" + i.id}>
                  {i.date.slice(0, 10)} · {inr(i.amount)} · {i.mode} · PDF
                </a>
              </p>
            ))
          : t("No payments yet.", "अभी कोई भुगतान नहीं।")}
      </article>
    </div>
  );
}

function Editor({ coupon, rows, plans, busy, run }) {
  const t = useLanguage(),
    [row, edit] = useState(null);
  function submit(e) {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.currentTarget));
    if (!row && rows.some((r) => r.code === d.code)) {
      alert(
        t("Select the existing code to edit it.", "बदलने के लिए मौजूदा कोड चुनें।"),
      );
      return;
    }
    d.active = !!d.active;
    if (coupon) {
      d.percent = Number(d.percent);
      d.expires = new Date(d.expires + "Z").toISOString();
    } else {
      d.quota = Number(d.quota);
      d.amount = Number(d.amount);
    }
    run(async () => {
      await api(coupon ? "admin/coupons" : "admin/plans", d);
      edit(null);
      e.target.reset();
    });
  }
  return (
    <article>
      <h3>{coupon ? t("Coupons", "कूपन") : t("Plans", "योजनाएँ")}</h3>
      <div className="actions">
        {rows.map((r) => (
          <button key={r.code} className="ghost" onClick={() => edit(r)}>
            {r.code} · {coupon ? r.percent + "%" : inr(r.amount)}{" "}
            {r.active ? "✓" : "—"}
          </button>
        ))}
        <button onClick={() => edit(null)}>+ {t("New", "नया")}</button>
      </div>
      <form key={row?.code || "new"} onSubmit={submit}>
        <label>
          {t("Code", "कोड")}
          <input
            required
            readOnly={!!row}
            defaultValue={row?.code}
            pattern="[A-Z0-9_\-]{2,32}"
            name="code"
          />
        </label>
        {coupon ? (
          <>
            <label>
              {t("Plan", "योजना")}
              <select required name="plan" defaultValue={row?.plan}>
                {plans.map((p) => (
                  <option key={p.code}>{p.code}</option>
                ))}
              </select>
            </label>
            <label>
              {t("Discount %", "छूट %")}
              <input
                type="number"
                name="percent"
                min="1"
                max="90"
                required
                defaultValue={row?.percent}
              />
            </label>
            <label>
              {t("Expires (UTC)", "समाप्ति (UTC)")}
              <input
                required
                type="datetime-local"
                name="expires"
                defaultValue={row?.expires?.slice(0, 16)}
              />
            </label>
          </>
        ) : (
          <>
            <label>
              {t("Name", "नाम")}
              <input required name="name" defaultValue={row?.name} />
            </label>
            <label>
              {t("Price in paise", "कीमत पैसे में")}
              <input
                type="number"
                required
                min="100"
                name="amount"
                defaultValue={row?.amount}
              />
            </label>
            <label>
              {t("Reports per month", "रिपोर्ट प्रति माह")}
              <input
                type="number"
                required
                min="1"
                name="quota"
                defaultValue={row?.quota}
              />
            </label>
            <label>
              {t("Billing cycle", "भुगतान अवधि")}
              <select name="period" defaultValue={row?.period}>
                <option value="monthly">{t("Monthly", "मासिक")}</option>
                <option value="yearly">{t("Yearly", "वार्षिक")}</option>
              </select>
            </label>
          </>
        )}
        <label className="inline">
          <input
            type="checkbox"
            name="active"
            defaultChecked={row?.active ?? true}
          />
          {t("Active", "सक्रिय")}
        </label>
        <button disabled={busy}>{t("Save", "सहेजें")}</button>
      </form>
    </article>
  );
}

export function Admin({ me }) {
  const [section, select] = useState("summary"),
    [q, search] = useState("");
  const t = useLanguage(),
    panel = usePanel("admin"),
    { data, notice, run, busy } = panel;
  if (!data) return notice;
  return (
    <div className="commerce">
      {notice}
      <div className="admin-menu">
        {[
          ["summary", t("Performance", "प्रदर्शन")],
          ["customers", t("Customers", "ग्राहक")],
          ["catalog", t("Plans & coupons", "योजनाएँ और कूपन")],
          ["billing", t("Billing & refunds", "बिलिंग और वापसी")],
          ["support", t("Tickets", "टिकट")],
          ["growth", t("Partners & launch", "पार्टनर और लॉन्च")],
          ["imports", t("Uploads & access", "अपलोड और पहुँच")],
          ["ai", t("AI controls", "एआई नियंत्रण")],
        ].map(([k, label]) => (
          <button
            className="ghost"
            key={k}
            aria-pressed={section === k}
            onClick={() => select(k)}
          >
            {label}
          </button>
        ))}
      </div>
      {["summary", "growth"].includes(section) && (
        <GrowthAdmin me={me} section={section} select={select} />
      )}
      {["summary", "catalog", "billing", "support"].includes(section) && (
        <Operations admin section={section} />
      )}
      {section === "imports" && <ImportAdmin me={me} />}
      {section === "ai" && <AIAdmin />}
      {section === "catalog" && (
        <>
          <p>
            {t(
              "Select a code to edit. Changes apply to future checkouts.",
              "संपादन के लिए कोड चुनें। बदलाव नए भुगतान पर लागू होंगे।",
            )}
          </p>
          <div className="grid">
            <Editor {...panel} rows={data.plans} />
            <Editor {...panel} coupon rows={data.coupons} plans={data.plans} />
          </div>
        </>
      )}
      {section === "customers" && (
        <article>
          <input
            aria-label={t("Find customer", "ग्राहक खोजें")}
            placeholder={t("Business or email", "व्यवसाय या ईमेल")}
            value={q}
            onChange={(e) => search(e.target.value)}
          />
          <h3>
            {t("Customers", "ग्राहक")} · {data.customers.length}
          </h3>
          {data.customers
            .filter((c) =>
              (c.business + " " + c.email)
                .toLowerCase()
                .includes(q.toLowerCase()),
            )
            .map((c) => (
              <div className="split" key={c.id}>
                <p>
                  {c.business} · {c.email} {c.verified ? "✓" : ""}
                </p>
                {me.id !== c.id && (
                  <button
                    className="ghost"
                    disabled={busy}
                    onClick={() =>
                      confirm(c.email + "?") &&
                      run(() =>
                        api(
                          "admin/customers/" +
                            c.id +
                            (c.blocked ? "/restore" : "/block"),
                          {},
                        ),
                      )
                    }
                  >
                    {c.blocked
                      ? t("Restore", "बहाल करें")
                      : t("Suspend", "निलंबित करें")}
                  </button>
                )}
              </div>
            ))}
        </article>
      )}
      {section === "billing" && (
        <>
          <article>
            <h3>{t("Subscriptions", "सदस्यताएँ")}</h3>
            {data.subscriptions.map((s) => (
              <p key={s.id}>
                {s.email} · {s.plan} · {s.status} · {s.remote || s.id}
              </p>
            ))}
          </article>
          <article>
            <h3>
              {t("Gross receipts (live)", "कुल प्राप्ति (लाइव)")} ·{" "}
              {inr(
                data.payments.reduce(
                  (v, p) => v + (p.mode === "live" ? p.amount : 0),
                  0,
                ),
              )}
            </h3>
            {data.payments.map((p) => (
              <p key={p.payment}>
                {p.date.slice(0, 10)} · {p.business} · {p.payment} ·{" "}
                {inr(p.amount)} · {p.mode}
              </p>
            ))}
          </article>
        </>
      )}
    </div>
  );
}
