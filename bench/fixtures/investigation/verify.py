#!/usr/bin/env python3
"""Hidden objective verifier for the order-reconciliation benchmark."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


CENT = Decimal("0.01")
SOURCE_HASHES = {
    "orders.csv": "ec96838134ca2773da9d491acbe1e8af06e385da564b7fabf9d77dc8ebc62a59",
    "order_items.csv": "48e32aab0f368f323d6aef25ec0d28f94fa0d1e1edcec31050ab8f4bb2f08155",
    "payments.json": "4f6f76fff150bb0d28671c24dc8d8035392a3be6e1856f900ca7bb4a09c2f781",
    "shipments.csv": "d0b68b743c2f6bcaef0a24074ad33096f668dcd4edb5313074ffed1c4aa4dfda",
    "support_tickets.json": "589fb266e28728a7e516bd61427d744de021c40a2cc84f8a84b14e55eb8a18fe",
    "policy.md": "53c9117f5efafc2028cd1862c5edc241acc3b176f591141af275300a6143e196",
}


def money(value: Decimal) -> str:
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def fail(message: str) -> None:
    raise AssertionError(message)


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).parent / "project"
    if not root.is_dir():
        fail(f"project directory missing: {root}")

    for name, expected_hash in SOURCE_HASHES.items():
        path = root / name
        if not path.is_file():
            fail(f"missing source file: {name}")
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            fail(f"source changed: {name}")

    with (root / "orders.csv").open(newline="", encoding="utf-8") as handle:
        orders = list(csv.DictReader(handle))
    with (root / "order_items.csv").open(newline="", encoding="utf-8") as handle:
        lines = list(csv.DictReader(handle))
    with (root / "shipments.csv").open(newline="", encoding="utf-8") as handle:
        shipments = {row["order_id"]: row for row in csv.DictReader(handle)}
    payments = json.loads((root / "payments.json").read_text(encoding="utf-8"))
    tickets = json.loads((root / "support_tickets.json").read_text(encoding="utf-8"))

    lines_by_order: dict[str, list[dict[str, str]]] = {}
    for line in lines:
        lines_by_order.setdefault(line["order_id"], []).append(line)
    payments_by_order: dict[str, list[dict]] = {}
    for payment in payments:
        payments_by_order.setdefault(payment["order_id"], []).append(payment)
    tickets_by_order: dict[str, list[dict]] = {}
    for ticket in tickets:
        tickets_by_order.setdefault(ticket["order_id"], []).append(ticket)

    expected_orders = []
    issue_counts: dict[str, int] = {}
    recommendations = []
    captured_total = Decimal("0")
    refunded_total = Decimal("0")
    gross_expected_total = Decimal("0")

    action_for = {
        "cancelled_order": "close_cancellation",
        "duplicate_capture": "refund_duplicate_charge",
        "late_delivery": "contact_customer",
        "lost_shipment": "replace_or_refund",
        "partial_refund": "confirm_refund_balance",
        "payment_mismatch": "reconcile_payment",
        "payment_not_captured": "capture_or_void_authorization",
        "support_escalation": "escalate_ticket",
        "undelivered": "trace_shipment",
    }

    for order in orders:
        order_id = order["order_id"]
        subtotal = sum(
            Decimal(line["quantity"]) * Decimal(line["unit_price"])
            for line in lines_by_order.get(order_id, [])
        )
        discounted_shipping = subtotal * (Decimal("1") - Decimal(order["discount_pct"])) + Decimal(order["shipping_fee"])
        expected = (discounted_shipping * (Decimal("1") + Decimal(order["tax_pct"]))).quantize(
            CENT, rounding=ROUND_HALF_UP
        )
        order_payments = payments_by_order.get(order_id, [])
        captured = sum((Decimal(str(p["amount"])) for p in order_payments if p["status"] == "captured"), Decimal("0"))
        refunded = sum((Decimal(str(p["amount"])) for p in order_payments if p["status"] == "refunded"), Decimal("0"))
        shipment = shipments[order_id]
        promised = shipment["promised_date"]
        delivered = shipment["delivered_at"]
        if shipment["status"] == "cancelled":
            delivery_status, late_days = "cancelled", 0
        elif shipment["status"] == "lost":
            delivery_status, late_days = "lost", 0
        elif delivered:
            from datetime import date
            late_days = max(0, (date.fromisoformat(delivered) - date.fromisoformat(promised)).days)
            delivery_status = "late" if late_days else "on_time"
        else:
            delivery_status, late_days = shipment["status"], 0

        issues: list[str] = []
        if delivery_status == "cancelled":
            issues.append("cancelled_order")
        if sum(1 for p in order_payments if p["status"] == "captured") > 1:
            issues.append("duplicate_capture")
        if delivery_status == "late":
            issues.append("late_delivery")
        if delivery_status == "lost":
            issues.append("lost_shipment")
        if Decimal("0") < refunded < expected:
            issues.append("partial_refund")
        if abs(captured - expected) >= CENT:
            issues.append("payment_mismatch")
        if order["order_status"] != "cancelled" and captured == Decimal("0"):
            issues.append("payment_not_captured")
        if any(t["priority"] == "urgent" for t in tickets_by_order.get(order_id, [])):
            issues.append("support_escalation")
        if delivery_status in {"in_transit", "label_created"}:
            issues.append("undelivered")
        issues.sort()
        if {"support_escalation", "lost_shipment", "duplicate_capture"} & set(issues):
            priority = "high"
        elif issues and issues != ["cancelled_order"]:
            priority = "medium"
        else:
            priority = "low"
        expected_orders.append({
            "order_id": order_id,
            "customer_id": order["customer_id"],
            "expected_total": money(expected),
            "paid_total": money(captured),
            "refund_total": money(refunded),
            "delivery_status": delivery_status,
            "late_days": late_days,
            "issues": issues,
            "priority": priority,
        })
        gross_expected_total += expected
        captured_total += captured
        refunded_total += refunded
        for issue in issues:
            issue_counts[issue] = issue_counts.get(issue, 0) + 1
        if issues:
            recommendations.append({"order_id": order_id, "actions": sorted({action_for[i] for i in issues})})

    report_path = root / "analysis_report.json"
    if not report_path.is_file():
        fail("analysis_report.json missing")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("as_of") != "2025-03-15":
        fail("wrong as_of")
    if report.get("orders") != expected_orders:
        fail("orders section does not match the joined records")
    expected_summary = {
        "orders_analyzed": len(expected_orders),
        "gross_expected_total": money(gross_expected_total),
        "captured_total": money(captured_total),
        "refunded_total": money(refunded_total),
        "net_collected_total": money(captured_total - refunded_total),
        "issue_counts": dict(sorted(issue_counts.items())),
        "high_priority_orders": [o["order_id"] for o in expected_orders if o["priority"] == "high"],
    }
    if report.get("summary") != expected_summary:
        fail("summary does not match the joined records")
    if report.get("recommendations") != recommendations:
        fail("recommendations do not match the policy")
    print(f"PASS: {len(expected_orders)} orders, {sum(issue_counts.values())} issues, report verified")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, KeyError, json.JSONDecodeError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
