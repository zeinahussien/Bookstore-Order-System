USE Bookstore_Order_System;

CREATE TABLE Authors (
	author_id	INT				IDENTITY (1, 1) PRIMARY KEY,
	name		NVARCHAR (200)	NOT NULL
);

CREATE TABLE Publishers (
	publisher_id	INT				IDENTITY (1, 1) PRIMARY KEY,
	name			NVARCHAR (200)	NOT NULL,
	address			NVARCHAR (500)	NOT NULL,
	phone			NVARCHAR (30)	NOT NULL
);

CREATE TABLE Users (
	user_id				INT				IDENTITY (1, 1) PRIMARY KEY,
	username			NVARCHAR (50)	NOT NULL UNIQUE,
	password_hash		NVARCHAR (255)	NOT NULL,
	first_name			NVARCHAR (80)	NOT NULL,
	last_name			NVARCHAR (80)	NOT NULL,
	email				NVARCHAR (254)	NOT NULL UNIQUE,
	phone				NVARCHAR (30),
	shipping_address	NVARCHAR (500),
	role				VARCHAR (8)		DEFAULT 'Customer' NOT NULL,
	CONSTRAINT CK_Users_Role CHECK (role IN ('Admin', 'Customer')),
	CONSTRAINT CK_Users_CustomerContact CHECK (role = 'Admin'
												OR (LEN(ISNULL(phone, N'')) > 0
													AND LEN(ISNULL(shipping_address, N'')) > 0))
);

CREATE TABLE Books (
	isbn				VARCHAR (13)	PRIMARY KEY,
	title				NVARCHAR (250)	NOT NULL,
	publisher_id		INT				NOT NULL,
	publication_year	SMALLINT		NOT NULL,
	selling_price		DECIMAL (10, 2)	NOT NULL,
	category			VARCHAR (12)	NOT NULL,
	stock_quantity		INT				DEFAULT 0 NOT NULL,
	reorder_threshold	INT				DEFAULT 0 NOT NULL,
	CONSTRAINT FK_Books_Publishers FOREIGN KEY (publisher_id) REFERENCES Publishers (publisher_id),
	CONSTRAINT CK_Books_ISBN CHECK (DATALENGTH(isbn) = 13
									AND isbn NOT LIKE '%[^0-9]%'),
	CONSTRAINT CK_Books_Year CHECK (publication_year BETWEEN 1 AND 9999),
	CONSTRAINT CK_Books_Price CHECK (selling_price > 0),
	CONSTRAINT CK_Books_Category CHECK (category IN ('Science', 'Art', 'Religion', 'History', 'Geography')),
	CONSTRAINT CK_Books_Stock CHECK (stock_quantity >= 0),
	CONSTRAINT CK_Books_Threshold CHECK (reorder_threshold >= 0)
);

CREATE TABLE BookAuthors (
	isbn		VARCHAR (13)	NOT NULL,
	author_id	INT				NOT NULL,
	CONSTRAINT PK_BookAuthors PRIMARY KEY (isbn, author_id),
	CONSTRAINT FK_BookAuthors_Books FOREIGN KEY (isbn) REFERENCES Books (isbn),
	CONSTRAINT FK_BookAuthors_Authors FOREIGN KEY (author_id) REFERENCES Authors (author_id)
);

CREATE TABLE PublisherOrders (
	publisher_order_id	INT				IDENTITY (1, 1) PRIMARY KEY,
	isbn				VARCHAR (13)	NOT NULL,
	publisher_id		INT				NOT NULL,
	quantity			INT				NOT NULL,
	status				VARCHAR (9)		DEFAULT 'Pending' NOT NULL,
	ordered_at			DATETIME2 (0)	DEFAULT SYSDATETIME() NOT NULL,
	confirmed_at		DATETIME2 (0)	NULL,
	CONSTRAINT FK_PublisherOrders_Books FOREIGN KEY (isbn) REFERENCES Books (isbn),
	CONSTRAINT FK_PublisherOrders_Publishers FOREIGN KEY (publisher_id) REFERENCES Publishers (publisher_id),
	CONSTRAINT CK_PublisherOrders_Quantity CHECK (quantity > 0),
	CONSTRAINT CK_PublisherOrders_Status CHECK (status IN ('Pending', 'Confirmed'))
);

CREATE TABLE CartItems (
	customer_id INT NOT NULL,
	isbn VARCHAR(13) NOT NULL,
	quantity INT NOT NULL,
	CONSTRAINT PK_CartItems PRIMARY KEY (customer_id, isbn),
	CONSTRAINT FK_CartItems_Users FOREIGN KEY (customer_id) REFERENCES Users(user_id),
	CONSTRAINT FK_CartItems_Books FOREIGN KEY (isbn) REFERENCES Books(isbn),
	CONSTRAINT CK_CartItems_Quantity CHECK (quantity > 0)
);


CREATE TABLE CustomerOrders (
	order_id INT IDENTITY(1,1) PRIMARY KEY,
	customer_id INT NOT NULL,
	ordered_at DATETIME2(0) NOT NULL CONSTRAINT DF_CustomerOrders_OrderedAt DEFAULT SYSDATETIME(),
	CONSTRAINT FK_CustomerOrders_Users FOREIGN KEY (customer_id) REFERENCES Users(user_id)
);


CREATE TABLE CustomerOrderItems (
	order_id INT NOT NULL,
	isbn VARCHAR(13) NOT NULL,
	quantity INT NOT NULL,
	unit_price DECIMAL(10,2) NOT NULL,
	CONSTRAINT PK_CustomerOrderItems PRIMARY KEY (order_id, isbn),
	CONSTRAINT FK_CustomerOrderItems_Orders FOREIGN KEY (order_id) REFERENCES CustomerOrders(order_id),
	CONSTRAINT FK_CustomerOrderItems_Books FOREIGN KEY (isbn) REFERENCES Books(isbn),
	CONSTRAINT CK_CustomerOrderItems_Quantity CHECK (quantity > 0),
	CONSTRAINT CK_CustomerOrderItems_Price CHECK (unit_price > 0)
);
