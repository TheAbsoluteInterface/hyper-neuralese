# Calendar billing

`billing.charge(monthly_cents, start, stop)` takes an integer monthly rate in
cents (including negative credits), a start date and an exclusive stop date.
Both dates are `datetime.date` values. Reject reversed intervals with ValueError;
empty intervals cost zero. Rates have no upper bound.

For each calendar month, multiply the rate by active days divided by the actual
number of days that month. Add those exact fractions, then round the invoice
once to the nearest cent, breaking ties away from zero. Return an integer.

`billing.periods(start, stop)` yields `(first_active_date, active_days,
days_in_month)` for each nonempty month, in order, with the same interval rules.
Even the final month of year 9999 is supported. No external dependencies.

Run `python -m unittest discover -s tests` at the project root.
