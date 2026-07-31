"""
Generates a realistic multi-table e-commerce SQLite database for QueryMind
to query against. Run once: python db/create_db.py
"""
import sqlite3
import random
from datetime import datetime, timedelta
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "ecommerce.db")

REGIONS = ["North", "South", "East", "West", "Central"]
CATEGORIES = ["Electronics", "Apparel", "Home & Kitchen", "Books", "Sports"]
STATUSES = ["completed", "cancelled", "returned", "pending"]

random.seed(42)


def build_database():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY,
        name TEXT,
        region TEXT,
        signup_date TEXT
    );

    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY,
        name TEXT,
        category TEXT,
        price REAL
    );

    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER,
        order_date TEXT,
        status TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    );

    CREATE TABLE order_items (
        item_id INTEGER PRIMARY KEY,
        order_id INTEGER,
        product_id INTEGER,
        quantity INTEGER,
        FOREIGN KEY (order_id) REFERENCES orders(order_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    );
    """)

    # Customers
    customers = []
    start = datetime(2024, 1, 1)
    for i in range(1, 201):
        signup = start + timedelta(days=random.randint(0, 500))
        customers.append((i, f"Customer_{i}", random.choice(REGIONS), signup.strftime("%Y-%m-%d")))
    cur.executemany("INSERT INTO customers VALUES (?,?,?,?)", customers)

    # Products
    products = []
    for i in range(1, 61):
        cat = random.choice(CATEGORIES)
        price = round(random.uniform(5, 500), 2)
        products.append((i, f"{cat}_Product_{i}", cat, price))
    cur.executemany("INSERT INTO products VALUES (?,?,?,?)", products)

    # Orders + order_items
    orders = []
    order_items = []
    order_id = 1
    item_id = 1
    for _ in range(1500):
        cust_id = random.randint(1, 200)
        order_date = start + timedelta(days=random.randint(0, 550))
        # Slightly bias cancellations/returns for realism
        status = random.choices(STATUSES, weights=[70, 12, 10, 8])[0]
        orders.append((order_id, cust_id, order_date.strftime("%Y-%m-%d"), status))

        for _ in range(random.randint(1, 4)):
            prod_id = random.randint(1, 60)
            qty = random.randint(1, 5)
            order_items.append((item_id, order_id, prod_id, qty))
            item_id += 1

        order_id += 1

    cur.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders)
    cur.executemany("INSERT INTO order_items VALUES (?,?,?,?)", order_items)

    conn.commit()
    conn.close()
    print(f"Database created at {DB_PATH}")
    print(f"  customers: {len(customers)}, products: {len(products)}, "
          f"orders: {len(orders)}, order_items: {len(order_items)}")


if __name__ == "__main__":
    build_database()
