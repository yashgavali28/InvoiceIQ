-- Read-only examples. Use the generated synthetic database.
SELECT i.invoice_no, t.item_id, t.description AS billed, w.description AS approved,
       c.status, c.delta_paise / 100.0 AS potential_inr
FROM checks c JOIN items t ON t.item_id=c.item_id
JOIN invoices i ON i.invoice_id=t.invoice_id
LEFT JOIN work_lines w ON w.line_id=c.line_id
WHERE c.status <> 'OK' ORDER BY i.invoice_no, t.item_id;

SELECT i.vendor_id, COUNT(*) AS lines, COUNT(c.delta_paise) AS comparable,
       SUM(c.delta_paise) / 100.0 AS signed_inr
FROM invoices i JOIN items t ON i.invoice_id=t.invoice_id
JOIN checks c ON t.item_id=c.item_id
GROUP BY i.vendor_id ORDER BY signed_inr DESC;

SELECT vendor_id, invoice_no, COUNT(*) AS submissions
FROM invoices GROUP BY vendor_id,invoice_no HAVING COUNT(*) > 1;

SELECT status, COUNT(*) AS lines, COUNT(delta_paise) AS comparable,
       SUM(CASE WHEN delta_paise > 0 THEN delta_paise ELSE 0 END) / 100.0 AS positive_inr
FROM checks GROUP BY status ORDER BY lines DESC;
