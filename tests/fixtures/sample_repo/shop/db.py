import sqlite3


def create_connection(db_path):
    """Open a new SQLite database connection."""
    conn = sqlite3.connect(db_path)
    return conn


def save_order(conn, order):
    """Persist an order row."""
    conn.execute("INSERT INTO orders VALUES (?, ?)", (order.id, order.total))
