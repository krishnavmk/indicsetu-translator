from privacy_controls import (NOTICE_VERSION, init_privacy_schema, record_acknowledgment,
                              ensure_processing_allowed, privacy_router, validate_public_privacy_configuration)
from privacy_lifecycle import close_account, run_retention
from privacy_incidents import incident_router
import torch  # type: ignore
# pyrefly: ignore [missing-import]
from fastapi import FastAPI, HTTPException, Header, Depends, Request, UploadFile, File, Form
from fastapi.responses import StreamingResponse
import io
import json
import pypdf
import docx
# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
import os
import asyncio
from contextlib import suppress
from threading import BoundedSemaphore, Lock
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv

load_dotenv()

import psycopg2
from psycopg2.extras import RealDictCursor
import re
# pyrefly: ignore [missing-import]
import stripe
# pyrefly: ignore [missing-import]
import razorpay
# pyrefly: ignore [missing-import]
from langdetect import detect, detect_langs, LangDetectException
from multilingual import DEFAULT_TERMS, translate_segments

LANGDETECT_TO_FLORES = {
    "en": "eng_Latn",
    "as": "asm_Beng",
    "bn": "ben_Beng",
    "brx": "brx_Deva",
    "doi": "doi_Deva",
    "gu": "guj_Gujr",
    "hi": "hin_Deva",
    "kn": "kan_Knda",
    "ks": "kas_Arab",
    "gom": "gom_Deva",
    "mai": "mai_Deva",
    "ml": "mal_Mlym",
    "mni": "mni_Beng",
    "mr": "mar_Deva",
    "ne": "npi_Deva",
    "or": "ory_Orya",
    "pa": "pan_Guru",
    "sa": "san_Deva",
    "sat": "sat_Olck",
    "sd": "snd_Arab",
    "ta": "tam_Taml",
    "te": "tel_Telu",
    "ur": "urd_Arab"
}

APP_ENV = os.environ.get("APP_ENV", "development").lower()
IS_PROD = APP_ENV == "production"

from runtime_config import resolve_jwt_secret, validate_database_url
from model_revisions import resolve_model_revision
SECRET_KEY = resolve_jwt_secret(APP_ENV, os.environ.get("JWT_SECRET"))

EN_INDIC_MODEL = os.environ.get("EN_INDIC_MODEL", "ai4bharat/indictrans2-en-indic-dist-200M")
EN_INDIC_REVISION = resolve_model_revision(EN_INDIC_MODEL, os.environ.get("EN_INDIC_REVISION"))
INDIC_EN_MODEL = os.environ.get("INDIC_EN_MODEL", "ai4bharat/indictrans2-indic-en-dist-200M")
INDIC_EN_REVISION = resolve_model_revision(INDIC_EN_MODEL, os.environ.get("INDIC_EN_REVISION"))
INDIC_INDIC_MODEL = os.environ.get("INDIC_INDIC_MODEL", "ai4bharat/indictrans2-indic-indic-dist-320M")
INDIC_INDIC_REVISION = resolve_model_revision(INDIC_INDIC_MODEL, os.environ.get("INDIC_INDIC_REVISION"))

RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET")
RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET")
MOBILE_APP_SECRET = os.environ.get("MOBILE_APP_SECRET")  # optional; unset = disabled
razorpay_client = None
if RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET:
    razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
else:
    print("WARNING: RAZORPAY_KEY_ID or RAZORPAY_KEY_SECRET not set. Billing is disabled.")

from contextlib import asynccontextmanager
import time
import json
import hmac
import hashlib
# pyrefly: ignore [missing-import]
from pydantic import BaseModel, Field
# pyrefly: ignore [missing-import]
import jwt
# pyrefly: ignore [missing-import]
import bcrypt
# pyrefly: ignore [missing-import]
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List, Optional
from model_loader import load_model, load_tokenizer
from IndicTransToolkit.processor import IndicProcessor  # type: ignore
import spacy # type: ignore
import emoji # type: ignore

try:
    nlp = spacy.load("en_core_web_sm")
    print("Loaded spaCy NER model.")
except Exception as e:
    print("Could not load spaCy NER model:", e)
    nlp = None

DATABASE_URL = os.environ.get("DATABASE_URL")
validate_database_url(APP_ENV, DATABASE_URL)

def get_db_connection():
    conn = psycopg2.connect(DATABASE_URL)
    return conn

