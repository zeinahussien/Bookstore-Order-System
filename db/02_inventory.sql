USE Bookstore_Order_System;


GO
CREATE TRIGGER trg_books_preventNegativeStock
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