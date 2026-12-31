"""Optional GST calculation worksheet for test invoices. Prices include tax."""

import os, re
from pydantic import BaseModel, Field
from api.schema import Buyer

GST = r"^[0-9]{2}[A-Z0-9]{13}$"


class Profile(BaseModel):
    name: str = Field(pattern=r"^[ -~]{2,70}$")
    address: str = Field(pattern=r"^[ -~]{5,150}$")
    state: str = Field(pattern=r"^[0-9]{2}$")
    gstin: str = Field(default="", pattern=r"^([0-9]{2}[A-Z0-9]{13})?$")


def snapshot(db, user, gross):
    buyer = db.get(Buyer, user.id)
    seller = os.getenv("GST_SELLER_ID", "")
    address = os.getenv("GST_ADDRESS", "")
    sac = os.getenv("GST_SAC", "")
    rate = os.getenv("GST_RATE_BPS", "")
    if not (
        buyer
        and re.fullmatch(GST, seller)
        and re.fullmatch(r"[ -~]{5,150}", address)
        and re.fullmatch(r"[0-9]{6}", sac)
        and re.fullmatch(r"[0-9]{1,5}", rate)
        and 0 < int(rate) <= 10000
    ):
        return None
    rate = int(rate)
    net = (gross * 10000 + (10000 + rate) // 2) // (10000 + rate)
    tax = gross - net
    local = seller[:2] == buyer.profile["state"]
    return dict(
        buyer=buyer.profile,
        seller=seller,
        address=address,
        sac=sac,
        rate=rate,
        net=net,
        cgst=tax // 2 if local else 0,
        sgst=tax - tax // 2 if local else 0,
        igst=0 if local else tax,
    )


def worksheet(doc, d, invoice, money):
    from textwrap import wrap

    g = d["gst"]
    b = g["buyer"]
    doc.showPage()
    doc.setFont("Helvetica-Bold", 15)
    doc.drawString(40, 710, "GST worksheet / TEST ONLY")
    doc.setFont("Helvetica", 11)
    rows = [
        ("Record", invoice.id),
        ("Date", invoice.issued.date()),
        ("Supplier", d["seller"]),
        ("GSTIN", g["seller"]),
        ("Address", g["address"]),
        ("Recipient", b["name"]),
        ("Address", b["address"]),
        ("GSTIN", b["gstin"] or "Unregistered"),
        ("Place of supply", b["state"]),
        ("Service", d["terms"]["name"]),
        ("SAC", g["sac"]),
        ("Taxable amount", money(g["net"])),
        ("GST rate", str(g["rate"] / 100) + "%"),
        ("CGST", money(g["cgst"])),
        ("SGST", money(g["sgst"])),
        ("IGST", money(g["igst"])),
        ("Total", money(d["terms"]["amount"])),
    ]
    y = 675
    for key, value in rows:
        doc.drawString(40, y, key)
        for line in wrap(str(value).replace("₹", "INR ")[:150], 55):
            doc.drawString(175, y, line)
            y -= 21
    doc.drawString(
        40,
        60,
        "Draft only. Verify registration, place of supply and tax treatment before issuance.",
    )
