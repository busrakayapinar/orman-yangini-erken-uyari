"""Kullanici hesaplari ve e-posta dogrulama kodlari icin kalici depo (Postgres veya SQLite)."""

import hashlib
import hmac
import json
import secrets
import time
from functools import lru_cache
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Column,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    func,
    insert,
    or_,
    select,
    update,
)
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings

CODE_TTL_SECONDS = 15 * 60
RESEND_COOLDOWN_SECONDS = 60
MAX_CODE_ATTEMPTS = 5
MAX_CODES_PER_DAY = 5
_DAY_SECONDS = 24 * 3600

PURPOSE_REGISTER = "register"
PURPOSE_RESET = "reset"

_metadata = MetaData()

_users = Table(
    "users",
    _metadata,
    Column("user_id", String(32), primary_key=True),
    Column("full_name", String(100), nullable=False),
    # TC Kimlik No acik halde saklanmaz: esleme icin anahtarli ozet, gosterim icin maske
    Column("tc_hash", String(64), nullable=False, unique=True),
    Column("tc_masked", String(11), nullable=False),
    Column("phone", String(20), nullable=False, unique=True),
    Column("email", String(120), nullable=False, unique=True),
    Column("password_hash", String(200), nullable=False),
    Column("role", String(32), nullable=False),
    Column("organization", String(64)),
    Column("created_at", BigInteger, nullable=False),
)

_codes = Table(
    "email_codes",
    _metadata,
    Column("code_id", String(64), primary_key=True),
    Column("purpose", String(16), nullable=False),
    Column("email", String(120), nullable=False, index=True),
    Column("code_hash", String(64), nullable=False),
    Column("payload", Text),
    Column("attempts", Integer, nullable=False, default=0),
    Column("consumed", Integer, nullable=False, default=0),
    Column("created_at", BigInteger, nullable=False),
)


class DuplicateAccountError(Exception):
    """Ayni TC, telefon veya e-posta ile hesap zaten var."""


class CodeLimitError(Exception):
    """Ayni adrese cok sik veya cok fazla kod istendi."""


@lru_cache
def _engine_for(url: str) -> Engine:
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    if url in ("", "sqlite://"):
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    else:
        engine = create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2)
    _metadata.create_all(engine)
    return engine


def _engine() -> Engine:
    return _engine_for(get_settings().DATABASE_URL.strip())


def _keyed_hash(label: str, value: str) -> str:
    key = get_settings().SECRET_KEY.encode("utf-8")
    return hmac.new(key, f"{label}:{value}".encode("utf-8"), hashlib.sha256).hexdigest()


def hash_tc_no(tc_no: str) -> str:
    """TC Kimlik No'nun anahtarli (geri dondurulemez) ozetini uretir."""
    return _keyed_hash("tc", tc_no)


def clear_all() -> None:
    """Testler icin tum hesaplari ve kodlari siler."""
    with _engine().begin() as conn:
        conn.execute(delete(_codes))
        conn.execute(delete(_users))


def get_user(user_id: str) -> Optional[dict]:
    with _engine().connect() as conn:
        row = conn.execute(select(_users).where(_users.c.user_id == user_id)).mappings().first()
    return dict(row) if row else None


def find_user(*, tc_no: str = "", phone: str = "", email: str = "") -> Optional[dict]:
    """TC, telefon veya e-postadan herhangi biri eslesen ilk hesabi dondurur."""
    conditions = []
    if tc_no:
        conditions.append(_users.c.tc_hash == hash_tc_no(tc_no))
    if phone:
        conditions.append(_users.c.phone == phone)
    if email:
        conditions.append(_users.c.email == email)
    if not conditions:
        return None
    with _engine().connect() as conn:
        row = conn.execute(select(_users).where(or_(*conditions))).mappings().first()
    return dict(row) if row else None


def create_user(record: dict) -> dict:
    user = {**record, "user_id": f"usr-{secrets.token_hex(8)}", "created_at": int(time.time())}
    try:
        with _engine().begin() as conn:
            conn.execute(insert(_users).values(**user))
    except IntegrityError as exc:
        raise DuplicateAccountError from exc
    return user


def set_password_hash(user_id: str, password_hash: str) -> None:
    with _engine().begin() as conn:
        conn.execute(
            update(_users).where(_users.c.user_id == user_id).values(password_hash=password_hash)
        )


def issue_code(purpose: str, email: str, payload: dict) -> tuple[str, str]:
    """Yeni 6 haneli kod uretir; (code_id, kod) dondurur. Kodun yalnizca ozeti saklanir."""
    now = int(time.time())
    code_id = secrets.token_urlsafe(24)
    code = f"{secrets.randbelow(1_000_000):06d}"
    with _engine().begin() as conn:
        conn.execute(delete(_codes).where(_codes.c.created_at < now - _DAY_SECONDS))
        count, latest = conn.execute(
            select(func.count(), func.max(_codes.c.created_at)).where(_codes.c.email == email)
        ).one()
        if count >= MAX_CODES_PER_DAY or (
            latest is not None and now - latest < RESEND_COOLDOWN_SECONDS
        ):
            raise CodeLimitError
        conn.execute(
            insert(_codes).values(
                code_id=code_id,
                purpose=purpose,
                email=email,
                code_hash=_keyed_hash(f"code:{code_id}", code),
                payload=json.dumps(payload),
                attempts=0,
                consumed=0,
                created_at=now,
            )
        )
    return code_id, code


def discard_code(code_id: str) -> None:
    """E-posta gonderilemediyse kodu siler; kullanici beklemeden yeniden deneyebilir."""
    with _engine().begin() as conn:
        conn.execute(delete(_codes).where(_codes.c.code_id == code_id))


def latest_code_id(purpose: str, email: str) -> Optional[str]:
    with _engine().connect() as conn:
        return conn.execute(
            select(_codes.c.code_id)
            .where(_codes.c.purpose == purpose, _codes.c.email == email)
            .order_by(_codes.c.created_at.desc())
            .limit(1)
        ).scalar()


def consume_code(purpose: str, code_id: str, code: str) -> Optional[dict]:
    """Kod dogruysa tek seferlik kullanir ve icerigini dondurur; aksi halde None."""
    now = int(time.time())
    usable = (
        (_codes.c.code_id == code_id)
        & (_codes.c.purpose == purpose)
        & (_codes.c.consumed == 0)
        & (_codes.c.created_at > now - CODE_TTL_SECONDS)
    )
    with _engine().begin() as conn:
        # Deneme hakki karsilastirmadan once dusulur; es zamanli denemeler siniri asamaz
        counted = conn.execute(
            update(_codes)
            .where(usable & (_codes.c.attempts < MAX_CODE_ATTEMPTS))
            .values(attempts=_codes.c.attempts + 1)
        )
        if counted.rowcount != 1:
            return None
        row = conn.execute(select(_codes).where(_codes.c.code_id == code_id)).mappings().one()
        if not hmac.compare_digest(row["code_hash"], _keyed_hash(f"code:{code_id}", code)):
            return None
        conn.execute(
            update(_codes).where(_codes.c.code_id == code_id).values(consumed=1, payload=None)
        )
        return json.loads(row["payload"])
