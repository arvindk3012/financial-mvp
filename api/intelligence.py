"""Local models and auditable projections. Currency stays in integer paise."""

from collections import Counter
from math import sqrt
from statistics import median
import re
import pandas as pd
from fastapi import HTTPException
from pydantic import BaseModel, Field
from services.bank import forecast
from services.inr_report import money


def vector(text):
    return Counter(re.findall(r"[a-z0-9]+|[\u0900-\u097f]+", text.lower()[:512]))


class NearestExample:
    """Cosine nearest neighbour on short labelled examples. Abstain on weak matches."""

    def __init__(self, examples):
        self.samples = [
            (label, vector(phrase))
            for label, terms in examples.items()
            for phrase in terms.split("|")
        ]

    def predict(self, text):
        v = vector(text)
        norm = sum(x * x for x in v.values())
        if not norm:
            return None
        best = {}
        for label, sample in self.samples:
            similarity = sum(n * v[k] for k, n in sample.items()) / sqrt(
                norm * sum(n * n for n in sample.values())
            )
            best[label] = max(best.get(label, 0), similarity)
        score = max(best.values())
        winners = [k for k, x in best.items() if x == score]
        return winners[0] if score >= 0.3 and len(winners) == 1 else None


expenses = NearestExample(
    {
        "Healthcare": "hospital|pharmacy|medical store|clinic|दवा|अस्पताल",
        "Food": "groceries|supermarket|cafe|bakery|food delivery|किराना",
        "Transport": "diesel|parking|railway|taxi|fastag|टैक्सी",
        "Utilities": "internet bill|mobile bill|gas bill|बिजली",
        "Education": "tuition|school fees|college|स्कूल",
        "Insurance": "insurance|premium insurance|बीमा",
        "Subscriptions": "netflix|spotify|subscription|saas",
        "Shopping": "amazon|flipkart|myntra",
    }
)


def classify(data, descriptions):
    totals = Counter()
    for category, debit, description in zip(data.Category, data.Debit, descriptions):
        if debit:
            label = (
                (expenses.predict(str(description)) or "Other")
                if category == "Other"
                else category
            )
            totals[label] += int(debit)
    return dict(totals)


def shift(month, n):
    return str(pd.Period(month, freq="M") + n)


def insights(row, month=None, balance=0):
    if row.kind in ("sales", "expense"):
        raise HTTPException(
            422,
            "Profit and net cash insights require a complete ledger or bank statement.",
        )
    snap = row.snapshot
    bank = row.kind == "bank"
    months = snap["months"]
    month = month or max(months)
    if month not in months:
        raise HTTPException(404, "Month unavailable.")
    incoming, outgoing, net = months[month][:3]
    recent = []
    for n in range(12):
        key = shift(month, -n)
        if key not in months:
            break
        recent.append(key)
    positive = sum(months[k][2] >= 0 for k in recent)
    score = (
        None
        if not incoming
        else round(
            50 * positive / len(recent) + 50 * min(1, max(0, net / incoming) / 0.2)
        )
    )
    flags = []
    for k in reversed(recent):
        previous = [shift(k, -i) for i in (1, 2, 3)]
        if all(p in months for p in previous):
            baseline = median(months[p][1] for p in previous)
            actual = months[k][1]
            if actual > baseline and actual * 4 >= baseline * 5:
                flags.append(dict(month=k, baseline=baseline, actual=actual))
    projections = {}
    if len(recent) >= 3:
        projections = forecast(
            {k: months[k][2] for k in recent[:3]}, balance if bank else 0
        )
    groups = snap["groups"]
    if bank:
        costs = snap.get(
            "expense_estimates", {name: v[1] for name, v in groups.items() if v[1]}
        )
    else:
        costs = {name: v[1] for name, v in groups.items() if v[1]}
    # Product totals are whole-file aggregates, never attribute them to a single month.
    losses = sorted(
        [(name, -v[2]) for name, v in groups.items() if not bank and v[2] < 0],
        key=lambda x: -x[1],
    )
    ranked = sorted(costs.items(), key=lambda p: -p[1])
    return dict(
        month=month,
        bank=bank,
        incoming=incoming,
        outgoing=outgoing,
        net=net,
        score=score,
        consecutive=len(recent),
        flags=flags,
        projections=projections,
        breakdown=ranked[:12],
        losses=losses[:3],
        remaining=sum(v for _, v in ranked[12:]),
        previous=months.get(shift(month, -1), [0, 0, None])[2],
        reduction=(outgoing + 10) // 20,
        loss=max(0, -net),
    )


