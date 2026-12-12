# Reconciliation policy

Use `2025-03-15` as the report date. Treat all money as USD. Parse decimal money exactly, then round half up to two decimal places.

## Expected order amount

For each order, sum `quantity * unit_price` from `order_items.csv`. Apply the order's `discount_pct` to that subtotal. Add `shipping_fee`. Apply `tax_pct` to the discounted subtotal plus shipping. Round only the final amount to cents.

`expected_total = round(((subtotal * (1 - discount_pct)) + shipping_fee) * (1 + tax_pct), 2)`.

`paid_total` is the sum of `captured` payment amounts. `refund_total` is the sum of `refunded` payment amounts. Ignore `authorized` amounts when calculating paid_total. A payment is a duplicate capture when an order has more than one `captured` payment.

## Delivery status and issues

Use the shipment row joined by `order_id`.

- `on_time`: delivered on or before promised_date.
- `late`: delivered after promised_date. `late_days` is the calendar-day difference.
- `lost`: shipment status is `lost`.
- `in_transit`: shipment status is `in_transit` and delivered_at is blank.
- `label_created`: shipment status is `label_created` and delivered_at is blank.
- `cancelled`: shipment status is `cancelled`.

Issue codes, in alphabetical order within each order:

- `cancelled_order`: delivery status is cancelled.
- `duplicate_capture`: more than one captured payment.
- `late_delivery`: delivery status is late.
- `lost_shipment`: delivery status is lost.
- `partial_refund`: refund_total is greater than zero and less than expected_total.
- `payment_mismatch`: paid_total differs from expected_total by at least $0.01.
- `payment_not_captured`: order is not cancelled and paid_total is zero.
- `support_escalation`: any support ticket for the order has priority `urgent`.
- `undelivered`: delivery status is in_transit or label_created.

Priority is `high` if the order has `support_escalation`, `lost_shipment`, or `duplicate_capture`. Priority is `medium` if it has any other issue. Clean and cancelled-only orders are `low`.

## Recommendations

For every non-clean order, include one recommendation object with the order_id and the sorted unique action codes below. Do not include recommendations for a clean order.

`cancelled_order` → `close_cancellation`

`duplicate_capture` → `refund_duplicate_charge`

`late_delivery` → `contact_customer`

`lost_shipment` → `replace_or_refund`

`partial_refund` → `confirm_refund_balance`

`payment_mismatch` → `reconcile_payment`

`payment_not_captured` → `capture_or_void_authorization`

`support_escalation` → `escalate_ticket`

`undelivered` → `trace_shipment`
