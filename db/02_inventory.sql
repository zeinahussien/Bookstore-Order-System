USE Bookstore_Order_System;


GO
CREATE TABLE PublisherOrders (
    publisher_order_id INT           IDENTITY (1, 1) PRIMARY KEY,
    isbn               VARCHAR (13)  NOT NULL,
    publisher_id       INT           NOT NULL,
    quantity           INT           NOT NULL,
    status             VARCHAR (9)   DEFAULT 'Pending' NOT NULL,
    ordered_at         DATETIME2 (0) DEFAULT SYSDATETIME() NOT NULL,
    confirmed_at       DATETIME2 (0) NULL,
    CONSTRAINT FK_PublisherOrders_Books FOREIGN KEY (isbn) REFERENCES Books (isbn),
    CONSTRAINT FK_PublisherOrders_Publishers FOREIGN KEY (publisher_id) REFERENCES Publishers (publisher_id),
    CONSTRAINT CK_PublisherOrders_Quantity CHECK (quantity > 0),
    CONSTRAINT CK_PublisherOrders_Status CHECK (status IN ('Pending', 'Confirmed'))
);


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