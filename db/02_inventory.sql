USE Bookstore_Order_System;


GO
CREATE OR ALTER TRIGGER trg_books_preventNegativeStock
    ON Books
    INSTEAD OF UPDATE
    AS BEGIN
           SET NOCOUNT ON;
           IF EXISTS (SELECT 1
                      FROM   inserted
                      WHERE  stock_quantity < 0)
               BEGIN
                   IF @@TRANCOUNT > 0
                       ROLLBACK;
                   THROW 50001, 'Quantity of books in the stock can''t be negative', 1;
               END
           UPDATE b
           SET    b.title             = i.title,
                  b.publisher_id      = i.publisher_id,
                  b.publication_year  = i.publication_year,
                  b.selling_price     = i.selling_price,
                  b.category          = i.category,
                  b.stock_quantity    = i.stock_quantity,
                  b.reorder_threshold = i.reorder_threshold
           FROM   Books AS b
                  INNER JOIN
                  inserted AS i
                  ON b.isbn = i.isbn;
       END


GO
CREATE OR ALTER TRIGGER trg_books_AutoRestock
    ON Books
    AFTER UPDATE
    AS BEGIN
           SET NOCOUNT ON;
           DECLARE @RestockQty AS INT = 10;
           INSERT INTO PublisherOrders (
               isbn,
               publisher_id,
               quantity
           )
           SELECT i.isbn,
                  i.publisher_id,
                  @RestockQty
           FROM   inserted AS i
                  INNER JOIN
                  deleted AS d
                  ON i.isbn = d.isbn
           WHERE  d.stock_quantity >= d.reorder_threshold
                  AND i.stock_quantity < i.reorder_threshold;
       END


GO
CREATE OR ALTER TRIGGER trg_PublisherOrders_ConfirmDelivery
    ON PublisherOrders
    AFTER UPDATE
    AS BEGIN
           SET NOCOUNT ON;
           IF UPDATE (Status)
              AND EXISTS (SELECT 1
                          FROM   deleted
                          WHERE  status = 'Confirmed')
               BEGIN
                   IF @@TRANCOUNT > 0
                       ROLLBACK;
                   THROW 50002, 'Confirmed orders can''t be modified or confirmed again.', 1;
               END
           UPDATE b
           SET    b.stock_quantity = b.stock_quantity + totals.total_qty
           FROM   Books AS b
                  INNER JOIN
                  (SELECT   i.isbn,
                            SUM(i.quantity) AS total_qty
                   FROM     inserted AS i
                            INNER JOIN
                            deleted AS d
                            ON i.publisher_order_id = d.publisher_order_id
                   WHERE    d.status = 'Pending'
                            AND i.status = 'Confirmed'
                   GROUP BY i.isbn) AS totals
                  ON b.isbn = totals.isbn;
           UPDATE P
           SET    p.confirmed_at = SYSDATETIME()
           FROM   PublisherOrders AS p
                  INNER JOIN
                  inserted AS i
                  ON p.publisher_order_id = i.publisher_order_id
                  INNER JOIN
                  deleted AS d
                  ON i.publisher_order_id = d.publisher_order_id
           WHERE  d.status = 'Pending'
                  AND i.status = 'Confirmed';
       END