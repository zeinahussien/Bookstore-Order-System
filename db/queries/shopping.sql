-- query: add
DECLARE @stock INT;
DECLARE @current_quantity INT = 0;

SELECT @stock = stock_quantity
FROM dbo.Books
WHERE isbn = @isbn;

SELECT @current_quantity = quantity
FROM dbo.CartItems
WHERE customer_id = @customer_id
  AND isbn = @isbn;

IF @requested_quantity IS NULL OR @requested_quantity <= 0
BEGIN
    THROW 50010, 'Quantity must be positive', 1;
END
ELSE IF @stock IS NULL
BEGIN
    THROW 50011, 'Book not found', 1;
END
ELSE IF @requested_quantity <= @stock - @current_quantity
BEGIN
    IF EXISTS (
        SELECT 1
        FROM dbo.CartItems
        WHERE customer_id = @customer_id
          AND isbn = @isbn
    )
    BEGIN
        UPDATE dbo.CartItems
        SET quantity = quantity + @requested_quantity
        WHERE customer_id = @customer_id
          AND isbn = @isbn;
    END
    ELSE
    BEGIN
        INSERT INTO dbo.CartItems (customer_id, isbn, quantity)
        VALUES (@customer_id, @isbn, @requested_quantity);
    END
END
ELSE
BEGIN
    THROW 50012, 'Insufficient stock', 1;
END;

-- query: view
SELECT c.isbn, b.title, c.quantity, b.selling_price AS unit_price,
       c.quantity * b.selling_price AS subtotal, b.stock_quantity
FROM dbo.CartItems AS c INNER JOIN dbo.Books AS b ON c.isbn = b.isbn
WHERE c.customer_id = @customer_id
ORDER BY b.title, c.isbn;

-- query: total
SELECT COALESCE(SUM(c.quantity * b.selling_price), 0) AS total
FROM dbo.CartItems AS c INNER JOIN dbo.Books AS b ON c.isbn = b.isbn
WHERE c.customer_id = @customer_id;

-- query: remove
DELETE FROM dbo.CartItems WHERE customer_id = @customer_id AND isbn = @isbn;

-- query: clear
DELETE FROM dbo.CartItems WHERE customer_id = @customer_id;

-- query: update
DECLARE @stock INT;
SELECT @stock = stock_quantity FROM dbo.Books WHERE isbn = @isbn;
IF @new_quantity IS NULL OR @new_quantity <= 0
    THROW 50010, 'Quantity must be positive', 1;
ELSE IF @stock IS NULL
    THROW 50011, 'Book not found', 1;
ELSE IF @new_quantity > @stock
    THROW 50012, 'Insufficient stock', 1;
ELSE
BEGIN
    UPDATE dbo.CartItems SET quantity = @new_quantity
    WHERE customer_id = @customer_id AND isbn = @isbn;
    IF @@ROWCOUNT = 0
        THROW 50013, 'Cart item not found', 1;
END;

-- query: checkout
SET XACT_ABORT ON;
IF NOT EXISTS (SELECT 1 FROM dbo.CartItems WHERE customer_id = @customer_id)
    THROW 50014, 'Cart is empty', 1;

-- Read and lock every book in the cart before testing availability.
DECLARE @locked_stock BIGINT;
SELECT @locked_stock = SUM(CAST(b.stock_quantity AS BIGINT))
FROM dbo.CartItems AS c INNER JOIN dbo.Books AS b WITH (UPDLOCK, HOLDLOCK)
    ON c.isbn = b.isbn
WHERE c.customer_id = @customer_id;

IF EXISTS (
    SELECT 1 FROM dbo.CartItems AS c INNER JOIN dbo.Books AS b ON c.isbn = b.isbn
    WHERE c.customer_id = @customer_id AND c.quantity > b.stock_quantity
)
    THROW 50012, 'Insufficient stock', 1;

INSERT INTO dbo.CustomerOrders (customer_id) VALUES (@customer_id);
DECLARE @order_id INT = SCOPE_IDENTITY();
INSERT INTO dbo.CustomerOrderItems (order_id, isbn, quantity, unit_price)
SELECT @order_id, c.isbn, c.quantity, b.selling_price
FROM dbo.CartItems AS c INNER JOIN dbo.Books AS b ON c.isbn = b.isbn
WHERE c.customer_id = @customer_id;

UPDATE b SET b.stock_quantity = b.stock_quantity - c.quantity
FROM dbo.Books AS b INNER JOIN dbo.CartItems AS c ON b.isbn = c.isbn
WHERE c.customer_id = @customer_id;

DELETE FROM dbo.CartItems WHERE customer_id = @customer_id;
SELECT @order_id AS order_id;

-- query: history
SELECT o.order_id, o.ordered_at, i.isbn, b.title, i.quantity, i.unit_price,
       i.quantity * i.unit_price AS subtotal,
       SUM(i.quantity * i.unit_price) OVER (PARTITION BY o.order_id) AS order_total
FROM dbo.CustomerOrders AS o
INNER JOIN dbo.CustomerOrderItems AS i ON o.order_id = i.order_id
INNER JOIN dbo.Books AS b ON i.isbn = b.isbn
WHERE o.customer_id = @customer_id
ORDER BY o.ordered_at DESC, o.order_id DESC, i.isbn;
