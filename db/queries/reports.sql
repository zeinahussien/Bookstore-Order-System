-- Reprt 1: All pending publishers orders (oldest first)
SELECT Publisher_order_id, isbn, quantity, ordered_at
FROM PublisherOrders
Where STATUS = 'Pending'
ORDER BY ordered_at ASC, publisher_order_id ASC;

--Report 2: Total times a specific book has been ordered
SELECT COUNT(*) AS times_ordered
FROM PublisherOrders
WHERE isbn = ?;