def init_db():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # ── USERS ─────────────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id             SERIAL PRIMARY KEY,
                email          TEXT UNIQUE NOT NULL,
                password_hash  TEXT NOT NULL,
                name           TEXT,
                role           TEXT NOT NULL DEFAULT 'developer',  -- developer | admin
                email_verified INTEGER NOT NULL DEFAULT 0,
                referral_code  TEXT,
                created_at     INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # `CREATE TABLE IF NOT EXISTS` does not evolve installations created by
        # earlier releases, so keep this additive migration alongside the schema.
        cursor.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS referral_code TEXT")
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS users_referral_code_unique
            ON users (referral_code) WHERE referral_code IS NOT NULL
        """)

        init_privacy_schema(cursor)

        # ── PLANS (replaces pricing_plans) ────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS plans (
                id                              SERIAL PRIMARY KEY,
                slug                            TEXT UNIQUE NOT NULL,
                name                            TEXT NOT NULL,
                subscription_type               TEXT NOT NULL,  -- personal | business | enterprise
                billing_cycle                   TEXT NOT NULL DEFAULT 'monthly',  -- monthly | annual
                price_inr                       INTEGER NOT NULL,
                annual_equivalent_inr           INTEGER,
                annual_discount_pct             INTEGER DEFAULT 0,
                monthly_credits                 INTEGER NOT NULL DEFAULT 0,
                purchased_credits_validity_days INTEGER NOT NULL DEFAULT 365,
                features_json                   TEXT,
                is_active                       INTEGER NOT NULL DEFAULT 1,
                sort_order                      INTEGER NOT NULL DEFAULT 0,
                created_at                      INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── SUBSCRIPTIONS ─────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id                       SERIAL PRIMARY KEY,
                user_id                  INTEGER REFERENCES users(id) ON DELETE SET NULL,
                org_id                   INTEGER,
                plan_id                  INTEGER NOT NULL REFERENCES plans(id),
                subscription_type        TEXT NOT NULL,  -- personal | business
                billing_cycle            TEXT NOT NULL,  -- monthly | annual
                status                   TEXT NOT NULL DEFAULT 'active',  -- active | cancelled | expired | trialing
                current_period_start     INTEGER NOT NULL,
                current_period_end       INTEGER NOT NULL,
                next_credit_grant_at     INTEGER,
                cancelled_at             INTEGER,
                trial_ends_at            INTEGER,
                razorpay_subscription_id TEXT,
                updated_at               INTEGER,
                created_at               INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)
        cursor.execute("ALTER TABLE subscriptions ADD COLUMN IF NOT EXISTS updated_at INTEGER")

        # ── ORGANISATIONS ─────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS organizations (
                id              SERIAL PRIMARY KEY,
                name            TEXT NOT NULL,
                slug            TEXT UNIQUE NOT NULL,
                owner_user_id   INTEGER NOT NULL REFERENCES users(id),
                plan_id         INTEGER REFERENCES plans(id),
                billing_email   TEXT,
                gst_number      TEXT,
                created_at      INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS organization_members (
                id         SERIAL PRIMARY KEY,
                org_id     INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
                user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                role       TEXT NOT NULL DEFAULT 'member',  -- owner | admin | member
                created_at INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER)),
                UNIQUE(org_id, user_id)
            )
        """)

        # ── CREDIT SYSTEM ─────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS credit_wallets (
                id              SERIAL PRIMARY KEY,
                user_id         INTEGER REFERENCES users(id) ON DELETE CASCADE,
                org_id          INTEGER REFERENCES organizations(id) ON DELETE CASCADE,
                balance         INTEGER NOT NULL DEFAULT 0,
                total_granted   INTEGER NOT NULL DEFAULT 0,
                total_purchased INTEGER NOT NULL DEFAULT 0,
                total_used      INTEGER NOT NULL DEFAULT 0,
                last_updated    INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS credit_transactions (
                id             SERIAL PRIMARY KEY,
                wallet_id      INTEGER NOT NULL REFERENCES credit_wallets(id),
                type           TEXT NOT NULL,
                    -- MONTHLY_GRANT | ANNUAL_GRANT | CREDIT_PURCHASE
                    -- | TRANSLATION_USAGE | API_USAGE | BONUS | REFUND
                    -- | MANUAL_ADJUSTMENT | EXPIRY
                amount         INTEGER NOT NULL,
                balance_after  INTEGER NOT NULL,
                ref_id         TEXT,
                description    TEXT,
                expires_at     INTEGER,
                created_at     INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── API KEYS ──────────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS api_keys (
                key                TEXT PRIMARY KEY,
                name               TEXT NOT NULL DEFAULT 'My Key',
                user_id            INTEGER REFERENCES users(id) ON DELETE CASCADE,
                org_id             INTEGER REFERENCES organizations(id) ON DELETE CASCADE,
                is_active          INTEGER NOT NULL DEFAULT 1,
                rate_limit_per_min INTEGER NOT NULL DEFAULT 60,
                last_used_at       INTEGER,
                created_at         INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)
        cursor.execute("ALTER TABLE api_keys DROP COLUMN IF EXISTS credits")

        # ── TRANSLATION HISTORY ───────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS translation_history (
                id              SERIAL PRIMARY KEY,
                user_id         INTEGER REFERENCES users(id) ON DELETE SET NULL,
                org_id          INTEGER REFERENCES organizations(id) ON DELETE SET NULL,
                source_lang     TEXT NOT NULL,
                target_lang     TEXT NOT NULL,
                input_chars     INTEGER NOT NULL DEFAULT 0,
                output_chars    INTEGER NOT NULL DEFAULT 0,
                credits_charged INTEGER NOT NULL DEFAULT 0,
                model           TEXT NOT NULL DEFAULT 'indictrans2-en-indic-dist-200M',
                processing_ms   INTEGER,
                is_saved        INTEGER NOT NULL DEFAULT 0,
                status          TEXT NOT NULL DEFAULT 'success',
                created_at      INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── USAGE LOGS (AI inference telemetry) ───────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usage_logs (
                id                     SERIAL PRIMARY KEY,
                user_id                INTEGER REFERENCES users(id) ON DELETE SET NULL,
                org_id                 INTEGER REFERENCES organizations(id) ON DELETE SET NULL,
                api_key                TEXT,
                model                  TEXT NOT NULL DEFAULT 'indictrans2-en-indic-dist-200M',
                source_lang            TEXT NOT NULL,
                target_lang            TEXT NOT NULL,
                input_tokens           INTEGER NOT NULL DEFAULT 0,
                output_tokens          INTEGER NOT NULL DEFAULT 0,
                total_tokens           INTEGER NOT NULL DEFAULT 0,
                credits_charged        INTEGER NOT NULL DEFAULT 0,
                cost_inr               REAL,
                processing_ms          INTEGER,
                time_to_first_token_ms INTEGER,
                finish_reason          TEXT NOT NULL DEFAULT 'complete',
                status                 TEXT NOT NULL DEFAULT 'success',
                error_message          TEXT,
                created_at             INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── PAYMENT EVENTS (replaces processed_payments) ──────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payment_events (
                id              SERIAL PRIMARY KEY,
                payment_id      TEXT UNIQUE NOT NULL,
                order_id        TEXT,
                event_type      TEXT NOT NULL DEFAULT 'payment.captured',
                amount_inr      INTEGER,
                api_key         TEXT,
                wallet_id       INTEGER REFERENCES credit_wallets(id),
                credits_granted INTEGER NOT NULL DEFAULT 0,
                idempotency_key TEXT UNIQUE,
                raw_payload     TEXT,
                created_at      INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── PASSWORD RESET ────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                id         SERIAL PRIMARY KEY,
                user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at INTEGER NOT NULL,
                used       INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── NOTIFICATIONS ─────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id         SERIAL PRIMARY KEY,
                user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                type       TEXT NOT NULL,
                title      TEXT NOT NULL,
                body       TEXT,
                is_read    INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── ADMIN SUPPORT NOTES ───────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS support_notes (
                id             SERIAL PRIMARY KEY,
                admin_user_id  INTEGER NOT NULL REFERENCES users(id),
                target_user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                target_org_id  INTEGER REFERENCES organizations(id) ON DELETE CASCADE,
                note           TEXT NOT NULL,
                created_at     INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── ADMIN AUDIT LOG ───────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS admin_audit_logs (
                id             SERIAL PRIMARY KEY,
                admin_user_id  INTEGER NOT NULL REFERENCES users(id),
                action         TEXT NOT NULL,
                target_type    TEXT NOT NULL,  -- user | org | wallet | subscription | api_key
                target_id      INTEGER,
                before_value   TEXT,
                after_value    TEXT,
                notes          TEXT,
                created_at     INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── REFERRALS (stub — Phase 6) ────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS referrals (
                id               SERIAL PRIMARY KEY,
                referrer_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                referred_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                referral_code    TEXT NOT NULL,
                bonus_credits    INTEGER NOT NULL DEFAULT 0,
                status           TEXT NOT NULL DEFAULT 'pending',  -- pending | credited | expired
                created_at       INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)
        # A code belongs to a referrer and may be redeemed many times; a user
        # may only be referred once. Remove the original one-use-code constraint
        # for databases initialized by older versions of this schema.
        cursor.execute("ALTER TABLE referrals DROP CONSTRAINT IF EXISTS referrals_referral_code_key")
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS referrals_referred_user_unique
            ON referrals (referred_user_id) WHERE referred_user_id IS NOT NULL
        """)

        # ── DOCUMENTS (stub — Phase 4) ────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id            SERIAL PRIMARY KEY,
                user_id       INTEGER REFERENCES users(id) ON DELETE SET NULL,
                org_id        INTEGER REFERENCES organizations(id) ON DELETE SET NULL,
                original_name TEXT NOT NULL,
                file_type     TEXT NOT NULL,  -- txt | docx | pdf
                storage_key   TEXT,
                status        TEXT NOT NULL DEFAULT 'pending',
                created_at    INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS document_jobs (
                id                SERIAL PRIMARY KEY,
                document_id       INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                target_lang       TEXT NOT NULL,
                status            TEXT NOT NULL DEFAULT 'queued',  -- queued | processing | complete | failed
                estimated_credits INTEGER,
                credits_charged   INTEGER,
                output_key        TEXT,
                error_message     TEXT,
                started_at        INTEGER,
                completed_at      INTEGER,
                created_at        INTEGER NOT NULL DEFAULT (CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
            )
        """)

        # ── LEGACY translation_logs (kept for backward compat) ────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS translation_logs (
                id               SERIAL PRIMARY KEY,
                api_key          TEXT NOT NULL,
                source_lang      TEXT NOT NULL,
                target_lang      TEXT NOT NULL,
                chars_translated INTEGER NOT NULL,
                timestamp        INTEGER NOT NULL,
                tags             TEXT
            )
        """)

        # ── INDEXES ───────────────────────────────────────────────────────────
        for idx_sql in [
            "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)",
            "CREATE INDEX IF NOT EXISTS idx_api_keys_user_id ON api_keys(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_api_keys_org_id ON api_keys(org_id)",
            "CREATE INDEX IF NOT EXISTS idx_credit_wallets_user_id ON credit_wallets(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_credit_wallets_org_id ON credit_wallets(org_id)",
            "CREATE INDEX IF NOT EXISTS idx_credit_transactions_wallet_id ON credit_transactions(wallet_id)",
            "CREATE INDEX IF NOT EXISTS idx_credit_transactions_created_at ON credit_transactions(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_subscriptions_user_id ON subscriptions(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_subscriptions_status ON subscriptions(status)",
            "CREATE INDEX IF NOT EXISTS idx_translation_history_user_id ON translation_history(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_translation_history_created_at ON translation_history(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_usage_logs_user_id ON usage_logs(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_usage_logs_created_at ON usage_logs(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_usage_logs_api_key_created_at ON usage_logs(api_key, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_payment_events_payment_id ON payment_events(payment_id)",
            "CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON notifications(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_translation_logs_api_key ON translation_logs(api_key)",
            "CREATE INDEX IF NOT EXISTS idx_translation_logs_timestamp ON translation_logs(timestamp)",
        ]:
            cursor.execute(idx_sql)

        # ── SEED PLANS ────────────────────────────────────────────────────────
        cursor.execute("SELECT COUNT(*) FROM plans")
        if cursor.fetchone()[0] == 0:
            _now = int(time.time())

            cursor.executemany("""
                INSERT INTO plans
                    (
                        slug,
                        name,
                        subscription_type,
                        billing_cycle,
                        price_inr,
                        annual_equivalent_inr,
                        annual_discount_pct,
                        monthly_credits,
                        purchased_credits_validity_days,
                        is_active,
                        sort_order,
                        created_at
                    )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, 1, %s, %s
                )
            """, [

                # ==============================================================
                # PERSONAL — FREE
                # ==============================================================

                (
                    "basic_monthly",
                    "Basic",
                    "personal",
                    "monthly",
                    0,
                    None,
                    0,
                    10_000,
                    365,
                    0,
                    _now
                ),

                # ==============================================================
                # PERSONAL — MONTHLY
                # ==============================================================

                (
                    "starter_monthly",
                    "Starter",
                    "personal",
                    "monthly",
                    99,
                    None,
                    0,
                    100_000,
                    365,
                    1,
                    _now
                ),

                (
                    "plus_monthly",
                    "Plus",
                    "personal",
                    "monthly",
                    199,
                    None,
                    0,
                    300_000,
                    365,
                    2,
                    _now
                ),

                (
                    "pro_monthly",
                    "Pro",
                    "personal",
                    "monthly",
                    399,
                    None,
                    0,
                    750_000,
                    365,
                    3,
                    _now
                ),

                # ==============================================================
                # PERSONAL — ANNUAL
                # ~20% DISCOUNT
                # ==============================================================

                (
                    "starter_annual",
                    "Starter",
                    "personal",
                    "annual",
                    950,
                    79,
                    20,
                    100_000,
                    365,
                    4,
                    _now
                ),

                (
                    "plus_annual",
                    "Plus",
                    "personal",
                    "annual",
                    1_900,
                    158,
                    20,
                    300_000,
                    365,
                    5,
                    _now
                ),

                (
                    "pro_annual",
                    "Pro",
                    "personal",
                    "annual",
                    3_800,
                    317,
                    20,
                    750_000,
                    365,
                    6,
                    _now
                ),

                # ==============================================================
                # BUSINESS — MONTHLY
                # ==============================================================

                (
                    "business_starter_monthly",
                    "Business Starter",
                    "business",
                    "monthly",
                    2_999,
                    None,
                    0,
                    5_000_000,
                    365,
                    10,
                    _now
                ),

                (
                    "business_monthly",
                    "Business",
                    "business",
                    "monthly",
                    5_999,
                    None,
                    0,
                    15_000_000,
                    365,
                    11,
                    _now
                ),

                (
                    "business_pro_monthly",
                    "Business Pro",
                    "business",
                    "monthly",
                    9_999,
                    None,
                    0,
                    40_000_000,
                    365,
                    12,
                    _now
                ),

                # ==============================================================
                # BUSINESS — ANNUAL
                # 20% DISCOUNT
                # ==============================================================

                (
                    "business_starter_annual",
                    "Business Starter",
                    "business",
                    "annual",
                    28_800,
                    2_400,
                    20,
                    5_000_000,
                    365,
                    13,
                    _now
                ),

                (
                    "business_annual",
                    "Business",
                    "business",
                    "annual",
                    57_600,
                    4_800,
                    20,
                    15_000_000,
                    365,
                    14,
                    _now
                ),

                (
                    "business_pro_annual",
                    "Business Pro",
                    "business",
                    "annual",
                    96_000,
                    8_000,
                    20,
                    40_000_000,
                    365,
                    15,
                    _now
                ),

                # ==============================================================
                # ENTERPRISE
                # ==============================================================
                # Price = 0 means "Contact Sales / Custom Pricing".
                # monthly_credits = 0 means credits are configured separately.

                (
                    "enterprise",
                    "Enterprise",
                    "enterprise",
                    "monthly",
                    0,
                    None,
                    0,
                    0,
                    365,
                    20,
                    _now
                ),
            ])

        # Keep installations created before the free tier was enabled aligned
        # with the public pricing page.
        cursor.execute("UPDATE plans SET price_inr = 0, is_active = 1 WHERE slug = 'basic_monthly'")

        # ── DEV SEED ──────────────────────────────────────────────────────────
        if not IS_PROD and os.environ.get("SEED_TEST_KEY", "true").lower() == "true":
            cursor.execute("""
                INSERT INTO api_keys (key, name, is_active, created_at)
                VALUES ('test_key_123', 'Dev Test Key', 1, CAST(EXTRACT(EPOCH FROM NOW()) AS INTEGER))
                ON CONFLICT (key) DO NOTHING
            """)
        conn.commit()
        conn.close()
    except Exception as e:
        print("Database initialization failed")
        raise

def expire_due_subscriptions() -> int:
    """Mark elapsed subscription periods expired without touching wallet credits."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE subscriptions
               SET status = 'expired', updated_at = %s
               WHERE status = 'active' AND current_period_end <= %s""",
            (int(time.time()), int(time.time())),
        )
        expired = cursor.rowcount
        conn.commit()
        return expired
    finally:
        conn.close()


def privacy_maintenance():
    conn = get_db_connection()
    try:
        result = run_retention(conn)
        conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


async def subscription_maintenance_loop():
    """Run expiry checks in the single API worker without granting unpaid renewals."""
    while True:
        try:
            expired = await asyncio.to_thread(expire_due_subscriptions)
            await asyncio.to_thread(privacy_maintenance)
            if expired:
                print(f"Expired {expired} elapsed subscription(s).")
        except Exception as e:
            print(f"Subscription maintenance failed: {e}")
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_public_privacy_configuration(IS_PROD)
    print("Initializing Database...")
    init_db()
    maintenance_task = asyncio.create_task(subscription_maintenance_loop())
    try:
        yield
    finally:
        maintenance_task.cancel()
        with suppress(asyncio.CancelledError):
            await maintenance_task
        print("Shutting down...")


ALGORITHM = "HS256"
security = HTTPBearer(auto_error=False)

def verify_password(plain_password, hashed_password):
    return bcrypt.checkpw(plain_password.encode('utf-8')[:72], hashed_password.encode('utf-8'))

def get_password_hash(password: str):
    # bcrypt limits passwords to 72 bytes, so we truncate to prevent ValueError crashes
    return bcrypt.hashpw(password.encode('utf-8')[:72], bcrypt.gensalt()).decode('utf-8')

def create_access_token(data: dict):
    to_encode = data.copy()
    to_encode.update({"exp": time.time() + 86400 * 7}) # 7 days
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

_cors_raw = os.environ.get("ALLOWED_ORIGINS", "*").strip()
ALLOWED_ORIGINS = [o.strip() for o in _cors_raw.split(",") if o.strip()] if _cors_raw != "*" else ["*"]

app = FastAPI(
    title="IndicSetu API",
    description="Indic language translation API powered by IndicTrans2. OpenAPI at /docs.",
    lifespan=lifespan,
)

@app.middleware("http")
async def privacy_response_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith(("/auth", "/v1", "/user", "/api_keys")):
        response.headers["Cache-Control"] = "no-store"
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Model handles — populated during startup.
en_indic_tokenizer = None
en_indic_model = None
indic_en_tokenizer = None
indic_en_model = None
indic_indic_tokenizer = None
indic_indic_model = None
ip = None

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "indicsetu",
        "env": APP_ENV,
        "models_loaded": en_indic_model is not None,
    }

stripe.api_key = os.environ.get("STRIPE_SECRET_KEY")
if not stripe.api_key:
    print("WARNING: STRIPE_SECRET_KEY not set. Billing is disabled.")

class TranslateRequest(BaseModel):
    text: str = Field(..., max_length=5000)
    sourceLang: str = "auto"
    targetLang: str
    preserveEntities: List[str] = Field(default_factory=list)

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
INFERENCE_MAX_CONCURRENCY = max(1, int(os.environ.get("INFERENCE_MAX_CONCURRENCY", "1")))
inference_semaphore = BoundedSemaphore(INFERENCE_MAX_CONCURRENCY)
metrics_lock = Lock()
inference_metrics = {"requests": 0, "failures": 0, "processing_ms": 0, "rejected": 0}
print(f"Using device: {DEVICE}")

# Load all translation models
print(f"Loading translation models (en-indic, indic-en, indic-indic)...")
print("  (First run downloads from Hugging Face; leave this running — Ctrl+C restarts from cache.)")
try:
    hf_token = os.environ.get("HF_TOKEN")

    en_indic_tokenizer = load_tokenizer(EN_INDIC_MODEL, revision=EN_INDIC_REVISION, token=hf_token)
    en_indic_model = load_model(EN_INDIC_MODEL, revision=EN_INDIC_REVISION, token=hf_token).to(DEVICE)
    en_indic_model.eval()

    indic_en_tokenizer = load_tokenizer(INDIC_EN_MODEL, revision=INDIC_EN_REVISION, token=hf_token)
    indic_en_model = load_model(INDIC_EN_MODEL, revision=INDIC_EN_REVISION, token=hf_token).to(DEVICE)
    indic_en_model.eval()

    indic_indic_tokenizer = load_tokenizer(INDIC_INDIC_MODEL, revision=INDIC_INDIC_REVISION, token=hf_token)
    indic_indic_model = load_model(INDIC_INDIC_MODEL, revision=INDIC_INDIC_REVISION, token=hf_token).to(DEVICE)
    indic_indic_model.eval()

    ip = IndicProcessor(inference=True)
except Exception as e:
    print(f"ERROR: Failed to load translation models: {e}")
    print("  Tip: clear stale HF locks with: find ~/.cache/huggingface -name '*.lock' -delete")
    raise

# Lightweight Keyword Classifier for Data Structuring (Replacing HuggingFace model due to download timeout)
print("Loading keyword classifier...")
CLASSIFIER_CATEGORIES = ["Crop Disease", "Livestock Issue", "Weather/Climate", "Market Price", "General Inquiry", "Pest Control"]

def classify_text(text: str) -> str:
    text = text.lower()
    if any(word in text for word in ["cow", "milk", "cattle", "goat", "chicken", "livestock", "animal"]):
        return "Livestock Issue"
    if any(word in text for word in ["disease", "rot", "spots", "fungus", "wilt", "sick"]):
        return "Crop Disease"
    if any(word in text for word in ["weather", "rain", "sun", "cloud", "temperature", "forecast", "monsoon"]):
        return "Weather/Climate"
    if any(word in text for word in ["price", "market", "cost", "sell", "buy", "rupees"]):
        return "Market Price"
    if any(word in text for word in ["pest", "insect", "bug", "locust", "spray"]):
        return "Pest Control"
    return "General Inquiry"

def verify_api_key(
    x_api_key: str = Header(None),
    x_app_secret: str = Header(None),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    # Optional mobile bypass — only when MOBILE_APP_SECRET is configured (never a hardcoded default)
    if not IS_PROD and MOBILE_APP_SECRET and x_app_secret and hmac.compare_digest(x_app_secret, MOBILE_APP_SECRET):
        return {"key": "mobile-app", "name": "Mobile App", "credits": 999999999, "is_active": 1}

    if token:
        try:
            payload = jwt.decode(token.credentials, SECRET_KEY, algorithms=[ALGORITHM])
            user_id = payload.get("sub")
            # JWT may use playground translate without burning an API key — limited to authenticated dashboard users
            if user_id and not IS_PROD:
                get_processing_user(get_current_user(token))
                return {"key": f"user-{user_id}", "name": f"User {user_id}", "credits": 999999999, "is_active": 1, "user_id": user_id}
        except Exception:
            pass

    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing API Key")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name, is_active, user_id, org_id FROM api_keys WHERE key = %s", (x_api_key,))
    result = cursor.fetchone()
    if not result:
        conn.close()
        raise HTTPException(status_code=401, detail="Invalid API Key")
    if not result[1]:  # is_active
        conn.close()
        raise HTTPException(status_code=401, detail="API key has been disabled")
    try:
        ensure_processing_allowed(conn, user_id=result[2], org_id=result[3])
    except Exception:
        conn.close()
        raise
    cursor.execute(
        "UPDATE api_keys SET last_used_at = %s WHERE key = %s",
        (int(time.time()), x_api_key)
    )
    conn.commit()
    conn.close()
    return {"key": x_api_key, "name": result[0], "is_active": bool(result[1])}

def get_current_user(token: HTTPAuthorizationCredentials = Depends(security)):
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT role FROM users WHERE id = %s AND account_closed=FALSE", (int(payload["sub"]),))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(401, "Account is unavailable")
            payload["role"] = row[0]
        finally:
            conn.close()
        return payload
    except Exception as e:
        print(f"JWT Validation Error: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")

def get_current_admin(token: HTTPAuthorizationCredentials = Depends(security)):
    user = get_current_user(token)
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user

app.include_router(privacy_router(get_db_connection, get_current_user, get_current_admin))
app.include_router(incident_router(get_db_connection, get_current_admin))

def get_processing_user(user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    try:
        ensure_processing_allowed(conn, user_id=int(user["sub"]))
    finally:
        conn.close()
    return user

@app.get("/v1/admin/metrics")
def v1_admin_metrics(admin: dict = Depends(get_current_admin)):
    with metrics_lock:
        requests = inference_metrics["requests"]
        return {"inference_max_concurrency": INFERENCE_MAX_CONCURRENCY,
                "inference_in_flight": INFERENCE_MAX_CONCURRENCY - inference_semaphore._value,
                "requests": requests, "failures": inference_metrics["failures"],
                "rejected": inference_metrics["rejected"],
                "average_processing_ms": round(inference_metrics["processing_ms"] / requests, 2) if requests else 0}

class AuthRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=8, max_length=128)
    referral_code: Optional[str] = None

class RegistrationRequest(AuthRequest):
    privacy_acknowledged: bool = False
    notice_version: str = ""
    adult_confirmed: bool = False

@app.post("/auth/register")
def register_user(req: RegistrationRequest):
    if not req.privacy_acknowledged or req.notice_version != NOTICE_VERSION:
        raise HTTPException(422, "Read and acknowledge the current privacy notice before registering")
    if os.environ.get("PRIVACY_ADULT_ONLY", "true").lower() == "true" and not req.adult_confirmed:
        raise HTTPException(422, "Adult eligibility confirmation is required")
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE email = %s", (req.email,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")
    
    role = "developer"

    cursor.execute(
        "INSERT INTO users (email, password_hash, role) VALUES (%s, %s, %s) RETURNING id",
        (req.email, get_password_hash(req.password), role)
    )
    row = cursor.fetchone()
    user_id = row[0] if row else None
    
    if user_id:
        record_acknowledgment(cursor, user_id)
        cursor.execute("UPDATE users SET adult_confirmed=%s WHERE id=%s", (req.adult_confirmed,user_id))
        wallet = _get_or_create_wallet(conn, user_id=user_id)
        
        referrer_id = None
        referral_code = req.referral_code.strip().upper() if req.referral_code else None
        if referral_code:
            cursor.execute("SELECT id FROM users WHERE referral_code = %s", (referral_code,))
            res = cursor.fetchone()
            if res:
                referrer_id = res[0]
                
        if referrer_id:
            # Referral logic
            _grant_credits(conn, wallet["id"], 51_000, "REFERRAL_SIGNUP_BONUS", description=f"Used referral code {referral_code}")
            referrer_wallet = _get_or_create_wallet(conn, user_id=referrer_id)
            _grant_credits(conn, referrer_wallet["id"], 100_000, "REFERRAL_BONUS", description="Referral bonus")
            cursor.execute(
                "INSERT INTO referrals (referrer_user_id, referred_user_id, referral_code, bonus_credits, status) VALUES (%s, %s, %s, %s, %s)",
                (referrer_id, user_id, referral_code, 100000, 'credited')
            )
        else:
            _grant_credits(conn, wallet["id"], 1_000, "SIGNUP_BONUS", description="Welcome bonus")
        
    conn.commit()
    conn.close()

    token = create_access_token({"sub": str(user_id), "email": req.email, "role": role})
    return {"access_token": token, "token_type": "bearer", "role": role}

@app.post("/auth/login")
def login_user(req: AuthRequest):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, password_hash, role FROM users WHERE email = %s AND account_closed=FALSE", (req.email,))
    user = cursor.fetchone()
    conn.close()
    
    if not user or not verify_password(req.password, user[1]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
        
    token = create_access_token({"sub": str(user[0]), "email": req.email, "role": user[2]})
    return {"access_token": token, "token_type": "bearer", "role": user[2]}

@app.get("/auth/me")
def get_me(user: dict = Depends(get_current_user)):
    role = user.get("role", "developer")
    return {
        "id": int(user["sub"]) if str(user.get("sub", "")).isdigit() else user.get("sub"),
        "email": user.get("email"),
        "role": role,
        "is_admin": role == "admin",
    }

@app.get("/api_keys")
def list_api_keys(user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            k.key, k.name, k.is_active, k.last_used_at, k.created_at,
            COALESCE(u.total_credits, 0) + COALESCE(t.total_chars, 0) as usage,
            COALESCE(u.total_reqs, 0) + COALESCE(t.total_reqs, 0) as total_requests
        FROM api_keys k
        LEFT JOIN (
            SELECT api_key, COUNT(*) as total_reqs, SUM(credits_charged) as total_credits
            FROM usage_logs WHERE user_id = %s GROUP BY api_key
        ) u ON k.key = u.api_key
        LEFT JOIN (
            SELECT api_key, COUNT(*) as total_reqs, SUM(chars_translated) as total_chars
            FROM translation_logs GROUP BY api_key
        ) t ON k.key = t.api_key
        WHERE k.user_id = %s
    """, (user["sub"], user["sub"]))
    keys = [
        {
            "key": r[0], "name": r[1],
            "is_active": bool(r[2]), "last_used_at": r[3],
            "created_at": r[4], "usage": r[5], "total_requests": r[6]
        } for r in cursor.fetchall()
    ]
    conn.close()
    return {"api_keys": keys}

@app.post("/api_keys")
def create_api_key(user: dict = Depends(get_current_user)):
    import uuid
    new_key = f"sk_live_{uuid.uuid4().hex}"
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO api_keys (key, name, user_id, is_active, created_at) VALUES (%s, %s, %s, 1, %s)",
        (new_key, f"{user.get('email', 'Key')} Key", user["sub"], int(time.time()))
    )
    conn.commit()
    conn.close()
    return {"api_key": new_key, "name": f"{user.get('email', 'Key')} Key"}

