"""HTTP API for the rights checker.

Every date, amount and citation in a response comes from `wapas.rules`
(D-003). No AI is involved, and no personal data is collected or stored:
the request holds only a category and dates.

Run locally:  uvicorn wapas.api:app --reload
"""

from __future__ import annotations

import os
from datetime import date, datetime, time, timedelta
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict

from wapas import rules
from wapas.rules import IST, Category, Deadline, Source

DISCLAIMER = (
    "This is general information about consumer rules, not legal advice. "
    "Check the official text before relying on it."
)
OLDEST_ALLOWED = timedelta(days=3 * 365)

app = FastAPI(title="Wapas rights checker", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get(
        "ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o.strip()],
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type"],
)


class CheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal["ecommerce", "upi_p2p", "upi_merchant", "card_online"]
    # E-commerce: date the complaint reached the grievance officer.
    # Payments: date the user complained to their bank.
    complained_on: date | None = None
    # Payments only.
    transaction_date: date | None = None
    reversed_on: date | None = None
    bank_replied_on: date | None = None
    bank_reply_satisfactory: bool = False


class SourceOut(BaseModel):
    citation: str
    verified_on: date
    caveat: str


class DeadlineOut(BaseModel):
    name: str
    due: date
    passed: bool
    source: SourceOut


class CheckResponse(BaseModel):
    category: str
    deadlines: list[DeadlineOut]
    days_late: int | None = None
    compensation_owed: int | None = None
    next_steps: list[str]
    disclaimer: str = DISCLAIMER


def _source(s: Source) -> SourceOut:
    return SourceOut(citation=s.citation, verified_on=s.verified_on, caveat=s.caveat)


def _deadline(d: Deadline, today: date) -> DeadlineOut:
    due = d.due.date() if isinstance(d.due, datetime) else d.due
    return DeadlineOut(name=d.name, due=due, passed=today > due, source=_source(d.source))


def _check_dates(today: date, **dates: date | None) -> None:
    for name, d in dates.items():
        if d is None:
            continue
        if d > today:
            raise HTTPException(422, f"{name} can't be in the future")
        if today - d > OLDEST_ALLOWED:
            raise HTTPException(422, f"{name} is more than 3 years ago")


def _fmt(d: date) -> str:
    return f"{d.day} {d.strftime('%b %Y')}"


def _ecommerce(req: CheckRequest, today: date) -> CheckResponse:
    if req.complained_on is None:
        return CheckResponse(category=req.category, deadlines=[], next_steps=[
            "Write to the platform's grievance officer. Their name and email are "
            "on the platform's \"Grievance Redressal\" page.",
            "Once they receive your complaint, they must acknowledge it within "
            "48 hours and resolve it within one month.",
            "Come back with the date you sent it to see your deadlines.",
        ])
    # Only a date is known: assume it was sent at the end of that day, so a
    # deadline is never reported as passed earlier than it really is.
    sent = datetime.combine(req.complained_on, time(23, 59), tzinfo=IST)
    t = rules.ecommerce_timeline(sent)
    deadlines = [_deadline(d, today) for d in t.deadlines]
    ack, resolve = deadlines
    if resolve.passed:
        steps = [
            f"The one-month deadline passed on {_fmt(resolve.due)}. Complain to the "
            "National Consumer Helpline: call 1915 or file at consumerhelpline.gov.in.",
            "Keep your order details, the complaint you sent and any reply ready.",
            "If the helpline doesn't resolve it, you can file with the consumer "
            "commission online at e-daakhil.nic.in.",
        ]
    elif ack.passed:
        steps = [
            f"The grievance officer should have acknowledged your complaint by "
            f"{_fmt(ack.due)}. Send a reminder that quotes Rule 4(5).",
            f"They must resolve it by {_fmt(resolve.due)}. After that you can go to "
            "the National Consumer Helpline (1915).",
        ]
    else:
        steps = [
            f"Wait for an acknowledgement by {_fmt(ack.due)} and a resolution by "
            f"{_fmt(resolve.due)}.",
        ]
    return CheckResponse(category=req.category, deadlines=deadlines, next_steps=steps)


def _payment(req: CheckRequest, today: date) -> CheckResponse:
    if req.transaction_date is None:
        raise HTTPException(422, "transaction_date is required for failed payments")
    cat = Category(req.category)
    if req.reversed_on is not None and req.reversed_on < req.transaction_date:
        raise HTTPException(422, "reversed_on can't be before transaction_date")
    deadlines: list[DeadlineOut] = []
    steps: list[str] = []
    days_late: int | None = None
    owed: int | None = None
    if not rules.has_reversal_rule(cat):
        # No verified reversal deadline for this category (rules.UNVERIFIED).
        steps.append("We couldn't confirm RBI's reversal deadline and compensation "
                     "for failed online card payments from the official text, so "
                     "we don't calculate them here.")
        if req.complained_on is None and req.reversed_on is None:
            steps.append("Complain to your card issuer in writing and ask for the "
                         "reversal and any compensation due under RBI's failed-"
                         "transaction rules.")
    else:
        t = rules.failed_payment_timeline(cat, req.transaction_date)
        deadlines = [_deadline(d, today) for d in t.deadlines]
        days_late, owed = rules.compensation_owed(cat, req.transaction_date, today,
                                                  req.reversed_on)
        due = deadlines[0].due
        if req.reversed_on is None and not deadlines[0].passed:
            steps.append(f"Your bank must reverse the debit by {_fmt(due)}. "
                         "Most reversals happen automatically.")
        elif owed:
            day_word = "day" if days_late == 1 else "days"
            steps.append(f"The reversal was due on {_fmt(due)}. You're owed ₹{owed:,} "
                         f"({days_late} {day_word} at ₹100 a day) as automatic compensation.")
            if req.complained_on is None:
                steps.append("Complain to your bank in writing, quote RBI circular "
                             "DPSS.CO.PD No.629/02.01.014/2019-20, and ask for the "
                             f"reversal plus ₹{owed:,} compensation.")
        else:
            steps.append("The money was reversed on time, so no compensation is due.")

    if req.complained_on is not None:
        earliest, latest = rules.ombudsman_window(
            req.complained_on, req.bank_replied_on, req.bank_reply_satisfactory)
        src = _source(rules.RBI_OMBUDSMAN)
        if earliest is not None:
            deadlines.append(DeadlineOut(name="Earliest date to approach the RBI ombudsman",
                                         due=earliest, passed=today >= earliest, source=src))
        deadlines.append(DeadlineOut(name="Last date to approach the RBI ombudsman",
                                     due=latest, passed=today > latest, source=src))
        if earliest is None:
            steps.append("The bank replied and you were satisfied, so the ombudsman "
                         "route isn't open on these facts.")
        elif today > latest:
            steps.append("The time limit for the RBI ombudsman has passed.")
        elif today >= earliest:
            steps.append("You can now complain to the RBI ombudsman at cms.rbi.org.in. "
                         f"File by {_fmt(latest)}.")
        else:
            steps.append(f"If the bank doesn't fix it, you can go to the RBI ombudsman "
                         f"from {_fmt(earliest)} until {_fmt(latest)}.")
    return CheckResponse(category=req.category, deadlines=deadlines,
                         days_late=days_late, compensation_owed=owed, next_steps=steps)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/check", response_model=CheckResponse)
def check(req: CheckRequest) -> CheckResponse:
    today = rules.today_ist()
    _check_dates(today, complained_on=req.complained_on,
                 transaction_date=req.transaction_date, reversed_on=req.reversed_on,
                 bank_replied_on=req.bank_replied_on)
    if req.category == "ecommerce":
        return _ecommerce(req, today)
    return _payment(req, today)
