from app.schema.products import ProductCreate, ProductUpdate
from contextlib import contextmanager
from typing import Any
from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "Product.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

conn = get_connection()
conn.execute(
                """
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    price REAL NOT NULL,
                    stock INTEGER NOT NULL,
                    status TEXT NOT NULL
                )
                """
            )
conn.close()

class Database:
    def connect_to_db(self):
        self.conn = sqlite3.connect("Producs.db",check_same_thread=False)
        self.cur = self.conn.cursor()

    def create_table(self):
        self.cur.execute(
            """
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    price REAL NOT NULL,
                    stock INTEGER NOT NULL)""")
    def create(self,product:ProductCreate):
        self.cur.execute("SELECT MAX(id) FROM products")
        result = self.cur.fetchone()
        new_id = (result[0]+1)

        self.cur.execute('''
        INSERT INTO produid,name,price,stockcts (id,name,price,stock)
        VALUES (:id,:name,:price,:stock)''',
        {"id":new_id,**product.model_dump()})
        self.conn.commit()
        return new_id

    def get(self, id: int) -> dict[str, Any] | None:
        self.cur.execute(
            "SELECT * FROM products WHERE id = ?",
            (id,),
        )
        row = self.cur.fetchone()
        if row is None:
            return None
        return {
            "id": row[0],
            "name": row[1],
            "price": row[2],
            "stock": row[3],
        }
    def update(self,id:int,product_update:ProductUpdate):
        
        data = product_update.model_dump(exclude_none=True)
        set_clause = ','.join(f"{key}=:{key}" for key in data)
        
        self.cur.execute('''
        UPDATE products
        SET '''+ set_clause+'''
        WHERE id = :id''',
        {
            "id":id,
            **data
        })
        self.conn.commit()

    def delete(self, id: int) -> None:
        self.cur.execute("DELETE FROM products WHERE id = ?", (id,))
        self.conn.commit()
    def close(self):
        self.conn.close()

    def __enter__(self):
        self.connect_to_db()
        self.create_table()
        return self
    def __exit__(self,*arg):
        self.close()


@contextmanager
def managed_db():
    db = Database()
    db.connect_to_db()
    db.create_table()
    try:
        yield db
    finally:
        db.close()