@app.get("/pricing/plans")
def list_pricing_plans():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, slug, name, subscription_type, billing_cycle, price_inr,
               annual_equivalent_inr, annual_discount_pct, monthly_credits, is_active
        FROM plans
        WHERE is_active = 1
        ORDER BY sort_order
    """)
    plans = [
        {
            "id": r[0], "slug": r[1], "name": r[2],
            "subscription_type": r[3], "billing_cycle": r[4],
            "price_inr": r[5], "annual_equivalent_inr": r[6],
            "annual_discount_pct": r[7], "monthly_credits": r[8],
            "is_active": bool(r[9])
        } for r in cursor.fetchall()
    ]
    conn.close()
    return {"plans": plans}

class RazorpayOrderRequest(BaseModel):
    api_key: str
    plan_id: int

@app.post("/billing/razorpay/order")
def create_razorpay_order(request: RazorpayOrderRequest, user: dict = Depends(get_current_user)):
    if not razorpay_client:
        raise HTTPException(status_code=500, detail="Razorpay is not configured")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT price_inr FROM plans WHERE id = %s", (request.plan_id,))
    plan = cursor.fetchone()
    conn.close()
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
        
    order = razorpay_client.order.create({ # type: ignore
        "amount": plan[0] * 100, # convert INR to paise
        "currency": "INR",
        "receipt": f"receipt_{user['sub']}_{request.api_key[-6:]}",
        "notes": {
            "api_key": request.api_key,
            "plan_id": str(request.plan_id),
            "user_id": str(user["sub"]),
        },
    })
    return {"order_id": order["id"], "amount": order["amount"], "currency": order["currency"], "plan_id": request.plan_id}

class RazorpayVerifyRequest(BaseModel):
    api_key: str
    razorpay_payment_id: str
    razorpay_order_id: str
    razorpay_signature: str
    plan_id: int

@app.post("/billing/razorpay/verify")
def verify_razorpay_payment(request: RazorpayVerifyRequest, user: dict = Depends(get_current_user)):
    raise HTTPException(
        status_code=410,
        detail="This legacy billing endpoint is retired. Use /v1/wallet/topup/verify or /v1/subscribe.",
    )

    if not razorpay_client:
        raise HTTPException(status_code=500, detail="Razorpay is not configured")

    try:
        razorpay_client.utility.verify_payment_signature({ # type: ignore
            'razorpay_order_id': request.razorpay_order_id,
            'razorpay_payment_id': request.razorpay_payment_id,
            'razorpay_signature': request.razorpay_signature
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    # The signature proves that Razorpay signed a payment, but the order must
    # also be the exact order that this user created for this plan and API key.
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT price_inr FROM plans WHERE id = %s AND is_active = 1", (request.plan_id,))
    plan = cursor.fetchone()
    conn.close()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    try:
        order = razorpay_client.order.fetch(request.razorpay_order_id)  # type: ignore
        notes = order.get("notes") or {}
        if (
            order.get("amount") != plan[0] * 100
            or str(notes.get("user_id")) != str(user["sub"])
            or str(notes.get("plan_id")) != str(request.plan_id)
            or notes.get("api_key") != request.api_key
        ):
            raise ValueError("Payment order does not match requested credits")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid payment order")

    return _apply_credits_from_notes(
        request.api_key,
        str(user["sub"]),
        request.plan_id,
        request.razorpay_payment_id,
        request.razorpay_order_id,
    )

def _apply_credits_from_notes(api_key: str, user_id: str, plan_id: int, payment_id: str, order_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT monthly_credits FROM plans WHERE id = %s", (plan_id,))
    plan = cursor.fetchone()
    if not plan:
        conn.close()
        raise HTTPException(status_code=404, detail="Plan not found")

    credits_to_add = plan[0]

    # Confirm ownership before reserving the payment ID.
    cursor.execute(
        "SELECT 1 FROM api_keys WHERE key = %s AND user_id = %s",
        (api_key, user_id),
    )
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="API key not found or does not belong to user")

    # Reserve the payment before granting credits. This is atomic under the
    # payment_id UNIQUE constraint and prevents concurrent replay requests.
    cursor.execute(
        """INSERT INTO payment_events
               (payment_id, order_id, event_type, api_key, credits_granted, created_at)
           VALUES (%s, %s, 'payment.captured', %s, %s, %s)
           ON CONFLICT (payment_id) DO NOTHING
           RETURNING id""",
        (payment_id, order_id, api_key, credits_to_add, int(time.time()))
    )
    if cursor.fetchone() is None:
        conn.close()
        return {"status": "already_processed"}

    # Credit the api_keys.credits balance (transitional — legacy /translate billing)
    cursor.execute(
        "UPDATE api_keys SET credits = credits + %s WHERE key = %s AND user_id = %s",
        (credits_to_add, api_key, user_id)
    )
    conn.commit()
    conn.close()
    return {"status": "success", "credits_added": credits_to_add}

@app.post("/billing/razorpay/webhook")
async def razorpay_webhook(request: Request):
    """Server-side credit grant — configure this URL in the Razorpay dashboard."""
    # Wallet top-ups and subscriptions are verified through their canonical
    # endpoints. Do not let the legacy webhook credit obsolete API-key balances.
    return {"status": "ignored", "reason": "legacy billing endpoint retired"}

    if not RAZORPAY_WEBHOOK_SECRET:
        raise HTTPException(status_code=500, detail="RAZORPAY_WEBHOOK_SECRET is not configured")

    body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    expected = hmac.new(
        RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    payload = json.loads(body.decode("utf-8"))
    event = payload.get("event")
    if event not in ("payment.captured", "order.paid"):
        return {"status": "ignored", "event": event}

    payment_entity = payload.get("payload", {}).get("payment", {}).get("entity", {})
    order_entity = payload.get("payload", {}).get("order", {}).get("entity", {})
    notes = payment_entity.get("notes") or order_entity.get("notes") or {}
    api_key = notes.get("api_key")
    plan_id = notes.get("plan_id")
    user_id = notes.get("user_id")
    payment_id = payment_entity.get("id") or ""
    order_id = payment_entity.get("order_id") or order_entity.get("id") or ""

    if not api_key or not plan_id or not user_id or not payment_id:
        return {"status": "ignored", "reason": "missing_notes"}

    return _apply_credits_from_notes(api_key, user_id, int(plan_id), payment_id, order_id)

@app.post("/translate")
@app.post("/api/v1/translate")
@app.post("/api/v1/translate/batch")
def translate(request: TranslateRequest, api_auth: dict = Depends(verify_api_key)):
    """Compatibility adapter for deprecated legacy translation routes.

    Legacy clients retain their response shape, but usage is charged through
    the canonical wallet-backed `/v1/translate` flow.
    """
    if api_auth["key"] == "mobile-app":
        raise HTTPException(status_code=403, detail="Mobile bypass is not supported on legacy routes")

    if api_auth.get("user_id"):
        principal = {"user_id": int(api_auth["user_id"]), "org_id": None, "api_key": None}
    else:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, org_id FROM api_keys WHERE key = %s", (api_auth["key"],))
            owner = cursor.fetchone()
            if not owner or (not owner[0] and not owner[1]):
                raise HTTPException(status_code=401, detail="API key has no billing owner")
            principal = {"user_id": owner[0], "org_id": owner[1], "api_key": api_auth["key"]}
        finally:
            conn.close()

    result = v1_translate(
        V1TranslateRequest(
            text=request.text,
            source_lang=request.sourceLang,
            target_lang=request.targetLang,
            preserve_entities=request.preserveEntities,
        ),
        principal,
    )
    return {"translatedText": result["translated_text"]}

    api_key = api_auth["key"]
    text = request.text
    source_lang = request.sourceLang
    target_lang = request.targetLang
    preserve_entities = request.preserveEntities.copy()

    if not text or not source_lang or not target_lang:
        raise HTTPException(status_code=400, detail="Missing text, sourceLang, or targetLang")

    # Credit check — mobile/dev bypass keys have credits=999999999
    credits = api_auth.get("credits", 0)
    if credits < len(text):
        raise HTTPException(status_code=402, detail="Insufficient credits. Please top up or upgrade your plan.")

    if source_lang == "auto":
        try:
            detected_iso = detect(text)
            source_lang = LANGDETECT_TO_FLORES.get(detected_iso, "eng_Latn")
            print(f"Auto-detected language: {detected_iso} -> {source_lang}")
        except LangDetectException:
            print("Failed to auto-detect language, defaulting to eng_Latn")
            source_lang = "eng_Latn"

    # Auto-detect entities using SpaCy if translating from English
    entity_set = set(preserve_entities)
    if nlp is not None and source_lang == "eng_Latn":
        doc = nlp(text)
        for ent in doc.ents:
            if ent.label_ in ["ORG", "PRODUCT", "PERSON"]:
                if ent.text not in entity_set:
                    entity_set.add(ent.text)
                    preserve_entities.append(ent.text)

    # Auto-detect emojis to preserve
    for em in emoji.emoji_list(text):
        em_text = em['emoji']
        if em_text not in entity_set:
            entity_set.add(em_text)
            preserve_entities.append(em_text)

    # Sort entities by length descending to avoid partial overlap replacements
    # (e.g. replacing "Tech" before "TechCrunch")
    preserve_entities.sort(key=len, reverse=True)

    # Mask entities to prevent translation — single-pass regex for O(L) instead of O(E*L)
    if preserve_entities:
        entity_pattern = re.compile('|'.join(re.escape(e) for e in preserve_entities))
        entity_to_idx = {e: i for i, e in enumerate(preserve_entities)}
        text = entity_pattern.sub(lambda m: f"[[{entity_to_idx[m.group(0)]}]]", text)

    # print(f"Translating: '{text}' from {source_lang} to {target_lang}")

    try:
        lines = text.split('\n')
        lines_to_translate = [line for line in lines if line.strip()]

        def _run_model(lines_batch, src, tgt, tok, mod):
            if tok is None or mod is None:
                raise HTTPException(status_code=500, detail="Translation models are not loaded.")
            
            global ip
            if ip is None:
                ip = IndicProcessor(inference=True)
            
            if not lines_batch: return []
            batch = ip.preprocess_batch(lines_batch, src_lang=src, tgt_lang=tgt)
            inputs = tok(batch, truncation=True, padding="longest", return_tensors="pt").to(DEVICE)
            with torch.no_grad():
                generated_tokens = mod.generate(**inputs, use_cache=False, min_length=0, max_length=512, num_beams=4, repetition_penalty=1.2)
            decoded = tok.batch_decode(generated_tokens, skip_special_tokens=True, clean_up_tokenization_spaces=True)
            return ip.postprocess_batch(decoded, lang=tgt)

        result = []
        if lines_to_translate:
            if source_lang == "eng_Latn":
                result = _run_model(lines_to_translate, source_lang, target_lang, en_indic_tokenizer, en_indic_model)
            else:
                raise HTTPException(status_code=400, detail="Only English to Indic translations are supported by this model.")
            
            # Map back to original lines to preserve empty lines
            translated_lines = []
            res_idx = 0
            for line in lines:
                if line.strip():
                    translated_lines.append(result[res_idx])
                    res_idx += 1
                else:
                    translated_lines.append(line)

            translated_text = '\n'.join(translated_lines)
        else:
            translated_text = text
        
        # Unmask entities
        # The translation model sometimes misses closing brackets for placeholders (e.g., outputs `[[0]` instead of `[[0]]`).
        # We use a regex to robustly find and replace the placeholders, allowing for variations in brackets and spacing.
        for i, entity in enumerate(preserve_entities):
            # Matches at least one '[' followed by optional spaces, the index 'i', and at least one ']'
            pattern = r'\[+\s*' + str(i) + r'\s*\]+'
            # The lambda is used so that escape characters in 'entity' aren't interpreted as group references
            translated_text = re.sub(pattern, lambda m: entity, translated_text)
            
        # AI Data Structuring
        structured_tags = {}
        try:
            # Classify the English text (either source or target)
            english_text = text if source_lang == "eng_Latn" else translated_text
            
            # Run lightweight keyword classification
            structured_tags["topic"] = classify_text(english_text)
            
            # Extract entities with SpaCy
            if nlp is not None:
                doc = nlp(english_text)
                entities = [ent.text for ent in doc.ents if ent.label_ in ["ORG", "PRODUCT", "LOC", "GPE", "PERSON", "DATE"]]
                if entities:
                    structured_tags["entities"] = list(set(entities))
        except Exception as e:
            print(f"Structuring failed: {e}")
            
        # Log translation and tags for billing/analytics
        chars = len(text)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO translation_logs (api_key, source_lang, target_lang, chars_translated, timestamp, tags)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (api_key, source_lang, target_lang, chars, int(time.time()), json.dumps(structured_tags)))
        
        # Deduct credits from api_keys.credits (legacy billing — new wallet billing is in /v1/translate)
        cursor.execute(
            "UPDATE api_keys SET credits = credits - %s WHERE key = %s",
            (chars, api_key)
        )
        conn.commit()
        conn.close()

        return {"translatedText": translated_text}
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Translation failed. Please try again or contact support.")

@app.get("/analytics")
def get_analytics(admin: dict = Depends(get_current_admin)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Total translations and total characters
    cursor.execute("SELECT COUNT(*), COALESCE(SUM(chars_translated), 0) FROM translation_logs")
    row = cursor.fetchone()
    total_translations = row[0] if row else 0
    total_characters = row[1] if row else 0
    
    # 2. Aggregate topics at the DB level using JSON_EXTRACT (SQLite 3.38+)
    cursor.execute("""
        SELECT JSON_EXTRACT(tags, '$.topic') as topic, COUNT(*) as cnt
        FROM translation_logs
        WHERE tags IS NOT NULL AND JSON_EXTRACT(tags, '$.topic') IS NOT NULL
        GROUP BY topic
        ORDER BY cnt DESC
    """)
    topics_sorted = [{"name": r[0], "value": r[1]} for r in cursor.fetchall()]
    
    # 3. Entity aggregation still requires Python (JSON arrays can't be unnested in SQLite)
    # but we limit the scan to the last 10,000 rows for bounded memory usage
    cursor.execute("""
        SELECT tags FROM translation_logs
        WHERE tags IS NOT NULL AND JSON_EXTRACT(tags, '$.entities') IS NOT NULL
        ORDER BY id DESC LIMIT 10000
    """)
    entities_count: dict[str, int] = {}
    for row in cursor.fetchall():
        try:
            entities = json.loads(row[0]).get("entities", [])
            for ent in entities:
                entities_count[ent] = entities_count.get(ent, 0) + 1
        except (json.JSONDecodeError, AttributeError):
            continue
            
    conn.close()
    
    entities_sorted = [{"name": k, "value": v} for k, v in sorted(entities_count.items(), key=lambda item: item[1], reverse=True)]
    
    return {
        "total_translations": total_translations,
        "total_characters": total_characters,
        "topics": topics_sorted,
        "entities": entities_sorted[:10]
    }

@app.get("/user/analytics")
def get_user_analytics(user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT key FROM api_keys WHERE user_id = %s", (user["sub"],))
    keys = [r[0] for r in cursor.fetchall()]
    
    if not keys:
        conn.close()
        return {"total_requests": 0, "total_chars": 0, "history": []}
        
    placeholders = ','.join('%s' * len(keys))
    
    cursor.execute(f"SELECT COUNT(*), SUM(chars_translated) FROM translation_logs WHERE api_key IN ({placeholders})", keys)
    total_reqs, total_chars = cursor.fetchone()
    
    cursor.execute(f"""
        SELECT date(timestamp, 'unixepoch') as d, COUNT(*), SUM(chars_translated)
        FROM translation_logs 
        WHERE api_key IN ({placeholders})
        GROUP BY d
        ORDER BY d ASC
        LIMIT 30
    """, keys)
    history = [{"date": r[0], "requests": r[1], "chars": r[2]} for r in cursor.fetchall()]
    
    conn.close()
    return {"total_requests": total_reqs or 0, "total_chars": total_chars or 0, "history": history}

@app.get("/user/logs")
def get_user_logs(
    source_lang: Optional[str] = None,
    target_lang: Optional[str] = None,
    api_key: Optional[str] = None,
    start_date: Optional[int] = None,
    end_date: Optional[int] = None,
    user: dict = Depends(get_current_user)
):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT key FROM api_keys WHERE user_id = %s", (user["sub"],))
    keys = [r[0] for r in cursor.fetchall()]
    
    if api_key:
        if api_key not in keys:
            conn.close()
            return {"logs": []}
        keys = [api_key]
        
    if not keys:
        conn.close()
        return {"logs": []}
        
    placeholders = ','.join('%s' * len(keys))
    query = f"""
        SELECT timestamp, api_key, source_lang, target_lang, chars_translated
        FROM translation_logs 
        WHERE api_key IN ({placeholders})
    """
    params = list(keys)
    
    if source_lang:
        query += " AND source_lang = %s"
        params.append(source_lang)
    if target_lang:
        query += " AND target_lang = %s"
        params.append(target_lang)
    if start_date:
        query += " AND timestamp >= %s"
        params.append(start_date)
    if end_date:
        # Include the whole end day if needed, but since it's just a timestamp, we trust the client
        query += " AND timestamp <= %s"
        params.append(end_date)
        
    query += " ORDER BY timestamp DESC LIMIT 100"
    
    cursor.execute(query, params)
    
    logs = [{"timestamp": r[0], "api_key": r[1], "source_lang": r[2], "target_lang": r[3], "chars": r[4]} for r in cursor.fetchall()]
    conn.close()
    return {"logs": logs}


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  STEP 1 — TranslationService                                            ║
# ║  Wraps _run_model; adds timing + char counts for telemetry              ║
# ╚══════════════════════════════════════════════════════════════════════════╝

class TranslationService:
    """Thin wrapper around the IndicTrans2 inference stack.
    Returns a structured result dict so all callers get consistent telemetry."""

    def translate(self, *args, **kwargs) -> dict:
        if not inference_semaphore.acquire(blocking=False):
            with metrics_lock:
                inference_metrics["rejected"] += 1
            raise HTTPException(status_code=429, detail="Translation service is busy. Please retry shortly.")
        try:
            result = self._translate(*args, **kwargs)
            with metrics_lock:
                inference_metrics["requests"] += 1
                inference_metrics["processing_ms"] += result["processing_ms"]
            return result
        except Exception:
            with metrics_lock:
                inference_metrics["failures"] += 1
            raise
        finally:
            inference_semaphore.release()

    def _translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        preserve_entities: list | None = None,
        preserve_technical_terms: bool = True,
        mixed_language_support: bool = True,
    ) -> dict:
        if not text.strip():
            return {
                "translated_text": text,
                "input_chars": 0,
                "output_chars": 0,
                "processing_ms": 0,
                "model": "none",
                "finish_reason": "empty",
            }

        if target_lang not in LANGDETECT_TO_FLORES.values():
            raise HTTPException(status_code=422, detail="Unsupported target language")
        if source_lang != "auto" and source_lang not in LANGDETECT_TO_FLORES.values():
            raise HTTPException(status_code=422, detail="Unsupported source language")
        t0 = time.monotonic()

        # Processor keeps placeholder state: isolate it per request.
        processor = IndicProcessor(inference=True)

        def _run(batch, src, tgt):
            if src == "eng_Latn":
                model, tokenizer = en_indic_model, en_indic_tokenizer
                model_name = EN_INDIC_MODEL
            elif tgt == "eng_Latn":
                model, tokenizer = indic_en_model, indic_en_tokenizer
                model_name = INDIC_EN_MODEL
            else:
                model, tokenizer = indic_indic_model, indic_indic_tokenizer
                model_name = INDIC_INDIC_MODEL
                
            if tokenizer is None or model is None:
                raise HTTPException(status_code=500, detail=f"Model {model_name} is not loaded.")
                
            if not batch:
                return [], model_name
            preprocessed = processor.preprocess_batch(batch, src_lang=src, tgt_lang=tgt)
            inputs = tokenizer(
                preprocessed, truncation=False, padding="longest", return_tensors="pt"
            ).to(DEVICE)
            if inputs["input_ids"].shape[1] > 512:
                raise HTTPException(status_code=422, detail="Translation segment exceeds model token limit; split the input.")
            with torch.no_grad():
                generated = model.generate(
                    **inputs, use_cache=False, min_length=0,
                    max_length=512, num_beams=4, repetition_penalty=1.2,
                )
            decoded = tokenizer.batch_decode(
                generated, skip_special_tokens=True, clean_up_tokenization_spaces=True
            )
            return processor.postprocess_batch(decoded, lang=tgt), model_name

        def identify(value):
            try:
                guesses = detect_langs(value)
                minimum = float(os.environ.get("TRANSLATION_LID_MIN_CONFIDENCE", "0.85"))
                return LANGDETECT_TO_FLORES.get(guesses[0].lang) if guesses and guesses[0].prob >= minimum else None
            except LangDetectException:
                return None

        routed = translate_segments(
            text, source_lang, target_lang, identify, _run,
            terms=tuple(DEFAULT_TERMS if preserve_technical_terms else ()) + tuple(preserve_entities or ()),
            mixed=mixed_language_support,
        )
        translated_text = routed["translated_text"]

        processing_ms = int((time.monotonic() - t0) * 1000)
        return {
            "translated_text": translated_text,
            "input_chars": len(text),
            "output_chars": len(translated_text),
            "processing_ms": processing_ms,
            "model": routed["model"],
            "finish_reason": routed["finish_reason"],
            "detected_languages": routed["detected_languages"],
            "warnings": routed["warnings"],
        }


translation_service = TranslationService()


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  STEP 2 — Credit Ledger Helpers                                         ║
# ║  All wallet mutations MUST go through these functions                   ║
# ╚══════════════════════════════════════════════════════════════════════════╝

def _get_or_create_wallet(conn, user_id: int | None = None, org_id: int | None = None) -> dict:
    """Return the wallet row for a user or org, creating it if it doesn't exist."""
    cursor = conn.cursor()
    if org_id:
        cursor.execute("SELECT id, balance FROM credit_wallets WHERE org_id = %s", (org_id,))
    else:
        cursor.execute("SELECT id, balance FROM credit_wallets WHERE user_id = %s", (user_id,))
    row = cursor.fetchone()
    if row:
        return {"id": row[0], "balance": row[1]}
    # Create
    cursor.execute(
        "INSERT INTO credit_wallets (user_id, org_id, balance, last_updated) VALUES (%s, %s, 0, %s) RETURNING id",
        (user_id, org_id, int(time.time())),
    )
    return {"id": cursor.fetchone()[0], "balance": 0}


