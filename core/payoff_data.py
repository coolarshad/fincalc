"""
Credit card payoff tables for /finance/credit-card-payoff-table/.

Every figure uses the same month-by-month method as the credit card calculator
(calculators/static/js/calculator-engine.js, credit_card): each month interest
of APR / 12 is added to the balance, then the payment is subtracted. No new
purchases, fees or rate changes. Tests check these numbers against the JS engine.
"""
import csv
import io
from functools import lru_cache

BALANCES = [1000, 2500, 5000, 10000, 15000]
APRS = [18, 22, 26]
PAYMENTS = [100, 200, 300, 500]
TARGET_MONTHS = [12, 24, 36, 60]
FOCUS_APR = 22  # APR used for the minimum-payment and debt-free tables

PAYOFF_CAP = 360      # same cap as the calculator (30 years)
MINIMUM_CAP = 1200    # minimum-payment plans can run for decades

# Illustrative minimum payment: interest + 1% of the balance, at least $25.
# Issuers' formulas differ; this is a common structure, not any one card's rule.
MIN_PERCENT = 0.01
MIN_FLOOR = 25


def fixed_payment_payoff(balance, apr, payment):
    """(months, total_interest) at a fixed payment, or None if it never pays off."""
    r = apr / 100 / 12
    bal = balance
    if payment <= bal * r:
        return None
    months = 0
    interest_total = 0.0
    while bal > 0 and months < PAYOFF_CAP:
        interest = bal * r
        interest_total += interest
        bal = bal + interest - payment
        months += 1
    if bal > 0:
        return None
    return months, interest_total


def first_minimum_payment(balance, apr):
    r = apr / 100 / 12
    return max(balance * r + balance * MIN_PERCENT, MIN_FLOOR)


def minimum_payment_payoff(balance, apr):
    """(months, total_interest) paying only the (shrinking) minimum each month."""
    r = apr / 100 / 12
    bal = balance
    months = 0
    interest_total = 0.0
    while bal > 0.005 and months < MINIMUM_CAP:
        interest = bal * r
        payment = min(max(interest + bal * MIN_PERCENT, MIN_FLOOR), bal + interest)
        interest_total += interest
        bal = bal + interest - payment
        months += 1
    return months, interest_total


def payment_to_clear(balance, apr, months):
    """(monthly_payment, total_interest) to clear the balance in `months`."""
    r = apr / 100 / 12
    payment = balance * r / (1 - (1 + r) ** -months)
    return payment, payment * months - balance


def fmt_money(value):
    return f"${value:,.0f}"


def fmt_months(months):
    years, rem = divmod(months, 12)
    if years == 0:
        return f"{months} mo"
    return f"{months} mo ({years} yr {rem} mo)" if rem else f"{months} mo ({years} yr)"


@lru_cache(maxsize=1)
def build_tables():
    """All tables plus headline findings, as plain data for the template and CSV."""
    fixed = []
    for apr in APRS:
        rows = []
        for balance in BALANCES:
            cells = []
            for payment in PAYMENTS:
                result = fixed_payment_payoff(balance, apr, payment)
                cells.append({
                    "payment": payment,
                    "months": result[0] if result else None,
                    "interest": result[1] if result else None,
                    "label": f"{fmt_months(result[0])}, {fmt_money(result[1])} interest" if result else "Never pays off",
                })
            rows.append({"balance": balance, "cells": cells})
        fixed.append({"apr": apr, "rows": rows})

    minimum = []
    for balance in BALANCES:
        first_min = first_minimum_payment(balance, FOCUS_APR)
        min_months, min_interest = minimum_payment_payoff(balance, FOCUS_APR)
        fixed_months, fixed_interest = fixed_payment_payoff(balance, FOCUS_APR, first_min)
        minimum.append({
            "balance": balance,
            "first_payment": first_min,
            "min_months": min_months,
            "min_interest": min_interest,
            "fixed_months": fixed_months,
            "fixed_interest": fixed_interest,
            "saved": min_interest - fixed_interest,
        })

    debt_free = []
    for balance in BALANCES:
        cells = []
        for months in TARGET_MONTHS:
            payment, interest = payment_to_clear(balance, FOCUS_APR, months)
            cells.append({"months": months, "payment": payment, "interest": interest})
        debt_free.append({"balance": balance, "cells": cells})

    # Headline findings for the $5,000 balance at the focus APR
    five_k = next(m for m in minimum if m["balance"] == 5000)
    by_payment = {c["payment"]: c for c in next(
        t for t in fixed if t["apr"] == FOCUS_APR)["rows"][BALANCES.index(5000)]["cells"]}
    findings = {
        "balance": 5000,
        "apr": FOCUS_APR,
        "min_months": five_k["min_months"],
        "min_interest": five_k["min_interest"],
        "first_payment": five_k["first_payment"],
        "fixed_months": five_k["fixed_months"],
        "fixed_interest": five_k["fixed_interest"],
        "saved": five_k["saved"],
        "p200": by_payment[200],
        "p500": by_payment[500],
        "p100": by_payment[100],
    }
    return {
        "fixed": fixed, "minimum": minimum, "debt_free": debt_free, "findings": findings,
        "balances": BALANCES, "aprs": APRS, "payments": PAYMENTS, "targets": TARGET_MONTHS,
        "focus_apr": FOCUS_APR, "min_percent": int(MIN_PERCENT * 100), "min_floor": MIN_FLOOR,
    }


def tables_csv():
    """Every figure on the page as CSV, for people who want to reuse the data."""
    data = build_tables()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["table", "apr_percent", "starting_balance_usd", "monthly_payment_usd",
                "target_months", "months_to_pay_off", "total_interest_usd", "note"])
    for t in data["fixed"]:
        for row in t["rows"]:
            for c in row["cells"]:
                w.writerow(["fixed_payment", t["apr"], row["balance"], c["payment"], "",
                            c["months"] or "", f"{c['interest']:.2f}" if c["interest"] is not None else "",
                            "" if c["months"] else "payment does not cover interest or exceeds 30 years"])
    for m in data["minimum"]:
        w.writerow(["minimum_payment_only", data["focus_apr"], m["balance"], f"{m['first_payment']:.2f}", "",
                    m["min_months"], f"{m['min_interest']:.2f}",
                    f"interest + {data['min_percent']}% of balance, min ${data['min_floor']}"])
        w.writerow(["fixed_at_first_minimum", data["focus_apr"], m["balance"], f"{m['first_payment']:.2f}", "",
                    m["fixed_months"], f"{m['fixed_interest']:.2f}", "first minimum payment kept fixed"])
    for row in data["debt_free"]:
        for c in row["cells"]:
            w.writerow(["payment_to_be_debt_free", data["focus_apr"], row["balance"], f"{c['payment']:.2f}",
                        c["months"], c["months"], f"{c['interest']:.2f}", ""])
    return out.getvalue()
