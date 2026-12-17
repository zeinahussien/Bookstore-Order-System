USE Bookstore_Order_System;

CREATE TABLE Authors (
	author_id INT IDENTITY(1,1) PRIMARY KEY,
	name NVARCHAR(200) NOT NULL
);


CREATE TABLE Publishers (
	publisher_id INT IDENTITY(1,1) PRIMARY KEY,
	name NVARCHAR(200) NOT NULL,
	address NVARCHAR(500),
	phone NVARCHAR(30)
);


CREATE TABLE Users (
	user_id INT IDENTITY(1,1) PRIMARY KEY,
	username NVARCHAR(50) NOT NULL UNIQUE,
	password_hash NVARCHAR(255) NOT NULL,
	first_name NVARCHAR(80) NOT NULL,
	last_name NVARCHAR(80) NOT NULL,
	email NVARCHAR(254) NOT NULL UNIQUE,
	phone NVARCHAR(30),
	shipping_address NVARCHAR(500),
	role VARCHAR(8) NOT NULL DEFAULT 'Customer',
	CONSTRAINT CK_Users_Role CHECK (role IN ('Admin', 'Customer'))
);


CREATE TABLE Books (
	isbn VARCHAR(13) PRIMARY KEY,
	title NVARCHAR(250) NOT NULL,
	publisher_id INT NOT NULL,
	publication_year SMALLINT,
	selling_price DECIMAL(10,2) NOT NULL,
	category VARCHAR(12) NOT NULL,
	stock_quantity INT NOT NULL DEFAULT 0,
	reorder_threshold INT NOT NULL DEFAULT 0,
	CONSTRAINT FK_Books_Publishers FOREIGN KEY (publisher_id) REFERENCES Publishers(publisher_id),
	CONSTRAINT CK_Books_ISBN CHECK (DATALENGTH(isbn) = 13 AND isbn NOT LIKE '%[^0-9]%'),
	CONSTRAINT CK_Books_Year CHECK (publication_year IS NULL OR publication_year > 0),
	CONSTRAINT CK_Books_Price CHECK (selling_price > 0),
	CONSTRAINT CK_Books_Category CHECK (category IN ('Science', 'Art', 'Religion', 'History', 'Geography')),
	CONSTRAINT CK_Books_Stock CHECK (stock_quantity >= 0),
	CONSTRAINT CK_Books_Threshold CHECK (reorder_threshold >= 0)
);


CREATE TABLE BookAuthors (
	isbn VARCHAR(13) NOT NULL,
	author_id INT NOT NULL,
	CONSTRAINT PK_BookAuthors PRIMARY KEY (isbn, author_id),
	CONSTRAINT FK_BookAuthors_Books FOREIGN KEY (isbn) REFERENCES Books(isbn),
	CONSTRAINT FK_BookAuthors_Authors FOREIGN KEY (author_id) REFERENCES Authors(author_id)
);


