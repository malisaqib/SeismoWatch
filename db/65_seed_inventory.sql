-- needs: Product
-- Sample stock for each approved organization and active catalogue product.
-- Product IDs are selected from the catalogue rather than assumed.

INSERT INTO OrgInventory (org_id, product_id, quantity_available, last_updated)
SELECT
    o.org_id,
    p.product_id,
    100 + (o.org_id * 25) + (p.product_id * 5),
    '2026-09-10 09:30:00'
FROM Organization o
JOIN Product p ON p.is_active = TRUE
WHERE o.approval_status = 'Approved';