def _grant_credits(
    conn,
    wallet_id: int,
    amount: int,
    tx_type: str,
    ref_id: str | None = None,
    description: str | None = None,
    expires_at: int | None = None,
) -> int:
    """Add credits to a wallet. Records a credit_transaction row. Returns new balance."""
    cursor = conn.cursor()
    cursor.execute(
        """UPDATE credit_wallets
           SET balance = balance + %s, total_granted = total_granted + %s, last_updated = %s
           WHERE id = %s
           RETURNING balance""",
        (amount, amount, int(time.time()), wallet_id),
    )
    row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Wallet not found")
    new_balance = row[0]
    cursor.execute(
        """INSERT INTO credit_transactions
               (wallet_id, type, amount, balance_after, ref_id, description, expires_at, created_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        (wallet_id, tx_type, amount, new_balance, ref_id, description, expires_at, int(time.time())),
    )
    return new_balance


def _deduct_credits(
    conn,
    wallet_id: int,
    amount: int,
    ref_id: str | None = None,
    description: str | None = None,
) -> int:
    """Deduct credits from a wallet atomically. Raises HTTP 402 if insufficient. Returns new balance."""
    cursor = conn.cursor()
    cursor.execute(
        """UPDATE credit_wallets
           SET balance = balance - %s, total_used = total_used + %s, last_updated = %s
           WHERE id = %s AND balance >= %s
           RETURNING balance""",
        (amount, amount, int(time.time()), wallet_id, amount),
    )
    row = cursor.fetchone()
    if not row:
        cursor.execute("SELECT 1 FROM credit_wallets WHERE id = %s", (wallet_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Wallet not found")
        raise HTTPException(
            status_code=402,
            detail=f"Insufficient credits. Need {amount}. Please top up."
        )
    new_balance = row[0]
    cursor.execute(
        """INSERT INTO credit_transactions
               (wallet_id, type, amount, balance_after, ref_id, description, created_at)
           VALUES (%s, 'TRANSLATION_USAGE', %s, %s, %s, %s, %s)""",
        (wallet_id, -amount, new_balance, ref_id, description, int(time.time())),
    )
    return new_balance


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  STEP 3 — Developer /v1/ API Endpoints                                  ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# ── Auth helpers ──────────────────────────────────────────────────────────

def _get_user_with_wallet(conn, user_id: int) -> dict:
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.id, u.email, u.name, u.role, u.email_verified,
               s.subscription_type, s.billing_cycle, p.slug as plan_slug,
               s.status as sub_status, s.current_period_end,
               COALESCE(wo.id, wu.id) as wallet_id, 
               COALESCE(wo.balance, wu.balance, 0) as wallet_balance,
               u.created_at,
               om.org_id, om.role as org_role, o.name as org_name
        FROM users u
        LEFT JOIN subscriptions s ON s.user_id = u.id AND s.status = 'active'
        LEFT JOIN plans p ON p.id = s.plan_id
        LEFT JOIN organization_members om ON om.user_id = u.id
        LEFT JOIN organizations o ON o.id = om.org_id
        LEFT JOIN credit_wallets wu ON wu.user_id = u.id
        LEFT JOIN credit_wallets wo ON wo.org_id = om.org_id
        WHERE u.id = %s
    """, (user_id,))
    row = cursor.fetchone()
    if not row:
        return {}
    return {
        "id": row[0], "email": row[1], "name": row[2], "role": row[3],
        "email_verified": bool(row[4]),
        "subscription_type": row[5], "billing_cycle": row[6], "plan_slug": row[7],
        "subscription_status": row[8], "subscription_expires_at": row[9],
        "wallet_id": row[10], "wallet_balance": row[11],
        "is_admin": row[3] == "admin",
        "created_at": row[12],
        "org_id": row[13],
        "org_role": row[14],
        "org_name": row[15]
    }


