"""Local, report-scoped intelligence. Monetary values stay in integer paise."""

from statistics import median
import re
from fastapi import HTTPException
from api import intelligence as engine
from services.inr_report import money

NAMES = {
    "ledger": [("Sales", "बिक्री"), ("Costs", "लागत"), ("Profit", "लाभ")],
    "bank": [("Inflow", "आवक"), ("Outflow", "निकासी"), ("Net movement", "शुद्ध नकदी")],
    "sales": [("Sales", "बिक्री")],
    "expense": [("Expenses", "खर्च")],
}


def analyse(row, month, hi):
    snap = row.snapshot
    months = snap["months"]
    if month not in months:
        raise HTTPException(404, "Month unavailable.")
    names = NAMES[row.kind]
    single = len(names) == 1
    idx = len(names) - 1
    period = months[month]
    prev = months.get(engine.shift(month, -1))
    window = [months.get(engine.shift(month, -n)) for n in range(3)]

    def t(en, hindi):
        return hindi if hi else en

    series = []
    for i, name in enumerate(names):
        estimate = round(sum(m[i] for m in window) / 3) if all(window) else None
        series.append(
            dict(
                label=t(*name),
                amount=period[i],
                delta=period[i] - prev[i] if prev else None,
                estimate=estimate,
            )
        )
    total = series[idx]
    summary = f"{month} · " + " · ".join(
        s["label"] + " " + money(s["amount"]) for s in series
    )
    if total["delta"] is not None:
        summary += (
            t(". Monthly change in ", "। मासिक बदलाव ")
            + total["label"]
            + " "
            + money(total["delta"])
        )
    if single:
        summary += t(
            ". Profit cannot be calculated from one side of a ledger.",
            "। एक ही राशि से लाभ नहीं निकाला जा सकता।",
        )
    if row.kind == "bank":
        summary += t(". Transfers are included.", "। ट्रांसफ़र शामिल हैं।")
    forecast = t(
        "Need three consecutive months for a forecast.",
        "अनुमान के लिए तीन लगातार महीने चाहिए।",
    )
    if total["estimate"] is not None:
        forecast = (
            t(
                "Next month estimate using the last three months' average",
                "पिछले तीन महीनों के औसत से अगले महीने का अनुमान",
            )
            + " · "
            + ", ".join(s["label"] + " " + money(s["estimate"]) for s in series)
        )
    action = ""
    if row.kind != "sales":
        cost = period[0 if single else 1]
        saving = (cost + 10) // 20
        action = t(
            "A 5% cost reduction would free ", "खर्च में 5% कमी से बचत "
        ) + money(saving)
        if row.kind == "ledger":
            action += t(
                " with unchanged sales. Resulting profit ",
                " यदि बिक्री समान रहे। तब लाभ ",
            ) + money(period[2] + saving)
        if row.kind == "bank":
            action += t(
                ". Exclude transfers and essential payments before considering cuts.",
                "। बचत से पहले ट्रांसफ़र और ज़रूरी भुगतान अलग करें।",
            )
    else:
        action = t(
            "A 5% increase in sales would add ", "बिक्री 5% बढ़ने पर अतिरिक्त आय "
        ) + money((period[0] + 10) // 20)
    prior = [months.get(engine.shift(month, -n)) for n in (1, 2, 3)]
    flags = []
    if all(prior):
        for i in range(1 if single else 2):
            baseline = median(m[i] for m in prior)
            if period[i] != baseline and abs(period[i] - baseline) * 4 >= baseline:
                flags.append(
                    series[i]["label"]
                    + " "
                    + money(period[i])
                    + t(
                        " vs prior three-month median ",
                        " बनाम पिछले तीन महीनों की माध्यिका ",
                    )
                    + money(baseline)
                )
    alert = "; ".join(flags) or (
        t(
            "No changes of at least 25% from the previous three-month median.",
            "पिछले तीन महीनों की माध्यिका से 25% बदलाव नहीं।",
        )
        if all(prior)
        else t(
            "Need three earlier months to check for anomalies.",
            "असामान्य बदलाव जाँचने के लिए पिछले तीन महीने चाहिए।",
        )
    )
    ranks = []
    for i in range(1 if single else 2):
        if row.kind == "bank" and i == 0:
            continue
        groups = sorted(
            ((k, v[i]) for k, v in snap["groups"].items() if v[i] > 0),
            key=lambda x: -x[1],
        )
        if groups:
            ranks.append(dict(label=series[i]["label"], items=groups[:5]))
    if row.kind == "ledger":
        losses = sorted(
            ((k, -v[2]) for k, v in snap["groups"].items() if v[2] < 0),
            key=lambda x: -x[1],
        )
        if losses:
            action += (
                t(
                    ". Largest full-report product loss · ",
                    "। पूरी रिपोर्ट में सबसे अधिक उत्पाद घाटा · ",
                )
                + losses[0][0]
                + " "
                + money(losses[0][1])
            )
    return dict(
        summary=summary,
        forecast=forecast,
        action=action,
        alert=alert,
        ranks=ranks,
        series=series,
        # External context excludes category names and free text.
        numeric=dict(
            kind=row.kind,
            month=month,
            metrics=[
                dict(
                    metric=names[i][0],
                    amount=s["amount"],
                    change=s["delta"],
                    next_month_estimate=s["estimate"],
                )
                for i, s in enumerate(series)
            ],
            prior_median=(
                [median(m[i] for m in prior) for i in range(len(names))]
                if all(prior)
                else None
            ),
        ),
    )


def respond(facts, question, hi):
    q = question.lower().strip()
    if not q:
        return "\n".join(facts[k] for k in ("summary", "forecast", "action", "alert"))
    if re.search("forecast|predict|next month|अगला|अनुमान|पूर्वानुमान", q):
        return facts["forecast"]
    if re.search("unusual|anomal|spike|alert|असामान्य", q):
        return facts["alert"]
    if re.search("improve|sav|reduce|cut|optim|5%|increase|बचत|सुधार|कमी", q):
        return facts["action"]
    if re.search("top|largest|category|product|biggest|श्रेणी|उत्पाद|प्रमुख", q):
        lines = [
            r["label"] + " · " + ", ".join(k + " " + money(v) for k, v in r["items"])
            for r in facts["ranks"]
        ]
        if not lines:
            return (
                "समूह उपलब्ध नहीं।"
                if hi
                else "No positive grouped values in this report."
            )
        return ("पूरी रिपोर्ट\n" if hi else "Full report\n") + "\n".join(lines)
    if re.search(
        "profit|sales|expense|cost|cash|summary|trend|revenue|change|report|income|net|लाभ|आय|बिक्री|खर्च|नकदी|सारांश",
        q,
    ):
        return facts["summary"]
    return (
        "सारांश, अनुमान, प्रमुख समूह, बचत या असामान्य बदलाव पूछें।"
        if hi
        else "Local topics include summary, forecast, top groups, savings and anomalies."
    )
