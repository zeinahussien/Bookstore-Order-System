# Bookstore Order System

A database-backed bookstore for browsing books, placing customer orders, and managing inventory. Customers can shop and track purchases. Administrators can manage the catalog, confirm publisher deliveries, and review sales and replenishment reports.

**Stack** · Flask and Jinja · HTML/CSS · SQL Server Express · pyodbc  
**Run locally** · [Setup](#local-setup) · [Demo walkthrough](#demo-walkthrough) · [Reports](#admin-reports) · [Database design](#database-design)

## What the system does

| Customer | Administrator |
| --- | --- |
| Register, sign in, update contact details, and change password | Sign in to an admin inventory view |
| Search by title or ISBN and filter by category, author, or publisher | Search inventory by title or ISBN and review stock and reorder thresholds |
| View book details and availability | Add and edit books, including their publisher and author links |
| Add, update, and remove cart items, then complete a simulated checkout | Search publisher orders and confirm pending deliveries |
| View past orders and purchase-time prices | Run five sales and replenishment reports |

The site uses a shared navigation layout that changes with the account role. Delivery confirmations show a success message with the number of copies added to inventory.

## How checkout and restocking work

```mermaid
flowchart TD
    A["Customer submits checkout"] --> B{"Enough stock?"}
    B -->|No| C["Reject checkout and keep cart"]
    B -->|Yes| D["Save order and deduct stock"]
    D --> E{"Stock crosses reorder threshold?"}
    E -->|Yes| F["Create pending order for 10 copies"]
    E -->|No| I["Complete checkout"]
    F --> I
    F -. Later .-> G["Admin confirms delivery"]
    G --> H["Add delivered copies to stock"]
```

- **Checkout** runs stock validation, order creation, stock deduction, and cart clearing in one transaction. Each order line retains the unit price at purchase.
- **Inventory** uses SQL Server constraints and a trigger to reject negative stock. Each automatic restock order requests a fixed **10 copies**.
- **Delivery confirmation** changes a pending publisher order to `Confirmed`. The SQL trigger records the confirmation time and adds the delivered quantity. The Flask route only updates orders still marked `Pending`.
- **Payment** is simulated for the assignment. Use the demo card in the walkthrough.

## Database design

[Entity–relationship diagram](bookstore-erd.png) · [Relational mapping](bookstore-relational-mapping.png) · [SQL schema](db/01_schema.sql)

![Bookstore entity–relationship diagram](bookstore-erd.png)

<details>
<summary>Relational mapping</summary>

![Relational mapping of the nine bookstore tables](bookstore-relational-mapping.png)

</details>

| Table | Purpose |
| --- | --- |
| `Users` | Account details, password hashes, and the Customer or Admin role |
| `Authors` | Author records |
| `Publishers` | Publisher names and contact details |
| `Books` | ISBN, title, publisher, publication year, category, price, stock, and reorder threshold |
| `BookAuthors` | Many-to-many relationship between books and authors |
| `CartItems` | Current cart quantities by customer and ISBN |
| `CustomerOrders` | Customer order headers and order dates |
| `CustomerOrderItems` | Books, quantities, and purchase-time prices for each customer order |
| `PublisherOrders` | Replenishment requests, quantities, statuses, and confirmation times |

## Local setup

### 1. Install the prerequisites

Use **Windows**, **Python 3**, **SQL Server Express**, **SQL Server Management Studio (SSMS)**, and **Microsoft ODBC Driver 17 for SQL Server**. The project uses Windows Authentication. In [`db.py`](db.py), check that the server name matches the instance you use in SSMS. A typical local Express instance is `.\SQLEXPRESS`.

### 2. Clone the project and install Python dependencies

From PowerShell:

```powershell
git clone https://github.com/zeinahussien/Bookstore-Order-System.git
cd Bookstore-Order-System

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Create and initialize the database

Connect in SSMS using Windows Authentication with the same Windows account that will run Flask. For a fresh setup, create the database:

```sql
CREATE DATABASE Bookstore_Order_System;
```

Open and execute these files in order:

| Order | File | What it does |
| --- | --- | --- |
| 1 | [`db/01_schema.sql`](db/01_schema.sql) | Creates the nine tables, keys, and constraints |
| 2 | [`db/02_inventory.sql`](db/02_inventory.sql) | Installs stock validation, automatic replenishment, and delivery confirmation triggers |
| 3 | [`db/03_seed.sql`](db/03_seed.sql) | Inserts the demo accounts, books, sales, cart, and publisher orders |

Run the schema script on a fresh database. The demo seed uses its admin account as a marker and skips its inserts if that account already exists.

### 4. Start Flask

From the project directory in PowerShell:

```powershell
$env:BOOKSTORE_SECRET_KEY = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
.\.venv\Scripts\python.exe app.py
```

Open [http://127.0.0.1:5001](http://127.0.0.1:5001). The key is set for the current PowerShell window. Set it again when you start the app from a new window. Keep your generated key outside Git.

## Demo walkthrough

The seed creates one admin, six customers, eight books across all five categories, and seven past customer orders. It also provides a pending delivery and a cart ready for checkout.

| Role | Username | Demo password |
| --- | --- | --- |
| Admin | `seed_admin` | `BookstoreDemo2026!` |
| Customer | `seed_farah` | `BookstoreDemo2026!` |

### Customer · Buy a book and check order history

1. Sign in as `seed_farah` and open **Cart**. The seed puts two copies of **The Backyard Telescope** in the cart, for a total of **200.00**. If you already cleared the cart or signed out of this account, add two copies from Book Details.
2. Use test card number `4242424242424242` and a future expiry month, such as **December 2030**.
3. Open **Order history** and verify the book, quantity, and price. The cart should be empty, and the book’s stock should go from **4 to 2** on the first seeded checkout.

### Admin · Confirm delivery and verify stock

1. Sign in as `seed_admin` and open **Inventory → Publisher orders**. The seed starts with a pending order for **Sky Notebook**. The Telescope checkout above generates another pending order for **10 copies**.
2. Confirm the **Telescope** delivery. Its status should change to **Confirmed**, its stock should go from **2 to 12**, and the success message should show **10 copies added**.
3. Open **Reports**. The confirmed Telescope order should disappear from **Pending publisher orders**. Looking up ISBN `9789999910026` should still count **one** publisher order from that checkout, since confirmation updates the existing order.

## Admin reports

Open **Inventory → Reports** as an administrator.

| Report | Input | Result |
| --- | --- | --- |
| Sales in a selected period | Start and end dates | Copies sold and total revenue within the inclusive date range |
| Top five customers | None | Customers ranked by spending in the last three months |
| Top three books by category | Category | The three best-selling books in that category, ranked by copies sold |
| Publisher reorder count | Book ISBN | Number of publisher orders recorded for that ISBN |
| Pending publisher orders | None | Pending restocks with order ID, ISBN, quantity, and order date |

On a fresh seed before the demo checkout, the **Science** report should show **Atlas of the Night Sky (8)**, **The Backyard Telescope (6)**, and **The Small Observatory (5)**. A follow-up checkout changes the ranking totals.

## Repository guide

| Path | Responsibility |
| --- | --- |
| [`app.py`](app.py) | Flask routes, role checks, sessions, and form handling |
| [`db.py`](db.py) | SQL Server connection |
| [`db/01_schema.sql`](db/01_schema.sql), [`db/02_inventory.sql`](db/02_inventory.sql), [`db/03_seed.sql`](db/03_seed.sql) | Schema, triggers, and demo data |
| [`db/queries/shopping.sql`](db/queries/shopping.sql), [`db/queries/reports.sql`](db/queries/reports.sql) | Shopping and report queries |
| [`features/accounts.py`](features/accounts.py), [`features/shopping.py`](features/shopping.py), [`features/reports.py`](features/reports.py) | Database functions and query execution |
| [`templates/`](templates/) and [`static/`](static/) | Jinja pages and shared styles |
| [`requirements.txt`](requirements.txt) | Python dependencies |

## Verification checklist

- [ ] A fresh database setup creates **nine tables** and enables **three inventory triggers**.
- [ ] A customer can register, sign in, edit their profile, change their password, and sign out.
- [ ] A customer can search the catalog, use the cart, complete checkout, and view the saved order.
- [ ] An admin can add and edit a book with multiple authors, confirm a delivery, and run all five reports.
- [ ] A successful checkout deducts stock once. Failed checkout leaves stock and order records intact.
- [ ] An inventory change from above the threshold to below it creates a single order for **10 copies**. Test stock equal to the threshold and a threshold-only edit separately.
- [ ] Confirming a pending delivery increases stock once. A repeated confirmation leaves stock at the confirmed quantity.

### Current trigger boundary

The current replenishment SQL uses **at or above → below**. The assignment describes **strictly above → below**. With threshold 3, both rules restock on **4 → 2**. The strict assignment rule creates zero orders on **3 → 2** or a threshold-only edit, so check these cases against the final trigger before submission. [Inventory trigger SQL](db/02_inventory.sql)

## Team contributions

| Contributor | Main contributions |
| --- | --- |
| Zeina | ERD and relational model, Flask and frontend integration, inventory forms, publisher orders and delivery UI, account pages, publisher report integration, and the demo seed dataset (`db/03_seed.sql`) |
| Hayat | Accounts and catalog schema, account validation and profile functions, and the top-books-by-category report |
| Eyad | Cart, checkout, order history, and sales and customer-spending reports |
| Abdelrahman | Publisher order schema, inventory triggers, and publisher report SQL |