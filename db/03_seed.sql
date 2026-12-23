-- Demo accounts: seed_admin, seed_alex, seed_bella, seed_casey,
-- seed_dana, seed_ellis, seed_farah. Password for each: BookstoreDemo2026!
-- Run after 01_schema.sql and 02_inventory.sql.

USE [Bookstore_Order_System];
GO

IF DB_NAME() <> N'Bookstore_Order_System'
    THROW 50010, 'Select Bookstore_Order_System before running the seed.', 1;

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @now DATETIME2(0) = SYSDATETIME();
DECLARE @password_hash NVARCHAR(255) = N'scrypt:32768:8:1$8GqydodMjCWCpDU2Jzqc1g$385050b90583dcb3ba134ae2689b5ac5a62971e89c29db44c822ab8063fd7a07736a3533806eab52e12248cfd81a8af001e3f469115f463635834e059c3aee51';

IF EXISTS (
    SELECT 1
    FROM dbo.Users
    WHERE username = N'seed_admin'
      AND email = N'seed_admin@example.test'
      AND role = 'Admin'
)
BEGIN
    PRINT 'Demo data is already installed.';
    RETURN;
END;

BEGIN TRANSACTION;

    INSERT INTO dbo.Users (
        username, password_hash, first_name, last_name,
        email, phone, shipping_address, role
    )
    VALUES
        (N'seed_admin', @password_hash, N'Admin', N'Demo', N'seed_admin@example.test', NULL, NULL, 'Admin'),
        (N'seed_alex', @password_hash, N'Alex', N'Demo', N'seed_alex@example.test', N'0000000000', N'1 Demo Street', 'Customer'),
        (N'seed_bella', @password_hash, N'Bella', N'Demo', N'seed_bella@example.test', N'0000000000', N'1 Demo Street', 'Customer'),
        (N'seed_casey', @password_hash, N'Casey', N'Demo', N'seed_casey@example.test', N'0000000000', N'1 Demo Street', 'Customer'),
        (N'seed_dana', @password_hash, N'Dana', N'Demo', N'seed_dana@example.test', N'0000000000', N'1 Demo Street', 'Customer'),
        (N'seed_ellis', @password_hash, N'Ellis', N'Demo', N'seed_ellis@example.test', N'0000000000', N'1 Demo Street', 'Customer'),
        (N'seed_farah', @password_hash, N'Farah', N'Demo', N'seed_farah@example.test', N'0000000000', N'1 Demo Street', 'Customer');

    INSERT INTO dbo.Publishers (name, address, phone)
    VALUES (N'Seed North Press', N'2 Demo Street', N'0000000000');
    DECLARE @north_press INT = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.Publishers (name, address, phone)
    VALUES (N'Seed South Press', N'3 Demo Street', N'0000000000');
    DECLARE @south_press INT = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.Authors (name) VALUES (N'Seed Noor Ali');
    DECLARE @noor INT = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.Authors (name) VALUES (N'Seed Omar Salem');
    DECLARE @omar INT = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.Authors (name) VALUES (N'Seed Lina Hassan');
    DECLARE @lina INT = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.Books (
        isbn, title, publisher_id, publication_year, selling_price,
        category, stock_quantity, reorder_threshold
    )
    VALUES
        ('9789999910019', N'Atlas of the Night Sky', @north_press, 2024, 120.00, 'Science', 15, 3),
        ('9789999910026', N'The Backyard Telescope', @north_press, 2023, 100.00, 'Science', 4, 3),
        ('9789999910033', N'The Small Observatory', @south_press, 2025, 150.00, 'Science', 9, 3),
        ('9789999910040', N'Sky Notebook', @south_press, 2024, 90.00, 'Science', 2, 3),
        ('9789999910057', N'Studies in Color', @north_press, 2021, 200.00, 'Art', 6, 2),
        ('9789999910064', N'Ports and Trade Routes', @south_press, 2020, 110.00, 'History', 8, 2),
        ('9789999910071', N'Reading the Landscape', @south_press, 2022, 95.00, 'Geography', 0, 2),
        ('9789999910088', N'An Introduction to World Religions', @north_press, 2021, 130.00, 'Religion', 7, 2);

    INSERT INTO dbo.BookAuthors (isbn, author_id)
    VALUES
        ('9789999910019', @noor),
        ('9789999910019', @omar),
        ('9789999910026', @omar),
        ('9789999910033', @noor),
        ('9789999910040', @lina),
        ('9789999910057', @lina),
        ('9789999910064', @omar),
        ('9789999910071', @noor),
        ('9789999910088', @lina);

    -- The Books rows already contain the current stock.
    INSERT INTO dbo.PublisherOrders (
        isbn, publisher_id, quantity, status, ordered_at, confirmed_at
    )
    VALUES
        ('9789999910040', @south_press, 10, 'Confirmed', DATEADD(DAY, -30, @now), DATEADD(DAY, -26, @now)),
        ('9789999910040', @south_press, 10, 'Pending', DATEADD(DAY, -2, @now), NULL);

    -- Seven past orders for the sales and customer reports.
    DECLARE @order_id INT;

    INSERT INTO dbo.CustomerOrders (customer_id, ordered_at)
    SELECT user_id, DATEADD(DAY, -7, @now)
    FROM dbo.Users WHERE username = N'seed_alex';
    SET @order_id = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.CustomerOrderItems (order_id, isbn, quantity, unit_price)
    VALUES
        (@order_id, '9789999910019', 6, 120.00),
        (@order_id, '9789999910033', 2, 150.00);

    INSERT INTO dbo.CustomerOrders (customer_id, ordered_at)
    SELECT user_id, DATEADD(DAY, -14, @now)
    FROM dbo.Users WHERE username = N'seed_bella';
    SET @order_id = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.CustomerOrderItems (order_id, isbn, quantity, unit_price)
    VALUES (@order_id, '9789999910057', 3, 200.00);

    INSERT INTO dbo.CustomerOrders (customer_id, ordered_at)
    SELECT user_id, DATEADD(DAY, -21, @now)
    FROM dbo.Users WHERE username = N'seed_casey';
    SET @order_id = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.CustomerOrderItems (order_id, isbn, quantity, unit_price)
    VALUES (@order_id, '9789999910026', 4, 100.00);

    INSERT INTO dbo.CustomerOrders (customer_id, ordered_at)
    SELECT user_id, DATEADD(DAY, -28, @now)
    FROM dbo.Users WHERE username = N'seed_dana';
    SET @order_id = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.CustomerOrderItems (order_id, isbn, quantity, unit_price)
    VALUES
        (@order_id, '9789999910019', 2, 120.00),
        (@order_id, '9789999910064', 2, 110.00);

    INSERT INTO dbo.CustomerOrders (customer_id, ordered_at)
    SELECT user_id, DATEADD(DAY, -35, @now)
    FROM dbo.Users WHERE username = N'seed_ellis';
    SET @order_id = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.CustomerOrderItems (order_id, isbn, quantity, unit_price)
    VALUES
        (@order_id, '9789999910033', 3, 150.00),
        (@order_id, '9789999910088', 1, 130.00);

    INSERT INTO dbo.CustomerOrders (customer_id, ordered_at)
    SELECT user_id, DATEADD(DAY, -42, @now)
    FROM dbo.Users WHERE username = N'seed_farah';
    SET @order_id = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.CustomerOrderItems (order_id, isbn, quantity, unit_price)
    VALUES
        (@order_id, '9789999910026', 2, 100.00),
        (@order_id, '9789999910071', 1, 95.00);

    INSERT INTO dbo.CustomerOrders (customer_id, ordered_at)
    SELECT user_id, DATEADD(DAY, -49, @now)
    FROM dbo.Users WHERE username = N'seed_alex';
    SET @order_id = CONVERT(INT, SCOPE_IDENTITY());

    INSERT INTO dbo.CustomerOrderItems (order_id, isbn, quantity, unit_price)
    VALUES (@order_id, '9789999910057', 1, 200.00);

    -- Buying these two copies takes Telescope stock from 4 to 2.
    INSERT INTO dbo.CartItems (customer_id, isbn, quantity)
    SELECT user_id, '9789999910026', 2
    FROM dbo.Users
    WHERE username = N'seed_farah';

COMMIT TRANSACTION;

PRINT 'Bookstore demo data installed.';
GO