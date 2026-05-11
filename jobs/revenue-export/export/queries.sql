-- Queries for the month-end revenue export.
-- These read billing-api's tables directly (faster than paging the API for
-- tens of thousands of invoices). Keep in sync with services/billing-api/app/models.py.

-- name: paid_invoices
-- Invoices paid in the period, with the PayRail charge that paid them.
SELECT
    i.id                 AS invoice_id,
    i.number             AS invoice_number,
    i.customer_id,
    c.name               AS customer_name,
    c.reseller_id,
    i.currency,
    i.subtotal_cents,
    i.discount_cents,
    i.credit_applied_cents,
    i.tax_cents,
    i.total_cents,
    i.period_start,
    i.period_end,
    i.service_interval,
    i.paid_at,
    p.payrail_v1_charge_id,
    p.payrail_v1_status,
    p.amount_cents       AS paid_cents,
    p.refunded_cents
FROM invoices i
JOIN customers c ON c.id = i.customer_id
JOIN payments p ON p.invoice_id = i.id AND p.status IN ('succeeded', 'refunded')
WHERE i.status = 'paid'
  AND i.paid_at >= %(period_start)s
  AND i.paid_at <  %(period_end)s
ORDER BY i.paid_at;

-- name: annual_invoices_in_service
-- Annual invoices paid earlier whose service period overlaps this month.
-- Needed for deferred revenue recognition.
SELECT
    i.id                 AS invoice_id,
    i.number             AS invoice_number,
    i.customer_id,
    i.currency,
    i.subtotal_cents,
    i.discount_cents,
    i.total_cents,
    i.tax_cents,
    i.period_start,
    i.period_end,
    p.payrail_v1_charge_id
FROM invoices i
JOIN payments p ON p.invoice_id = i.id AND p.status = 'succeeded'
WHERE i.status = 'paid'
  AND i.service_interval = 'year'
  AND i.period_start < %(period_end)s
  AND i.period_end   > %(period_start)s;

-- name: proration_lines
-- Prorated lines are reported separately so Finance can reconcile upgrades.
SELECT
    l.invoice_id,
    l.description,
    l.amount_cents,
    l.kind
FROM invoice_lines l
JOIN invoices i ON i.id = l.invoice_id
WHERE l.proration = TRUE
  AND i.paid_at >= %(period_start)s
  AND i.paid_at <  %(period_end)s;

-- name: credit_notes
SELECT
    n.invoice_id,
    i.number             AS invoice_number,
    n.amount_cents,
    n.reason,
    n.created_at
FROM credit_notes n
JOIN invoices i ON i.id = n.invoice_id
WHERE n.created_at >= %(period_start)s
  AND n.created_at <  %(period_end)s;

-- name: uncollectible
SELECT
    i.id                 AS invoice_id,
    i.number             AS invoice_number,
    i.total_cents,
    i.currency
FROM invoices i
WHERE i.status = 'uncollectible'
  AND i.due_at >= %(period_start)s
  AND i.due_at <  %(period_end)s;
