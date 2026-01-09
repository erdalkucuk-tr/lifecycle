import logging
import asyncio
import sys
import os

# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

ADMIN_EMAIL = ADMIN_CONFIG["default_email"]
ADMIN_PASSWORD = ADMIN_CONFIG[os.environ.get("SECRET_KEY")]

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
logger = logging.getLogger("lifecycle-core.seeder")


def get_password_hash(password):
    """Automated docstring for get_password_hash."""
    return pwd_context.hash(password)


async def seed_admin_user():
    """
    Ensures that the default admin user exists and has the known password.
    This is critical for system recovery when login fails.
    """
    logger.info(f"👤 Seeding Admin User: {ADMIN_EMAIL}")

    hashed_password = get_password_hash(ADMIN_PASSWORD)

    async with engine.begin() as conn:
        # 1. Self-Correction: Fix Missing Columns in Users Table (Common migration issue)
        try:
            logger.info("🔧 Checking/Fixing Users Table Schema...")
            await conn.execute(
                text(
                    """
                DO $$ 
                BEGIN 
                    -- Add hashed_password if missing
                    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='hashed_password') THEN 
                        ALTER TABLE users ADD COLUMN hashed_password VARCHAR;
                    END IF;
                    
                    -- Add role if missing
                    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='role') THEN 
                        ALTER TABLE users ADD COLUMN role VARCHAR DEFAULT 'user';
                    END IF;

                    -- Add is_active if missing
                    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='is_active') THEN 
                        ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT true;
                    END IF;

                    -- Add is_approved if missing 
                    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='is_approved') THEN 
                        ALTER TABLE users ADD COLUMN is_approved BOOLEAN DEFAULT false;
                    END IF;
                END $$;
            """
                )
            )
            logger.info("✅ Users Table Schema Verified.")
        except Exception as e:
            logger.warning(f"⚠️ Schema correction warning (might be ok): {e}")

        # 2 Check if user exists
        result = await conn.execute(
            text("SELECT id FROM users WHERE email = :email"), {"email": ADMIN_EMAIL}
        )
        user = result.fetchone()

        if user:
            logger.info("ℹ️ User exists. Updating password...")
            await conn.execute(
                text(
                    """
                UPDATE users 
                SET hashed_password = :pwd, 
                    role = 'super_admin',
                    is_active = true,
                    is_approved = true
                WHERE email = :email
            """
                ),
                {"pwd": hashed_password, "email": ADMIN_EMAIL},
            )
            logger.info("✅ Password RESET successful.")
        else:
            logger.info("ℹ️ User not found. Creating new Super Admin...")
            await conn.execute(
                text(
                    """
                INSERT INTO users (email, hashed_password, role, is_active, is_approved, created_at)
                VALUES (:email, :pwd, 'super_admin', true, true, NOW())
            """
                ),
                {"email": ADMIN_EMAIL, "pwd": hashed_password},
            )
            logger.info("✅ Admin CREATED successful.")


if __name__ == "__main__":
    # Allow running as standalone script
    asyncio.run(seed_admin_user())