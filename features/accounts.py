import pyodbc
from contextlib import closing
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_connection

def register_user(username, password, first_name, last_name, email, phone, shipping_address):
    """Register a new customer account"""

    username = (username or "").strip()
    first_name = (first_name or "").strip()
    last_name = (last_name or "").strip()
    email = (email or "").strip().lower()
    phone = (phone or "").strip() or None
    shipping_address = (shipping_address or "").strip() or None

    if not all([username, password, first_name, last_name, email, phone, shipping_address]):
        raise ValueError("All fields are required")
    if len(username) > 50:
        raise ValueError("Username cannot exceed 50 characters")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if len(first_name) > 80 or len(last_name) > 80:
        raise ValueError("Name too long")
    if len(email) > 254: 
        raise ValueError("Email too long")
    if len(phone) > 30:
        raise ValueError("Phone number too long")
    if len(shipping_address) > 500:
        raise ValueError("Shipping address too long")

    password_hash = generate_password_hash(password)

    try:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO dbo.Users(username, password_hash, first_name, last_name, email, phone, shipping_address, role)
                OUTPUT INSERTED.user_id
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Customer')
                """,  
                (username, password_hash, first_name, last_name, email, phone, shipping_address)
            )
            user_id= cursor.fetchone()[0]  
            conn.commit()
            return user_id
    except pyodbc.IntegrityError as exc:
        raise ValueError("Username or email already exists") from exc

def authenticate_user(username, password):
    """Verify login credentials and return the user account."""
    username = (username or "").strip()
    if not username or not password:
        return None
    
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT user_id, username, password_hash, first_name, last_name, email, role
            FROM dbo.Users
            WHERE username = ?
            """
            , (username,)
        )
        user = cursor.fetchone()
        if user is None:
            return None
        if not check_password_hash(user.password_hash, password):
            return None
        return {
            "user_id": user.user_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "role": user.role
        }

def get_user_by_id(user_id):
    """Retrieve user account by user_id."""
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT user_id, username, first_name, last_name, email, phone, shipping_address, role
            FROM dbo.Users
            WHERE user_id = ?
            """,
            (user_id,)
        )
        user = cursor.fetchone()
        if user is None:
            return None
        return {
            "user_id": user.user_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone": user.phone,
            "shipping_address": user.shipping_address,
            "role": user.role
        }

def update_profile(user_id, first_name, last_name, email, phone, shipping_address):
    """Update user profile information."""
    first_name = (first_name or "").strip()
    last_name = (last_name or "").strip()
    email = (email or "").strip().lower()
    phone = (phone or "").strip() or None
    shipping_address = (shipping_address or "").strip() or None

    if not all([first_name, last_name, email, phone, shipping_address]):
        raise ValueError("All fields are required")
    if len(first_name) > 80 or len(last_name) > 80:
        raise ValueError("Name too long")
    if len(email) > 254:
        raise ValueError("Email too long")
    if len(phone) > 30:
        raise ValueError("Phone number too long")
    if len(shipping_address) > 500:
        raise ValueError("Shipping address too long")

    try:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.Users
                SET first_name = ?, 
                    last_name = ?, 
                    email = ?, 
                    phone = ?, 
                    shipping_address = ?
                WHERE user_id = ?
                """,
                (first_name, last_name, email, phone, shipping_address, user_id)
            )
            updated = cursor.rowcount > 0
            conn.commit()      
            return updated

    except pyodbc.IntegrityError as exc:
        raise ValueError("Email already exists") from exc

def update_password(user_id, current_password, new_password):
    """Update user password after verifying the current password."""
    if not new_password or len(new_password) < 8:
        raise ValueError("New password must be at least 8 characters long")
    if not current_password:
        return False
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT password_hash
            FROM dbo.Users
            WHERE user_id = ?
            """,
            (user_id,)
        )
        user = cursor.fetchone()
        if user is None:
            return False
        if not check_password_hash(user.password_hash, current_password):
            return False

        new_password_hash = generate_password_hash(new_password)
        cursor.execute(
            """
            UPDATE dbo.Users
            SET password_hash = ?
            WHERE user_id = ?
            """,
            (new_password_hash, user_id)
        )
        updated = cursor.rowcount > 0
        conn.commit()
        return updated
    