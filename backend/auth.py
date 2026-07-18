"""
auth.py — Local JWT authentication service.
Interface contract:
    create_user(email, password, display_name, role) -> dict
    authenticate(email, password) -> dict | None
    create_token(user_id) -> str
    verify_token(token) -> dict | None
    get_user_by_id(user_id) -> dict | None

Using standard hashlib/PBKDF2 for password security — eliminates passlib & bcrypt
dependencies, ensuring compatibility with modern Python 3.13+ on Windows.
"""

import os
import uuid
import hashlib
from datetime import datetime, timedelta
from jose import JWTError, jwt
import aiosqlite

from database import get_db, new_id, now_iso

# ── Config ────────────────────────────────────────────────────────────────────

SECRET_KEY = os.getenv("JWT_SECRET", "resolvpulse-local-dev-secret-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 72  # 3 days for convenience

# ── Hashing Helpers ───────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return f"{salt.hex()}:{key.hex()}"

def verify_password(plain: str, hashed: str) -> bool:
    """Verify password match against pbkdf2 hash."""
    try:
        salt_hex, key_hex = hashed.split(":")
        salt = bytes.fromhex(salt_hex)
        key = bytes.fromhex(key_hex)
        new_key = hashlib.pbkdf2_hmac('sha256', plain.encode('utf-8'), salt, 100000)
        return new_key == key
    except Exception:
        return False

# ── Token Helpers ─────────────────────────────────────────────────────────────

def create_access_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    payload = {"sub": user_id, "exp": expire, "iat": datetime.utcnow()}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None

# ── Auth service ──────────────────────────────────────────────────────────────

async def create_user(email: str, password: str, display_name: str, role: str = "store_manager") -> dict:
    """Register a new user. Raises ValueError on duplicate email."""
    async with get_db() as db:
        # Check existing
        async with db.execute("SELECT id FROM users WHERE email = ?", (email,)) as cur:
            if await cur.fetchone():
                raise ValueError("Email already registered")

        user_id = new_id()
        hashed = hash_password(password)
        created = now_iso()

        await db.execute(
            "INSERT INTO users (id, email, password_hash, display_name, role, created_at) VALUES (?,?,?,?,?,?)",
            (user_id, email.lower().strip(), hashed, display_name, role, created),
        )
        await db.commit()

        return {
            "id": user_id,
            "email": email,
            "displayName": display_name,
            "role": role,
            "createdAt": created,
        }

async def authenticate(email: str, password: str) -> dict | None:
    """Verify credentials and return user dict, or None if invalid."""
    async with get_db() as db:
        async with db.execute(
            "SELECT id, email, password_hash, display_name, role, created_at FROM users WHERE email = ?",
            (email.lower().strip(),),
        ) as cur:
            row = await cur.fetchone()

    if not row:
        return None
    if not verify_password(password, row["password_hash"]):
        return None

    return {
        "id": row["id"],
        "email": row["email"],
        "displayName": row["display_name"],
        "role": row["role"],
        "createdAt": row["created_at"],
    }

async def get_user_by_id(user_id: str) -> dict | None:
    async with get_db() as db:
        async with db.execute(
            "SELECT id, email, display_name, role, created_at FROM users WHERE id = ?",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()

    if not row:
        return None
    return {
        "id": row["id"],
        "email": row["email"],
        "displayName": row["display_name"],
        "role": row["role"],
        "createdAt": row["created_at"],
    }

async def ensure_demo_user() -> None:
    """Seed a demo account so the app works without registration."""
    try:
        await create_user(
            email="demo@resolvpulse.ai",
            password="Demo@123",
            display_name="Demo Manager",
            role="store_manager",
        )
    except ValueError:
        pass  # Already exists
