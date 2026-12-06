
import os
import bcrypt
import psycopg2
from psycopg2.extras import RealDictCursor


DATABASE_URL = os.environ.get("DATABASE_URL")


def get_db_connection():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL environment variable is missing")

    conn = psycopg2.connect(
        DATABASE_URL,
        sslmode="require",
        cursor_factory=RealDictCursor
    )

    return conn


def init_db():
    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        # Create Leads Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT,
                service TEXT NOT NULL,
                message TEXT,
                status TEXT DEFAULT 'New',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create Users Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password BYTEA NOT NULL
            )
        """)

        # Create Admin Account
        admin_username = os.environ.get("ADMIN_USERNAME")
        admin_password = os.environ.get("ADMIN_PASSWORD")

        if admin_username and admin_password:

            cursor.execute(
                "SELECT * FROM users WHERE username = %s",
                (admin_username,)
            )

            if not cursor.fetchone():

                hashed = bcrypt.hashpw(
                    admin_password.encode("utf-8"),
                    bcrypt.gensalt()
                )

                cursor.execute(
                    "INSERT INTO users (username, password) VALUES (%s, %s)",
                    (admin_username, hashed)
                )

        conn.commit()

        print("PostgreSQL database initialized successfully.")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
