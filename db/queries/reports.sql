-- Reprt 1: All pending publishers orders (oldest first)
SELECT Publisher_order_id, isbn, quantity, ordered_at
FROM PublisherOrders
Where STATUS = 'Pending'
ORDER BY ordered_at ASC, publisher_order_id ASC;

--Report 2: Total times a specific book has been ordered
SELECT COUNT(*) AS times_ordered
FROM PublisherOrders
WHERE isbn = ?;

-- query: sales
SELECT COALESCE(SUM(CAST(i.quantity AS BIGINT)), 0) AS total_books_sold,
       COALESCE(SUM(i.quantity * i.unit_price), 0) AS total_sales
FROM dbo.CustomerOrders AS o INNER JOIN dbo.CustomerOrderItems AS i ON o.order_id = i.order_id
WHERE o.ordered_at >= @start_date AND o.ordered_at < DATEADD(DAY, 1, @end_date);

-- query: top_customers
SELECT TOP 5 u.user_id AS customer_id, u.first_name, u.last_name,
       SUM(i.quantity * i.unit_price) AS total_spent
FROM dbo.Users AS u INNER JOIN dbo.CustomerOrders AS o ON u.user_id = o.customer_id
INNER JOIN dbo.CustomerOrderItems AS i ON o.order_id = i.order_id
WHERE o.ordered_at >= DATEADD(MONTH, -3, SYSDATETIME())
  AND o.ordered_at <= SYSDATETIME()
GROUP BY u.user_id, u.first_name, u.last_name
ORDER BY total_spent DESC, u.user_id;