intents = NearestExample(
    {
        "trend": "forecast|future|next month|cash flow|पूर्वानुमान|अगला महीना",
        "score": "score|health|स्कोर|स्वास्थ्य",
        "cost": "cost|costs|expenses|spending|category|खर्च|लागत",
        "flag": "anomaly|anomalies|unusual|spike|alerts|असामान्य",
        "improve": "improve profit|increase profit|reduce costs|improve|save|savings|reduce|बचत|सुधार",
        "summary": "profit|loss|summary|sales|income|report|लाभ|सारांश|बिक्री",
    }
)


def explain(d, question, hi):
    def t(en, hindi):
        return hindi if hi else en

    label = t("Net cash movement", "शुद्ध नकदी") if d["bank"] else t("Profit", "लाभ")
    amount = money(d["net"])
    change = d["previous"]
    summary = f"{d['month']} · {label} {amount}."
    if change is not None:
        summary += (
            t(" Change from prior month ", " पिछले महीने से बदलाव ")
            + money(d["net"] - change)
            + "."
        )
    target = money(d["reduction"])
    saving = t(
        f"Review costs of {money(d['outgoing'])}. A 5% cut would free {target} if receipts stay unchanged.",
        f"{money(d['outgoing'])} खर्च की समीक्षा करें। आय समान रहे तो 5% कमी से {target} बचेंगे।",
    )
    if d["loss"]:
        saving += (
            t(" Gap to break even ", " घाटा भरने के लिए ") + money(d["loss"]) + "."
        )
    if d["losses"]:
        name, gap = d["losses"][0]
        saving += t(
            f" Across the full ledger, review pricing or unit costs for {name}. Its break-even gap is {money(gap)}.",
            f" पूरी बही में {name} की कीमत और इकाई लागत जाँचें। घाटा {money(gap)} है।",
        )
    if d["bank"]:
        saving += t(
            " Check transfers and required payments first.",
            " पहले ट्रांसफ़र और अनिवार्य भुगतान जाँचें।",
        )
    projection = next(iter(d["projections"].items()), None)
    trend = (
        (
            t("Next period at the three-month average", "तीन महीने के औसत पर अगली अवधि")
            + f" · {projection[0]} · "
            + money(projection[1])
        )
        if projection
        else t("Three consecutive months required.", "तीन लगातार महीने चाहिए।")
    )
    score = (
        t("Report score", "रिपोर्ट स्कोर")
        + " · "
        + (
            str(d["score"]) + "/100"
            if d["score"] is not None
            else t("Unavailable without inflow", "आय बिना उपलब्ध नहीं")
        )
    )
    flags = (
        t("Flagged periods", "चिह्नित अवधि")
        + " · "
        + (", ".join(x["month"] for x in d["flags"]) or t("None detected", "कोई नहीं"))
    )
    cost = (
        t("Largest cost across this whole file", "पूरी फ़ाइल में सबसे अधिक लागत")
        + " · "
        + (
            d["breakdown"][0][0] + " " + money(d["breakdown"][0][1])
            if d["breakdown"]
            else "—"
        )
    )
    if not question:
        return " ".join([summary, score + ".", saving, trend + ".", flags + "."])
    intent = intents.predict(question)
    return {
        "summary": summary,
        "score": score,
        "cost": cost,
        "flag": flags,
        "improve": saving,
        "trend": trend,
    }.get(
        intent,
        t(
            "Ask about profit, costs, score, anomalies, savings or forecast.",
            "लाभ, खर्च, स्कोर, असामान्य खर्च, बचत या पूर्वानुमान पूछें।",
        ),
    )


class Loan(BaseModel):
    principal: int = Field(strict=True, gt=0, le=10**12)
    rate_bps: int = Field(strict=True, ge=0, le=10000)
    emi: int = Field(strict=True, gt=0, le=10**12)
    target: int | None = Field(default=None, strict=True, ge=1, le=600)
    extra: int = Field(strict=True, ge=0, le=10**12)


def payoff(loan):
    def simulate(payment):
        due = loan.principal
        interest = 0
        for month in range(1, 601):
            charge = (due * loan.rate_bps + 60000) // 120000
            if charge >= payment:
                break
            interest += charge
            due += charge - payment
            if due <= 0:
                return dict(months=month, interest=interest)
        raise HTTPException(422, "EMI must repay the loan within 600 months.")

    base = simulate(loan.emi)
    faster = simulate(loan.emi + loan.extra)
    result = dict(base=base, faster=faster, saved=base["interest"] - faster["interest"])
    if loan.target:
        # Payment is monotonic in payoff time. Use the same rounding as the schedule.
        low = loan.emi
        high = max(
            low, loan.principal + (loan.principal * loan.rate_bps + 60000) // 120000
        )
        while low < high:
            middle = (low + high) // 2
            if simulate(middle)["months"] <= loan.target:
                high = middle
            else:
                low = middle + 1
        result["minimum_extra"] = low - loan.emi
    return result