# ── GET /v1/auth/me  (extended) ───────────────────────────────────────────

@app.get("/v1/auth/me")
def v1_get_me(user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    result = _get_user_with_wallet(conn, int(user["sub"]))
    conn.close()
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return result


@app.delete("/v1/auth/me")
def v1_delete_me(user: dict = Depends(get_current_user)):
    # Closure immediately revokes account access; retention-aware erasure is reviewed separately.
    conn = get_db_connection()
    try:
        result = close_account(conn.cursor(), int(user["sub"]))
        conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ── GET /v1/plans ─────────────────────────────────────────────────────────

@app.get("/v1/plans")
def v1_list_plans(subscription_type: str | None = None, billing_cycle: str | None = None):
    conn = get_db_connection()
    cursor = conn.cursor()
    q = "SELECT id, slug, name, subscription_type, billing_cycle, price_inr, annual_equivalent_inr, annual_discount_pct, monthly_credits, features_json, is_active FROM plans WHERE is_active = 1"
    params: list = []
    if subscription_type:
        q += " AND subscription_type = %s"
        params.append(subscription_type)
    if billing_cycle:
        q += " AND billing_cycle = %s"
        params.append(billing_cycle)
    q += " ORDER BY sort_order"
    cursor.execute(q, params)
    plans = [
        {
            "id": r[0], "slug": r[1], "name": r[2],
            "subscription_type": r[3], "billing_cycle": r[4],
            "price_inr": r[5], "annual_equivalent_inr": r[6],
            "annual_discount_pct": r[7], "monthly_credits": r[8],
            "features": json.loads(r[9]) if r[9] else [],
            "is_active": bool(r[10]),
        } for r in cursor.fetchall()
    ]
    conn.close()
    return {"plans": plans}


# ── GET /v1/wallet ────────────────────────────────────────────────────────

@app.get("/v1/wallet")
def v1_get_wallet(user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, balance, total_granted, total_purchased, total_used, last_updated FROM credit_wallets WHERE user_id = %s",
        (user["sub"],)
    )
    w = cursor.fetchone()
    if not w:
        conn.close()
        return {"wallet": None, "transactions": []}
    wallet_id = w[0]
    cursor.execute("""
        SELECT type, amount, balance_after, ref_id, description, expires_at, created_at
        FROM credit_transactions
        WHERE wallet_id = %s
        ORDER BY created_at DESC LIMIT 50
    """, (wallet_id,))
    txns = [
        {
            "type": r[0], "amount": r[1], "balance_after": r[2],
            "ref_id": r[3], "description": r[4],
            "expires_at": r[5], "created_at": r[6],
        } for r in cursor.fetchall()
    ]
    conn.close()
    return {
        "wallet": {
            "id": w[0], "balance": w[1], "total_granted": w[2],
            "total_purchased": w[3], "total_used": w[4], "last_updated": w[5],
        },
        "transactions": txns,
    }


# ── POST /v1/wallet/topup ─────────────────────────────────────────────────

class TopupRequest(BaseModel):
    amount_inr: int = Field(..., ge=10, le=500000)


@app.post("/v1/wallet/topup")
def v1_wallet_topup(req: TopupRequest, user: dict = Depends(get_current_user)):
    if not razorpay_client:
        raise HTTPException(status_code=500, detail="Razorpay is not configured")
    conn = get_db_connection()
    wallet = _get_or_create_wallet(conn, user_id=int(user["sub"]))
    conn.commit()
    conn.close()
    order = razorpay_client.order.create({  # type: ignore
        "amount": req.amount_inr * 100,
        "currency": "INR",
        "receipt": f"topup_{user['sub']}_{int(time.time())}",
        "notes": {
            "topup": "1",
            "user_id": str(user["sub"]),
            "wallet_id": str(wallet["id"]),
            "amount_inr": str(req.amount_inr),
        },
    })
    return {"order_id": order["id"], "amount": order["amount"], "currency": "INR"}


class VerifyTopupRequest(BaseModel):
    razorpay_payment_id: str
    razorpay_order_id: str
    razorpay_signature: str


@app.post("/v1/wallet/topup/verify")
def v1_wallet_topup_verify(req: VerifyTopupRequest, user: dict = Depends(get_current_user)):
    if not razorpay_client:
        raise HTTPException(status_code=500, detail="Razorpay is not configured")
    try:
        razorpay_client.utility.verify_payment_signature({  # type: ignore
            "razorpay_order_id": req.razorpay_order_id,
            "razorpay_payment_id": req.razorpay_payment_id,
            "razorpay_signature": req.razorpay_signature,
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    conn = get_db_connection()
    cursor = conn.cursor()
    wallet = _get_or_create_wallet(conn, user_id=int(user["sub"]))

    # Derive the amount and recipient from Razorpay's order, never from the
    # browser request. A valid signature alone must not let a payment be used
    # for a different user, wallet, or credit amount.
    try:
        order = razorpay_client.order.fetch(req.razorpay_order_id)  # type: ignore
        notes = order.get("notes") or {}
        amount_paise = order.get("amount")
        if (
            order.get("currency") != "INR"
            or not isinstance(amount_paise, int)
            or amount_paise < 1_000
            or amount_paise % 100 != 0
            or notes.get("topup") != "1"
            or str(notes.get("user_id")) != str(user["sub"])
            or str(notes.get("wallet_id")) != str(wallet["id"])
            or str(notes.get("amount_inr")) != str(amount_paise // 100)
        ):
            raise ValueError("Payment order does not match this top-up")
    except Exception:
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid payment order")

    amount_inr = amount_paise // 100
    # 1 INR = 1000 credits for topup
    credits = amount_inr * 1000

    # Reserve payment ID before granting credits. `payment_id` is UNIQUE in
    # payment_events, so retries and concurrent requests cannot double-credit.
    cursor.execute("""
        INSERT INTO payment_events
            (payment_id, order_id, event_type, amount_inr, wallet_id, credits_granted, created_at)
        VALUES (%s, %s, 'wallet.topup', %s, %s, %s, %s)
        ON CONFLICT (payment_id) DO NOTHING
        RETURNING id
    """, (req.razorpay_payment_id, req.razorpay_order_id, amount_inr,
          wallet["id"], credits, int(time.time())))
    if cursor.fetchone() is None:
        conn.close()
        return {"status": "already_processed"}

    new_balance = _grant_credits(conn, wallet["id"], credits, "TOPUP", ref_id=req.razorpay_payment_id, description=f"Top-up of ₹{amount_inr}")
    
    conn.commit()
    conn.close()
    return {"status": "ok", "credits_granted": credits, "new_balance": new_balance}


# ── POST /v1/translate ────────────────────────────────────────────────────

class V1TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    source_lang: str = "auto"
    target_lang: str
    preserve_entities: List[str] = Field(default_factory=list)
    preserve_technical_terms: bool = True
    mixed_language_support: bool = True

CREDITS_PER_CHAR = 1  # 1 credit = 1 character (admin can change in plans table)


def get_translation_principal(
    x_api_key: str | None = Header(None),
    token: HTTPAuthorizationCredentials | None = Depends(security),
) -> dict:
    """Authenticate the canonical translation endpoint by JWT or API key."""
    if token:
        user = get_processing_user(get_current_user(token))
        return {"user_id": int(user["sub"]), "org_id": None, "api_key": None}
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Provide a Bearer token or x-api-key")

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT user_id, org_id, is_active FROM api_keys WHERE key = %s",
            (x_api_key,),
        )
        row = cursor.fetchone()
        if not row or not row[2]:
            raise HTTPException(status_code=401, detail="Invalid or inactive API key")
        if not row[0] and not row[1]:
            raise HTTPException(status_code=401, detail="API key has no billing owner")
        ensure_processing_allowed(conn, user_id=row[0], org_id=row[1])
        return {"user_id": row[0], "org_id": row[1], "api_key": x_api_key}
    finally:
        conn.close()


def enforce_api_key_rate_limit(conn, api_key: str) -> None:
    """Enforce the per-key limit using recent canonical usage records."""
    cursor = conn.cursor()
    cursor.execute("SELECT rate_limit_per_min FROM api_keys WHERE key = %s", (api_key,))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid API key")
    cursor.execute(
        "SELECT COUNT(*) FROM usage_logs WHERE api_key = %s AND created_at >= %s",
        (api_key, int(time.time()) - 60),
    )
    if cursor.fetchone()[0] >= row[0]:
        raise HTTPException(status_code=429, detail="API key rate limit exceeded. Please retry shortly.")


@app.post("/v1/translate")
def v1_translate(req: V1TranslateRequest, principal: dict = Depends(get_translation_principal)):
    conn = get_db_connection()
    try:
        uid = principal["user_id"]
        org_id = principal["org_id"]
        if principal["api_key"]:
            enforce_api_key_rate_limit(conn, principal["api_key"])
        wallet = _get_or_create_wallet(conn, user_id=uid, org_id=org_id)
        estimated_credits = len(req.text) * CREDITS_PER_CHAR

        # Preflight balance check (actual deduction after success)
        if wallet["balance"] < estimated_credits:
            conn.close()
            raise HTTPException(
                status_code=402,
                detail=f"Insufficient credits. Need {estimated_credits}, have {wallet['balance']}."
            )

        source_lang = req.source_lang
        result = translation_service.translate(
            text=req.text,
            source_lang=source_lang,
            target_lang=req.target_lang,
            preserve_entities=req.preserve_entities,
            preserve_technical_terms=req.preserve_technical_terms,
            mixed_language_support=req.mixed_language_support,
        )

        credits_charged = result["input_chars"] * CREDITS_PER_CHAR
        new_balance = _deduct_credits(
            conn, wallet["id"], credits_charged,
            description=f"{source_lang}→{req.target_lang} ({result['input_chars']} chars)",
        )

        # Write translation_history
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO translation_history
                (user_id, source_lang, target_lang,
                 input_chars, output_chars, credits_charged, model, processing_ms, status, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'success', %s) RETURNING id
        """, (
            uid, source_lang, req.target_lang,
            result["input_chars"], result["output_chars"], credits_charged,
            result["model"], result["processing_ms"], int(time.time()),
        ))
        history_id = cursor.fetchone()[0]

        # Write usage_logs (AI telemetry)
        cursor.execute("""
            INSERT INTO usage_logs
                (user_id, model, source_lang, target_lang, input_tokens, output_tokens,
                 total_tokens, credits_charged, processing_ms, status, created_at, api_key, org_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'success', %s, %s, %s)
        """, (
            uid, result["model"], source_lang, req.target_lang,
            result["input_chars"], result["output_chars"],
            result["input_chars"] + result["output_chars"],
            credits_charged, result["processing_ms"], int(time.time()), principal["api_key"], org_id,
        ))

        conn.commit()
        conn.close()
        return {
            "translated_text": result["translated_text"],
            "source_lang": source_lang,
            "target_lang": req.target_lang,
            "credits_charged": credits_charged,
            "wallet_balance": new_balance,
            "history_id": history_id,
            "processing_ms": result["processing_ms"],
            "model": result["model"],
            "detected_languages": result.get("detected_languages", []),
            "warnings": result.get("warnings", []),
            "finish_reason": result.get("finish_reason", "complete"),
        }
    except HTTPException:
        conn.close()
        raise
    except Exception as e:
        conn.close()
        import traceback; traceback.print_exc()
        raise HTTPException(status_code=500, detail="Translation failed. Please try again.")


# ── POST /v1/translate/document/stream ────────────────────────────────────────

@app.post("/v1/translate/document/stream")
async def v1_translate_document_stream(
    file: UploadFile = File(...),
    source_lang: str = Form("auto"),
    target_lang: str = Form(...),
    user: dict = Depends(get_processing_user)
):
    uid = int(user["sub"])
    
    # 2x multiplier for Document Translation
    CREDITS_PER_CHAR_DOC = CREDITS_PER_CHAR * 2
    
    content = await file.read()
    filename = file.filename or ""
    
    # Extract text blocks
    text_blocks = []
    if filename.endswith(".docx"):
        doc = docx.Document(io.BytesIO(content))
        for para in doc.paragraphs:
            if para.text.strip():
                text_blocks.append(para.text)
    elif filename.endswith(".pdf"):
        reader = pypdf.PdfReader(io.BytesIO(content))
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_blocks.extend([line for line in text.split('\n') if line.strip()])
    elif filename.endswith(".txt"):
        text = content.decode("utf-8")
        text_blocks = [line for line in text.split('\n') if line.strip()]
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload .txt, .pdf, or .docx")

    if not text_blocks:
        raise HTTPException(status_code=400, detail="No extractable text found in document.")

    # Generator to process and stream
    def document_translation_generator():
        import time
        conn = get_db_connection()
        try:
            wallet = _get_or_create_wallet(conn, user_id=uid)
            yield f"data: {json.dumps({'status': 'started', 'total_blocks': len(text_blocks)})}\n\n"
            
            total_chars = 0
            for idx, block in enumerate(text_blocks):
                estimated_cost = len(block) * CREDITS_PER_CHAR_DOC
                
                cursor = conn.cursor()
                cursor.execute("SELECT balance FROM credit_wallets WHERE id = %s", (wallet["id"],))
                current_balance = cursor.fetchone()[0]
                
                if current_balance < estimated_cost:
                    yield f"data: {json.dumps({'status': 'error', 'detail': 'Insufficient credits.'})}\n\n"
                    break
                
                slang = source_lang
                if slang == "auto":
                    try:
                        detected_iso = detect(block)
                        slang = LANGDETECT_TO_FLORES.get(detected_iso, "eng_Latn")
                    except LangDetectException:
                        slang = "eng_Latn"
                
                result = translation_service.translate(
                    text=block,
                    source_lang=slang,
                    target_lang=target_lang,
                )
                
                credits_charged = result["input_chars"] * CREDITS_PER_CHAR_DOC
                total_chars += result["input_chars"]
                
                new_balance = _deduct_credits(
                    conn, wallet["id"], credits_charged,
                    description=f"Doc Trans: {slang}→{target_lang} ({result['input_chars']} chars)"
                )
                
                cursor.execute("""
                    INSERT INTO usage_logs
                        (user_id, model, source_lang, target_lang, input_tokens, output_tokens,
                         total_tokens, credits_charged, processing_ms, status, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'success', %s)
                """, (
                    uid, result["model"], slang, target_lang,
                    result["input_chars"], result["output_chars"],
                    result["input_chars"] + result["output_chars"],
                    credits_charged, result["processing_ms"], int(time.time()),
                ))
                conn.commit()
                
                payload = {
                    "status": "processing",
                    "progress": round((idx + 1) / len(text_blocks) * 100),
                    "translated_text": result["translated_text"],
                    "original_text": block,
                    "credits_charged": credits_charged,
                    "wallet_balance": new_balance
                }
                yield f"data: {json.dumps(payload)}\n\n"
                
            yield f"data: {json.dumps({'status': 'completed', 'total_chars': total_chars})}\n\n"
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'status': 'error', 'detail': str(e)})}\n\n"
        finally:
            conn.close()

    return StreamingResponse(document_translation_generator(), media_type="text/event-stream")


# ── POST /v1/translate/document/file ──────────────────────────────────────────

@app.post("/v1/translate/document/file")
async def v1_translate_document_file(
    file: UploadFile = File(...),
    source_lang: str = Form("auto"),
    target_lang: str = Form(...),
    user: dict = Depends(get_processing_user)
):
    uid = int(user["sub"])
    CREDITS_PER_CHAR_DOC = CREDITS_PER_CHAR * 2
    
    content = await file.read()
    filename = file.filename or ""
    
    conn = get_db_connection()
    try:
        wallet = _get_or_create_wallet(conn, user_id=uid)
        
        total_chars = 0
        total_credits = 0
        
        if filename.endswith(".docx"):
            doc = docx.Document(io.BytesIO(content))
            paragraphs = [(para, para.text.strip()) for para in doc.paragraphs if para.text.strip()]
            total_cost = sum(len(text) * CREDITS_PER_CHAR_DOC for _, text in paragraphs)
            if wallet["balance"] < total_cost:
                raise HTTPException(status_code=402, detail="Insufficient credits.")

            for para, text in paragraphs:
                slang = source_lang
                if slang == "auto":
                    try:
                        detected_iso = detect(text)
                        slang = LANGDETECT_TO_FLORES.get(detected_iso, "eng_Latn")
                    except LangDetectException:
                        slang = "eng_Latn"

                cost = len(text) * CREDITS_PER_CHAR_DOC

                result = translation_service.translate(
                    text=text,
                    source_lang=slang,
                    target_lang=target_lang,
                )

                # Charge wallet
                _deduct_credits(conn, wallet["id"], cost, description=f"Doc Trans: {slang}→{target_lang}")

                total_chars += len(text)
                total_credits += cost

                # Replace text in the document
                para.text = result["translated_text"]

            conn.commit()
            
            output_stream = io.BytesIO()
            doc.save(output_stream)
            output_stream.seek(0)
            
            return StreamingResponse(
                output_stream,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f"attachment; filename=translated_{filename}"}
            )
            
        elif filename.endswith(".txt") or filename.endswith(".pdf"):
            text_blocks = []
            if filename.endswith(".pdf"):
                reader = pypdf.PdfReader(io.BytesIO(content))
                for page in reader.pages:
                    text_str = page.extract_text()
                    if text_str:
                        text_blocks.extend([line for line in text_str.split('\n') if line.strip()])
            else:
                text_str = content.decode("utf-8")
                text_blocks = [line for line in text_str.split('\n') if line.strip()]
                
            if not text_blocks:
                raise HTTPException(status_code=400, detail="No extractable text found in document.")

            total_cost = sum(len(block) * CREDITS_PER_CHAR_DOC for block in text_blocks)
            if wallet["balance"] < total_cost:
                raise HTTPException(status_code=402, detail="Insufficient credits.")

            translated_lines = []
            for block in text_blocks:
                slang = source_lang
                if slang == "auto":
                    try:
                        detected_iso = detect(block)
                        slang = LANGDETECT_TO_FLORES.get(detected_iso, "eng_Latn")
                    except LangDetectException:
                        slang = "eng_Latn"
                        
                cost = len(block) * CREDITS_PER_CHAR_DOC

                result = translation_service.translate(
                    text=block,
                    source_lang=slang,
                    target_lang=target_lang,
                )
                
                _deduct_credits(conn, wallet["id"], cost, description=f"Doc Trans: {slang}→{target_lang}")
                translated_lines.append(result["translated_text"])
                
            conn.commit()
            
            output_stream = io.BytesIO("\n\n".join(translated_lines).encode("utf-8"))
            
            output_filename = filename.replace(".pdf", ".txt")
            if not output_filename.startswith("translated_"):
                output_filename = "translated_" + output_filename
                
            return StreamingResponse(
                output_stream,
                media_type="text/plain",
                headers={"Content-Disposition": f"attachment; filename={output_filename}"}
            )
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format.")
    finally:
        conn.close()


# ── POST /v1/translate/document/estimate ──────────────────────────────────────

@app.post("/v1/translate/document/estimate")
async def v1_translate_document_estimate(
    file: UploadFile = File(...),
    user: dict = Depends(get_processing_user)
):
    uid = int(user["sub"])
    CREDITS_PER_CHAR_DOC = CREDITS_PER_CHAR * 2
    
    content = await file.read()
    filename = file.filename or ""
    
    conn = get_db_connection()
    try:
        wallet = _get_or_create_wallet(conn, user_id=uid)
        
        total_chars = 0
        
        if filename.endswith(".docx"):
            doc = docx.Document(io.BytesIO(content))
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    total_chars += len(text)
        elif filename.endswith(".txt") or filename.endswith(".pdf"):
            if filename.endswith(".pdf"):
                reader = pypdf.PdfReader(io.BytesIO(content))
                for page in reader.pages:
                    text_str = page.extract_text()
                    if text_str:
                        lines = [line for line in text_str.split('\n') if line.strip()]
                        total_chars += sum(len(line) for line in lines)
            else:
                text_str = content.decode("utf-8")
                lines = [line for line in text_str.split('\n') if line.strip()]
                total_chars += sum(len(line) for line in lines)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format.")
            
        estimated_credits = total_chars * CREDITS_PER_CHAR_DOC
        
        return {
            "total_chars": total_chars,
            "estimated_credits": estimated_credits,
            "can_translate": wallet["balance"] >= estimated_credits
        }
    finally:
        conn.close()


# ── POST /v1/translate/estimate ───────────────────────────────────────────

@app.post("/v1/translate/estimate")
def v1_translate_estimate(req: V1TranslateRequest, user: dict = Depends(get_processing_user)):
    estimated_credits = len(req.text) * CREDITS_PER_CHAR
    conn = get_db_connection()
    wallet = _get_or_create_wallet(conn, user_id=int(user["sub"]))
    conn.close()
    return {
        "estimated_credits": estimated_credits,
        "wallet_balance": wallet["balance"],
        "can_translate": wallet["balance"] >= estimated_credits,
        "text_length": len(req.text),
    }


# ── GET /v1/history ───────────────────────────────────────────────────────

@app.get("/v1/history")
def v1_get_history(
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    target_lang: str | None = None,
    saved_only: bool = False,
    user: dict = Depends(get_current_user),
):
    page_size = min(page_size, 100)
    offset = (page - 1) * page_size
    uid = user["sub"]
    conn = get_db_connection()
    cursor = conn.cursor()

    where = "WHERE user_id = %s"
    params: list = [uid]
    # Search is disabled for text since we no longer store source/translated text.
    # Could search by language codes instead.
    if target_lang:
        where += " AND target_lang = %s"
        params.append(target_lang)
    if saved_only:
        where += " AND is_saved = 1"

    cursor.execute(f"SELECT COUNT(*) FROM translation_history {where}", params)
    total = cursor.fetchone()[0]

    cursor.execute(f"""
        SELECT id, source_lang, target_lang,
               input_chars, credits_charged, model, processing_ms, is_saved, status, created_at
        FROM translation_history {where}
        ORDER BY created_at DESC LIMIT %s OFFSET %s
    """, params + [page_size, offset])
    items = [
        {
            "id": r[0], 
            "source_lang": r[1], "target_lang": r[2], "input_chars": r[3],
            "credits_charged": r[4], "model": r[5], "processing_ms": r[6],
            "is_saved": bool(r[7]), "status": r[8], "created_at": r[9],
        } for r in cursor.fetchall()
    ]
    conn.close()
    return {"items": items, "total": total, "page": page, "page_size": page_size}


# ── PATCH /v1/history/{id}/save ───────────────────────────────────────────

@app.patch("/v1/history/{history_id}/save")
def v1_toggle_save(history_id: int, user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT is_saved FROM translation_history WHERE id = %s AND user_id = %s",
        (history_id, user["sub"])
    )
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="History item not found")
    new_val = 0 if row[0] else 1
    cursor.execute(
        "UPDATE translation_history SET is_saved = %s WHERE id = %s",
        (new_val, history_id)
    )
    conn.commit()
    conn.close()
    return {"id": history_id, "is_saved": bool(new_val)}


# ── DELETE /v1/history/{id} ───────────────────────────────────────────────

@app.delete("/v1/history/{history_id}")
def v1_delete_history(history_id: int, user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM translation_history WHERE id = %s AND user_id = %s",
        (history_id, user["sub"])
    )
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="History item not found")
    conn.commit()
    conn.close()
    return {"deleted": True}


# ── POST /v1/subscribe ────────────────────────────────────────────────────

class SubscribeRequest(BaseModel):
    plan_slug: str
    billing_cycle: str = "monthly"  # monthly | annual
    razorpay_payment_id: str | None = None
    razorpay_order_id: str | None = None
    razorpay_signature: str | None = None


@app.post("/v1/subscribe")
def v1_subscribe(req: SubscribeRequest, user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    uid = int(user["sub"])

    cursor.execute(
        "SELECT id, subscription_type, billing_cycle, monthly_credits, price_inr FROM plans WHERE slug = %s AND is_active = 1",
        (req.plan_slug,)
    )
    plan = cursor.fetchone()
    if not plan:
        print(f"[DEBUG] Plan not found for slug: {req.plan_slug}")
        conn.close()
        raise HTTPException(status_code=404, detail=f"Plan '{req.plan_slug}' not found")
    plan_id, sub_type, billing_cycle, monthly_credits, price_inr = plan

    is_paid_plan = price_inr > 0
    if is_paid_plan and not razorpay_client:
        conn.close()
        raise HTTPException(status_code=503, detail="Billing is not configured")
    if is_paid_plan and not all((req.razorpay_payment_id, req.razorpay_order_id, req.razorpay_signature)):
        conn.close()
        raise HTTPException(status_code=402, detail="A verified payment is required for paid plans")

    # Verify Razorpay signature for every paid subscription. Never accept a
    # client-provided payment ID as proof of payment on its own.
    if is_paid_plan:
        try:
            razorpay_client.utility.verify_payment_signature({  # type: ignore
                "razorpay_order_id": req.razorpay_order_id,
                "razorpay_payment_id": req.razorpay_payment_id,
                "razorpay_signature": req.razorpay_signature,
            })
            order = razorpay_client.order.fetch(req.razorpay_order_id)  # type: ignore
            notes = order.get("notes") or {}
            if (
                order.get("amount") != price_inr * 100
                or str(notes.get("user_id")) != str(uid)
                or str(notes.get("plan_id")) != str(plan_id)
            ):
                raise ValueError("Payment order does not match this subscription")
        except Exception:
            conn.close()
            raise HTTPException(status_code=400, detail="Invalid payment signature")

    now = int(time.time())

    # Reserve the payment ID before changing the subscription or granting
    # credits. The UNIQUE constraint makes this safe even for concurrent retry
    # requests with the same successful payment.
    wallet = _get_or_create_wallet(conn, user_id=uid)
    grant_credits = monthly_credits
    if is_paid_plan:
        cursor.execute("""
            INSERT INTO payment_events
                (payment_id, order_id, event_type, wallet_id, credits_granted, created_at)
            VALUES (%s, %s, 'subscription.created', %s, %s, %s)
            ON CONFLICT (payment_id) DO NOTHING
            RETURNING id
        """, (req.razorpay_payment_id, req.razorpay_order_id,
              wallet["id"], monthly_credits, now))
        if cursor.fetchone() is None:
            conn.close()
            return {"status": "already_processed"}
    else:
        # The free allowance is a one-time trial. Without this guard an
        # authenticated user could repeatedly select the free plan to mint
        # unlimited credits.
        cursor.execute(
            "SELECT 1 FROM subscriptions WHERE user_id = %s AND plan_id = %s LIMIT 1",
            (uid, plan_id),
        )
        if cursor.fetchone():
            grant_credits = 0

    # Cancel existing active subscription
    cursor.execute(
        "UPDATE subscriptions SET status = 'cancelled', cancelled_at = %s WHERE user_id = %s AND status = 'active'",
        (now, uid)
    )

    # Period dates
    if billing_cycle == "annual":
        period_end = now + 365 * 86400
        next_grant = now + 30 * 86400  # first monthly drip in 30 days
    else:
        period_end = now + 30 * 86400
        next_grant = period_end  # renew on period end

    cursor.execute("""
        INSERT INTO subscriptions
            (user_id, plan_id, subscription_type, billing_cycle, status,
             current_period_start, current_period_end, next_credit_grant_at,
             razorpay_subscription_id, updated_at, created_at)
        VALUES (%s, %s, %s, %s, 'active', %s, %s, %s, %s, %s, %s)
    """, (uid, plan_id, sub_type, billing_cycle, now, period_end, next_grant,
          req.razorpay_payment_id, now, now))

    # Grant first month's credits to wallet
    tx_type = "ANNUAL_GRANT" if billing_cycle == "annual" else "MONTHLY_GRANT"
    new_balance = _grant_credits(
        conn, wallet["id"], grant_credits, tx_type,
        ref_id=req.razorpay_payment_id,
        description=f"{req.plan_slug} — first credit grant",
    )

    conn.commit()
    conn.close()
    return {
        "status": "subscribed",
        "plan_slug": req.plan_slug,
        "billing_cycle": billing_cycle,
        "credits_granted": grant_credits,
        "wallet_balance": new_balance,
        "period_end": period_end,
    }


# ── POST /v1/subscribe/cancel ─────────────────────────────────────────────

@app.post("/v1/subscribe/cancel")
def v1_cancel_subscription(user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = int(time.time())
    cursor.execute(
        "UPDATE subscriptions SET status = 'cancelled', cancelled_at = %s WHERE user_id = %s AND status = 'active'",
        (now, user["sub"])
    )
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="No active subscription found")
    conn.commit()
    conn.close()
    return {"status": "cancelled"}


# ── POST /v1/subscribe/change ─────────────────────────────────────────────

class ChangePlanRequest(BaseModel):
    plan_slug: str
    billing_cycle: str = "monthly"


@app.post("/v1/subscribe/change")
def v1_change_plan(req: ChangePlanRequest, user: dict = Depends(get_current_user)):
    """Upgrade or downgrade plan. For paid plans, call /v1/subscribe with payment instead."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, subscription_type, billing_cycle, price_inr FROM plans WHERE slug = %s AND is_active = 1", (req.plan_slug,))
    plan = cursor.fetchone()
    if not plan:
        conn.close()
        raise HTTPException(status_code=404, detail="Plan not found")
    if plan[3] > 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Use /v1/subscribe with payment for paid plans")
    now = int(time.time())
    cursor.execute(
        "UPDATE subscriptions SET plan_id = %s, billing_cycle = %s, updated_at = %s WHERE user_id = %s AND status = 'active'",
        (plan[0], req.billing_cycle, now, user["sub"])
    )
    conn.commit()
    conn.close()
    return {"status": "changed", "plan_slug": req.plan_slug}


# ── API Key management extensions ─────────────────────────────────────────

@app.get("/v1/api-keys/analytics")
def v1_get_api_keys_analytics(user: dict = Depends(get_current_user)):
    """Returns usage analytics grouped by API key for the authenticated developer."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # We group by API key and sum the credits used from usage_logs.
    # We also join the legacy translation_logs for backward compatibility.
    cursor.execute("""
        SELECT 
            a.name, 
            a.key, 
            COALESCE(u.total_reqs, 0) + COALESCE(t.total_reqs, 0) as total_requests,
            COALESCE(u.total_credits, 0) + COALESCE(t.total_chars, 0) as total_usage
        FROM api_keys a
        LEFT JOIN (
            SELECT api_key, COUNT(*) as total_reqs, SUM(credits_charged) as total_credits
            FROM usage_logs WHERE user_id = %s GROUP BY api_key
        ) u ON a.key = u.api_key
        LEFT JOIN (
            SELECT api_key, COUNT(*) as total_reqs, SUM(chars_translated) as total_chars
            FROM translation_logs GROUP BY api_key
        ) t ON a.key = t.api_key
        WHERE a.user_id = %s
        ORDER BY total_usage DESC
    """, (user["sub"], user["sub"]))
    
    analytics = []
    for r in cursor.fetchall():
        analytics.append({
            "name": r[0],
            "key": f"{r[1][:8]}***{r[1][-4:]}",
            "total_requests": r[2],
            "total_credits_used": r[3]
        })
        
    conn.close()
    return {"analytics": analytics}


class UpdateApiKeyRequest(BaseModel):
    name: str | None = None
    is_active: bool | None = None


@app.patch("/v1/api-keys/{key}")
def v1_update_api_key(key: str, req: UpdateApiKeyRequest, user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT key FROM api_keys WHERE key = %s AND user_id = %s", (key, user["sub"]))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="API key not found")
    updates, params = [], []
    if req.name is not None:
        updates.append("name = %s"); params.append(req.name)
    if req.is_active is not None:
        updates.append("is_active = %s"); params.append(int(req.is_active))
    if not updates:
        conn.close()
        return {"status": "no_change"}
    cursor.execute(f"UPDATE api_keys SET {', '.join(updates)} WHERE key = %s", params + [key])
    conn.commit()
    conn.close()
    return {"status": "updated", "key": key}


@app.delete("/v1/api-keys/{key}")
def v1_delete_api_key(key: str, user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM api_keys WHERE key = %s AND user_id = %s", (key, user["sub"]))
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="API key not found")
    conn.commit()
    conn.close()
    return {"deleted": True}


# ── Organisations ─────────────────────────────────────────────────────────

class CreateOrgRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    billing_email: str | None = None
    gst_number: str | None = None


@app.post("/v1/orgs")
def v1_create_org(req: CreateOrgRequest, user: dict = Depends(get_current_user)):
    import re as _re
    slug = _re.sub(r"[^a-z0-9]+", "-", req.name.lower()).strip("-")
    conn = get_db_connection()
    cursor = conn.cursor()
    uid = int(user["sub"])
    # Must have business subscription
    cursor.execute(
        "SELECT id FROM subscriptions WHERE user_id = %s AND subscription_type = 'business' AND status = 'active'",
        (uid,)
    )
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=403, detail="Business subscription required to create an organisation")
    now = int(time.time())
    try:
        cursor.execute(
            "INSERT INTO organizations (name, slug, owner_user_id, billing_email, gst_number, created_at) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (req.name, slug, uid, req.billing_email, req.gst_number, now)
        )
        org_id = cursor.fetchone()[0]
        cursor.execute(
            "INSERT INTO organization_members (org_id, user_id, role, created_at) VALUES (%s, %s, 'owner', %s)",
            (org_id, uid, now)
        )
        # Create org wallet
        _get_or_create_wallet(conn, org_id=org_id)
        conn.commit()
    except Exception:
        conn.close()
        raise HTTPException(status_code=409, detail="Organisation name/slug already taken")
    conn.close()
    return {"org_id": org_id, "name": req.name, "slug": slug}


@app.get("/v1/orgs/{org_id}/members")
def v1_list_org_members(org_id: int, user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM organization_members WHERE org_id = %s AND user_id = %s", (org_id, user["sub"]))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=403, detail="Not a member of this organisation")
    cursor.execute("""
        SELECT u.id, u.email, u.name, m.role, m.created_at
        FROM organization_members m
        JOIN users u ON u.id = m.user_id
        WHERE m.org_id = %s
        ORDER BY m.created_at ASC
    """, (org_id,))
    members = [{"user_id": r[0], "email": r[1], "name": r[2], "role": r[3], "joined_at": r[4]} for r in cursor.fetchall()]
    conn.close()
    return {"members": members}


class InviteMemberRequest(BaseModel):
    email: str
    role: str = "member"  # admin | member


@app.post("/v1/orgs/{org_id}/members")
def v1_invite_org_member(org_id: int, req: InviteMemberRequest, user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT role FROM organization_members WHERE org_id = %s AND user_id = %s", (org_id, user["sub"]))
    caller = cursor.fetchone()
    if not caller or caller[0] not in ("owner", "admin"):
        conn.close()
        raise HTTPException(status_code=403, detail="Only org owner/admin can invite members")
    cursor.execute("SELECT id FROM users WHERE email = %s", (req.email,))
    target = cursor.fetchone()
    if not target:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found — they must register first")
    target_id = target[0]
    now = int(time.time())
    try:
        cursor.execute(
            "INSERT INTO organization_members (org_id, user_id, role, created_at) VALUES (%s, %s, %s, %s)",
            (org_id, target_id, req.role, now)
        )
        conn.commit()
    except Exception:
        conn.close()
        raise HTTPException(status_code=409, detail="User is already a member")
    conn.close()
    return {"status": "invited", "email": req.email, "role": req.role}


@app.delete("/v1/orgs/{org_id}/members/{target_user_id}")
def v1_remove_org_member(org_id: int, target_user_id: int, user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    caller_uid = int(user["sub"])
    cursor.execute("SELECT role FROM organization_members WHERE org_id = %s AND user_id = %s", (org_id, caller_uid))
    caller = cursor.fetchone()
    if not caller or caller[0] not in ("owner", "admin"):
        # A user can also remove themselves (leave)
        if caller_uid != target_user_id:
            conn.close()
            raise HTTPException(status_code=403, detail="Only org owner/admin can remove members")
    
    # Check if removing the owner
    cursor.execute("SELECT role FROM organization_members WHERE org_id = %s AND user_id = %s", (org_id, target_user_id))
    target = cursor.fetchone()
    if target and target[0] == "owner":
        conn.close()
        raise HTTPException(status_code=403, detail="Cannot remove the organization owner")
        
    cursor.execute("DELETE FROM organization_members WHERE org_id = %s AND user_id = %s", (org_id, target_user_id))
    conn.commit()
    conn.close()
    return {"status": "removed"}


# ── Password reset ────────────────────────────────────────────────────────

import secrets as _secrets
import hashlib as _hl


class ForgotPasswordRequest(BaseModel):
    email: str


@app.post("/v1/auth/forgot-password")
def v1_forgot_password(req: ForgotPasswordRequest):
    # Do not claim an email was sent when no delivery service is configured.
    # Reset tokens are intentionally not exposed through API responses or
    # production logs.
    if IS_PROD:
        raise HTTPException(
            status_code=503,
            detail="Password reset email is not configured. Please contact support.",
        )

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE email = %s AND account_closed=FALSE", (req.email,))
    user_row = cursor.fetchone()
    if user_row:
        token = _secrets.token_urlsafe(32)
        token_hash = _hl.sha256(token.encode()).hexdigest()
        expires_at = int(time.time()) + 3600  # 1 hour
        cursor.execute(
            "INSERT INTO password_reset_tokens (user_id, token_hash, expires_at) VALUES (%s, %s, %s)",
            (user_row[0], token_hash, expires_at)
        )
        conn.commit()
        # Development-only aid. Production returns before token creation.
        print("Development password reset requested; use a configured delivery service.")
    conn.close()
    # Always return success to avoid user enumeration
    return {"status": "ok", "message": "If the account exists, a reset was requested. Email delivery must be configured."}


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


@app.post("/v1/auth/reset-password")
def v1_reset_password(req: ResetPasswordRequest):
    token_hash = _hl.sha256(req.token.encode()).hexdigest()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, user_id, expires_at, used FROM password_reset_tokens WHERE token_hash = %s",
        (token_hash,)
    )
    row = cursor.fetchone()
    if not row or row[3] or row[2] < int(time.time()):
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    cursor.execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (get_password_hash(req.new_password), row[1])
    )
    cursor.execute("UPDATE password_reset_tokens SET used = 1 WHERE id = %s", (row[0],))
    conn.commit()
    conn.close()
    return {"status": "ok", "message": "Password updated. Please log in."}


# ── Notifications ─────────────────────────────────────────────────────────

@app.get("/v1/notifications")
def v1_get_notifications(user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, type, title, body, is_read, created_at FROM notifications WHERE user_id = %s ORDER BY created_at DESC LIMIT 50",
        (user["sub"],)
    )
    items = [{"id": r[0], "type": r[1], "title": r[2], "body": r[3], "is_read": bool(r[4]), "created_at": r[5]} for r in cursor.fetchall()]
    conn.close()
    return {"notifications": items}


@app.patch("/v1/notifications/{notif_id}/read")
def v1_mark_notification_read(notif_id: int, user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE notifications SET is_read = 1 WHERE id = %s AND user_id = %s",
        (notif_id, user["sub"])
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  STEP 4 — Admin /v1/admin/ Endpoints                                    ║
# ╚══════════════════════════════════════════════════════════════════════════╝

def _log_admin_action(conn, admin_id, action, target_type, target_id, notes=None, before=None, after=None):
    conn.cursor().execute("""
        INSERT INTO admin_audit_logs
            (admin_user_id, action, target_type, target_id, before_value, after_value, notes, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (admin_id, action, target_type, target_id,
          json.dumps(before) if before else None,
          json.dumps(after) if after else None,
          notes, int(time.time())))


# ── GET /v1/admin/users ───────────────────────────────────────────────────

@app.get("/v1/admin/users")
def v1_admin_list_users(
    page: int = 1, page_size: int = 30,
    search: str | None = None, role: str | None = None,
    admin: dict = Depends(get_current_admin),
):
    page_size = min(page_size, 100)
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor()
    where, params = "WHERE 1=1", []
    if search:
        where += " AND (u.email LIKE %s OR u.name LIKE %s)"; params += [f"%{search}%", f"%{search}%"]
    if role:
        where += " AND u.role = %s"; params.append(role)
    cursor.execute(f"SELECT COUNT(*) FROM users u {where}", params)
    total = cursor.fetchone()[0]
    cursor.execute(f"""
        SELECT u.id, u.email, u.name, u.role, u.email_verified, u.created_at,
               p.slug, s.subscription_type, s.billing_cycle, s.status,
               w.balance
        FROM users u
        LEFT JOIN subscriptions s ON s.user_id = u.id AND s.status = 'active'
        LEFT JOIN plans p ON p.id = s.plan_id
        LEFT JOIN credit_wallets w ON w.user_id = u.id
        {where}
        ORDER BY u.created_at DESC LIMIT %s OFFSET %s
    """, params + [page_size, offset])
    users = [{
        "id": r[0], "email": r[1], "name": r[2], "role": r[3],
        "email_verified": bool(r[4]), "created_at": r[5],
        "plan_slug": r[6], "subscription_type": r[7],
        "billing_cycle": r[8], "sub_status": r[9],
        "wallet_balance": r[10] or 0,
    } for r in cursor.fetchall()]
    conn.close()
    return {"users": users, "total": total, "page": page, "page_size": page_size}


# ── GET /v1/admin/users/{id} ──────────────────────────────────────────────

@app.get("/v1/admin/users/{user_id}")
def v1_admin_get_user(user_id: int, admin: dict = Depends(get_current_admin)):
    conn = get_db_connection()
    result = _get_user_with_wallet(conn, user_id)
    if not result:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, note, created_at FROM support_notes WHERE target_user_id = %s ORDER BY created_at DESC LIMIT 20",
        (user_id,)
    )
    result["support_notes"] = [{"id": r[0], "note": r[1], "created_at": r[2]} for r in cursor.fetchall()]
    conn.close()
    return result


# ── POST /v1/admin/users/{id}/adjust-credits ─────────────────────────────

class AdjustCreditsRequest(BaseModel):
    amount: int  # positive = add, negative = remove
    reason: str


@app.post("/v1/admin/users/{user_id}/adjust-credits")
def v1_admin_adjust_credits(user_id: int, req: AdjustCreditsRequest, admin: dict = Depends(get_current_admin)):
    conn = get_db_connection()
    wallet = _get_or_create_wallet(conn, user_id=user_id)
    if req.amount < 0 and wallet["balance"] + req.amount < 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Adjustment would make balance negative")
    new_balance = _grant_credits(
        conn, wallet["id"], req.amount, "MANUAL_ADJUSTMENT",
        ref_id=str(admin["sub"]), description=req.reason
    )
    _log_admin_action(conn, admin["sub"], "adjust_credits", "user", user_id,
                      notes=req.reason,
                      before={"balance": wallet["balance"]},
                      after={"balance": new_balance})
    conn.commit()
    conn.close()
    return {"status": "ok", "new_balance": new_balance, "adjusted_by": req.amount}


# ── POST /v1/admin/users/{id}/assign-plan ────────────────────────────────

class AssignPlanRequest(BaseModel):
    plan_slug: str
    billing_cycle: str = "monthly"
    notes: str | None = None


@app.post("/v1/admin/users/{user_id}/assign-plan")
def v1_admin_assign_plan(user_id: int, req: AssignPlanRequest, admin: dict = Depends(get_current_admin)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, subscription_type, billing_cycle, monthly_credits FROM plans WHERE slug = %s AND is_active = 1", (req.plan_slug,))
    plan = cursor.fetchone()
    if not plan:
        conn.close()
        raise HTTPException(status_code=404, detail="Plan not found")
    plan_id, sub_type, _, monthly_credits = plan
    now = int(time.time())
    cursor.execute("UPDATE subscriptions SET status = 'cancelled', cancelled_at = %s WHERE user_id = %s AND status = 'active'", (now, user_id))
    period_end = now + (365 if req.billing_cycle == "annual" else 30) * 86400
    cursor.execute("""
        INSERT INTO subscriptions
            (user_id, plan_id, subscription_type, billing_cycle, status, current_period_start, current_period_end, created_at)
        VALUES (%s, %s, %s, %s, 'active', %s, %s, %s)
    """, (user_id, plan_id, sub_type, req.billing_cycle, now, period_end, now))
    wallet = _get_or_create_wallet(conn, user_id=user_id)
    new_balance = _grant_credits(conn, wallet["id"], monthly_credits, "MONTHLY_GRANT",
                                 ref_id=str(admin["sub"]), description=f"Admin assigned plan: {req.plan_slug}")
    _log_admin_action(conn, admin["sub"], "assign_plan", "user", user_id,
                      notes=req.notes, after={"plan_slug": req.plan_slug, "billing_cycle": req.billing_cycle})
    conn.commit()
    conn.close()
    return {"status": "ok", "plan_slug": req.plan_slug, "credits_granted": monthly_credits, "wallet_balance": new_balance}


# ── POST /v1/admin/users/{id}/notes ──────────────────────────────────────

class SupportNoteRequest(BaseModel):
    note: str


@app.post("/v1/admin/users/{user_id}/notes")
def v1_admin_add_note(user_id: int, req: SupportNoteRequest, admin: dict = Depends(get_current_admin)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO support_notes (admin_user_id, target_user_id, note, created_at) VALUES (%s, %s, %s, %s) RETURNING id",
        (admin["sub"], user_id, req.note, int(time.time()))
    )
    note_id = cursor.fetchone()[0]
    conn.commit()
    conn.close()
    return {"status": "ok", "note_id": note_id}


# ── GET /v1/admin/orgs ────────────────────────────────────────────────────

@app.get("/v1/admin/orgs")
def v1_admin_list_orgs(page: int = 1, page_size: int = 30, admin: dict = Depends(get_current_admin)):
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM organizations")
    total = cursor.fetchone()[0]
    cursor.execute("""
        SELECT o.id, o.name, o.slug, u.email as owner_email, p.slug as plan_slug,
               w.balance, o.created_at,
               (SELECT COUNT(*) FROM organization_members WHERE org_id = o.id) as member_count
        FROM organizations o
        JOIN users u ON u.id = o.owner_user_id
        LEFT JOIN plans p ON p.id = o.plan_id
        LEFT JOIN credit_wallets w ON w.org_id = o.id
        ORDER BY o.created_at DESC LIMIT %s OFFSET %s
    """, (page_size, offset))
    orgs = [{
        "id": r[0], "name": r[1], "slug": r[2], "owner_email": r[3],
        "plan_slug": r[4], "wallet_balance": r[5] or 0,
        "created_at": r[6], "member_count": r[7],
    } for r in cursor.fetchall()]
    conn.close()
    return {"orgs": orgs, "total": total, "page": page}


# ── GET /v1/admin/subscriptions ───────────────────────────────────────────

@app.get("/v1/admin/subscriptions")
def v1_admin_list_subscriptions(
    status: str = "active", page: int = 1, page_size: int = 30,
    admin: dict = Depends(get_current_admin),
):
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM subscriptions WHERE status = %s", (status,))
    total = cursor.fetchone()[0]
    cursor.execute("""
        SELECT s.id, u.email, p.slug, s.subscription_type, s.billing_cycle,
               s.status, s.current_period_end, s.created_at, s.cancelled_at
        FROM subscriptions s
        JOIN users u ON u.id = s.user_id
        JOIN plans p ON p.id = s.plan_id
        WHERE s.status = %s
        ORDER BY s.created_at DESC LIMIT %s OFFSET %s
    """, (status, page_size, offset))
    subs = [{
        "id": r[0], "email": r[1], "plan_slug": r[2],
        "subscription_type": r[3], "billing_cycle": r[4],
        "status": r[5], "period_end": r[6],
        "created_at": r[7], "cancelled_at": r[8],
    } for r in cursor.fetchall()]
    conn.close()
    return {"subscriptions": subs, "total": total, "page": page}


# ── GET /v1/admin/transactions ────────────────────────────────────────────

@app.get("/v1/admin/transactions")
def v1_admin_list_transactions(
    page: int = 1, page_size: int = 50,
    tx_type: str | None = None,
    user_email: str | None = None,
    admin: dict = Depends(get_current_admin),
):
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor()
    where, params = "WHERE 1=1", []
    if tx_type:
        where += " AND t.type = %s"; params.append(tx_type)
    if user_email:
        where += " AND u.email LIKE %s"; params.append(f"%{user_email}%")
    cursor.execute(f"""
        SELECT COUNT(*) FROM credit_transactions t
        JOIN credit_wallets w ON w.id = t.wallet_id
        LEFT JOIN users u ON u.id = w.user_id
        {where}
    """, params)
    total = cursor.fetchone()[0]
    cursor.execute(f"""
        SELECT t.id, t.type, t.amount, t.balance_after, t.ref_id, t.description,
               t.expires_at, t.created_at, u.email
        FROM credit_transactions t
        JOIN credit_wallets w ON w.id = t.wallet_id
        LEFT JOIN users u ON u.id = w.user_id
        {where}
        ORDER BY t.created_at DESC LIMIT %s OFFSET %s
    """, params + [page_size, offset])
    txns = [{
        "id": r[0], "type": r[1], "amount": r[2], "balance_after": r[3],
        "ref_id": r[4], "description": r[5], "expires_at": r[6],
        "created_at": r[7], "user_email": r[8],
    } for r in cursor.fetchall()]
    conn.close()
    return {"transactions": txns, "total": total, "page": page}


# ── GET /v1/admin/usage ───────────────────────────────────────────────────

@app.get("/v1/admin/usage")
def v1_admin_usage(
    page: int = 1, page_size: int = 50,
    from_ts: int | None = None, to_ts: int | None = None,
    admin: dict = Depends(get_current_admin),
):
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor()
    where, params = "WHERE 1=1", []
    if from_ts:
        where += " AND l.created_at >= %s"; params.append(from_ts)
    if to_ts:
        where += " AND l.created_at <= %s"; params.append(to_ts)
    cursor.execute(f"SELECT COUNT(*) FROM usage_logs l {where}", params)
    total = cursor.fetchone()[0]
    cursor.execute(f"""
        SELECT l.id, l.model, l.source_lang, l.target_lang,
               l.input_tokens, l.output_tokens, l.credits_charged, l.processing_ms,
               l.finish_reason, l.status, l.created_at, u.email
        FROM usage_logs l
        LEFT JOIN users u ON u.id = l.user_id
        {where}
        ORDER BY l.created_at DESC LIMIT %s OFFSET %s
    """, params + [page_size, offset])
    logs = [{
        "id": r[0], "model": r[1], "source_lang": r[2], "target_lang": r[3],
        "input_tokens": r[4], "output_tokens": r[5], "credits_charged": r[6],
        "processing_ms": r[7], "finish_reason": r[8], "status": r[9],
        "created_at": r[10], "user_email": r[11],
    } for r in cursor.fetchall()]

    # Aggregate stats
    cursor.execute(f"""
        SELECT COALESCE(SUM(input_tokens+output_tokens),0),
               COALESCE(SUM(credits_charged),0),
               COUNT(*),
               COALESCE(AVG(processing_ms),0)
        FROM usage_logs l {where}
    """, params)
    agg = cursor.fetchone()
    conn.close()
    return {
        "logs": logs, "total": total, "page": page,
        "aggregates": {
            "total_tokens": agg[0], "total_credits": agg[1],
            "total_requests": agg[2], "avg_processing_ms": round(agg[3], 1),
        },
    }


# ── GET/PATCH /v1/admin/plans ─────────────────────────────────────────────

@app.get("/v1/admin/plans")
def v1_admin_list_plans(admin: dict = Depends(get_current_admin)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, slug, name, subscription_type, billing_cycle, price_inr, annual_equivalent_inr, annual_discount_pct, monthly_credits, purchased_credits_validity_days, is_active, sort_order FROM plans ORDER BY sort_order")
    plans = [{
        "id": r[0], "slug": r[1], "name": r[2], "subscription_type": r[3],
        "billing_cycle": r[4], "price_inr": r[5], "annual_equivalent_inr": r[6],
        "annual_discount_pct": r[7], "monthly_credits": r[8],
        "purchased_credits_validity_days": r[9],
        "is_active": bool(r[10]), "sort_order": r[11],
    } for r in cursor.fetchall()]
    conn.close()
    return {"plans": plans}


class UpdatePlanRequest(BaseModel):
    name: str | None = None
    price_inr: int | None = None
    annual_equivalent_inr: int | None = None
    annual_discount_pct: int | None = None
    monthly_credits: int | None = None
    purchased_credits_validity_days: int | None = None
    features_json: str | None = None
    is_active: bool | None = None


@app.patch("/v1/admin/plans/{plan_id}")
def v1_admin_update_plan(plan_id: int, req: UpdatePlanRequest, admin: dict = Depends(get_current_admin)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM plans WHERE id = %s", (plan_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Plan not found")
    updates, params = [], []
    for field, val in req.model_dump(exclude_none=True).items():
        updates.append(f"{field} = %s"); params.append(int(val) if isinstance(val, bool) else val)
    if not updates:
        conn.close()
        return {"status": "no_change"}
    cursor.execute(f"UPDATE plans SET {', '.join(updates)} WHERE id = %s", params + [plan_id])
    _log_admin_action(conn, admin["sub"], "update_plan", "plan", plan_id,
                      after=req.model_dump(exclude_none=True))
    conn.commit()
    conn.close()
    return {"status": "updated", "plan_id": plan_id}


# ── GET /v1/admin/overview ────────────────────────────────────────────────

@app.get("/v1/admin/overview")
def v1_admin_overview(admin: dict = Depends(get_current_admin)):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'developer'")
    total_developers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM organizations")
    total_orgs = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM subscriptions WHERE status = 'active'")
    active_subscriptions = cursor.fetchone()[0]

    # MRR: sum of monthly price for active monthly subs + (annual price / 12) for annual subs
    cursor.execute("""
        SELECT COALESCE(SUM(CASE WHEN s.billing_cycle='monthly' THEN p.price_inr
                              ELSE p.price_inr / 12.0 END), 0)
        FROM subscriptions s JOIN plans p ON p.id = s.plan_id
        WHERE s.status = 'active' AND p.price_inr > 0
    """)
    mrr_inr = round(cursor.fetchone()[0], 2)

    cursor.execute("""
        SELECT date(created_at, 'unixepoch') as d, COUNT(*)
        FROM usage_logs
        WHERE created_at >= %s
        GROUP BY d ORDER BY d ASC
    """, (int(time.time()) - 30 * 86400,))
    daily_requests = [{"date": r[0], "requests": r[1]} for r in cursor.fetchall()]

    cursor.execute("""
        SELECT p.slug, COUNT(*) as cnt
        FROM subscriptions s JOIN plans p ON p.id = s.plan_id
        WHERE s.status = 'active'
        GROUP BY p.slug ORDER BY cnt DESC
    """)
    plan_breakdown = [{"plan": r[0], "count": r[1]} for r in cursor.fetchall()]

    conn.close()
    return {
        "total_developers": total_developers,
        "total_orgs": total_orgs,
        "active_subscriptions": active_subscriptions,
        "mrr_inr": mrr_inr,
        "arr_inr": round(mrr_inr * 12, 2),
        "daily_requests_30d": daily_requests,
        "plan_breakdown": plan_breakdown
    }

# ── GET /v1/referrals ────────────────────────────────────────────────

@app.get("/v1/referrals")
def v1_get_referrals(user: dict = Depends(get_current_user)):
    import random, string
    
    def generate_referral_code(email: str):
        base = email.split('@')[0][:4].upper()
        suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
        return f"{base}{suffix}"

    conn = get_db_connection()
    cursor = conn.cursor()
    user_id = int(user["sub"])
    
    cursor.execute("SELECT referral_code FROM users WHERE id = %s", (user_id,))
    code = cursor.fetchone()[0]
    
    if not code:
        # Generate a new unique code
        while True:
            new_code = generate_referral_code(user.get("email", "USER"))
            cursor.execute("SELECT id FROM users WHERE referral_code = %s", (new_code,))
            if not cursor.fetchone():
                break
        cursor.execute("UPDATE users SET referral_code = %s WHERE id = %s", (new_code, user_id))
        code = new_code
        conn.commit()
    
    # Fetch stats
    cursor.execute("SELECT COUNT(*), COALESCE(SUM(bonus_credits), 0) FROM referrals WHERE referrer_user_id = %s AND status = 'credited'", (user_id,))
    cnt, earned = cursor.fetchone()
    
    conn.close()
    return {
        "referral_code": code,
        "total_referred": cnt,
        "total_earned": earned
    }


# ── POST /v1/admin/api-keys/{key}/revoke ─────────────────────────────────

@app.post("/v1/admin/api-keys/{key}/revoke")
def v1_admin_revoke_api_key(key: str, admin: dict = Depends(get_current_admin)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE api_keys SET is_active = 0 WHERE key = %s", (key,))
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="API key not found")
    _log_admin_action(conn, admin["sub"], "revoke_api_key", "api_key", None, notes=f"key={key[:12]}...")
    conn.commit()
    conn.close()
    return {"status": "revoked", "key": key[:12] + "..."}


# ══════════════════════════════════════════════════════════════════════════


if __name__ == "__main__":
    # pyrefly: ignore [missing-import]
    import uvicorn
    print("Backend API running on http://127.0.0.1:5001")
    uvicorn.run("backend_server:app", host="0.0.0.0", port=5001, reload=True)
