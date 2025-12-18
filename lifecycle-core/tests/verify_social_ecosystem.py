import os
import time
# Force localhost for testing outside Docker
os.environ["DATABASE_URL"] = "postgresql+asyncpg://admin:admin@localhost:5433/lifecycle"

import sys
import traceback

# Add parent directory to path so we can import services
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_db_session_sync
from orm import UserTable, SocialProfileTable, CopyTradeRelationTable
from services.social_service import social_service
from services.copy_trading import copy_trading_service
from services.paper_trading import get_paper_engine

def verify_social_flow():
    print("🚀 Starting Social Ecosystem Verification...")
    
    from sqlalchemy import text
    
    try:
        with get_db_session_sync() as db:
            # 0. Quick Migration for Local DB (if fields missing)
            try:
                print("🔧 Checking Schema...")
                db.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS binance_id VARCHAR"))
                db.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_approved BOOLEAN DEFAULT FALSE"))
                db.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS approved_by INTEGER"))
                db.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS approved_at TIMESTAMP WITH TIME ZONE"))
                db.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS encrypted_api_key VARCHAR"))
                db.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS encrypted_api_secret VARCHAR"))
                db.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login TIMESTAMP WITH TIME ZONE"))
                db.commit()
                print("✅ Schema Patched (if needed)")
            except Exception as e:
                print(f"⚠️ Schema Patch Warning: {e}")
                db.rollback()

            # 1. Create Dummy Users
            print("Creating dummy users...")
            leader_email = f"leader_{int(time.time())}@test.com"
            follower_email = f"follower_{int(time.time())}@test.com"
            
            leader = UserTable(email=leader_email, role="USER", is_active=True, password_hash="hash")
            follower = UserTable(email=follower_email, role="USER", is_active=True, password_hash="hash")
            
            db.add(leader)
            db.add(follower)
            db.commit()
            db.refresh(leader)
            db.refresh(follower)
            
            leader_id = leader.id
            follower_id = follower.id
            print(f"✅ Created Leader (ID: {leader_id}) and Follower (ID: {follower_id})")

            try:
                # 2. Create Social Profile for Leader
                print("Creating Social Profile for Leader...")
                profile = SocialProfileTable(
                    user_id=leader_id,
                    slug=f"trader_{leader_id}",
                    bio="Best trader ever",
                    is_public=True,
                    success_fee_pct=10
                )
                db.add(profile)
                db.commit()
                print("✅ Social Profile Created")

                # 3. Follow the Leader
                print("Following the leader...")
                relation = social_service.follow_trader(follower_id, leader_id, amount=1000.0)
                print(f"✅ Followed. Allocated: {relation.allocated_amount}")

                # 4. Trigger Leader Trade
                print("Triggering Leader Trade (BTCUSDT BUY)...")
                copy_trading_service.on_leader_trade(
                    leader_id=str(leader_id),
                    symbol="BTCUSDT",
                    side="BUY",
                    price=50000.0,
                    quantity_pct=0.1
                )
                print("✅ Leader Trade Triggered")

                # 5. Verify Follower Trade in Paper Engine
                print("Verifying Follower's Paper Engine...")
                follower_engine = get_paper_engine(str(follower_id))
                
                # Check positions
                positions = follower_engine.positions
                found = False
                for key, pos in positions.items():
                    if pos.symbol == "BTCUSDT":
                        print(f"✅ FOUND FOLLOWER POSITION: {pos.symbol} Size: {pos.quantity} Entry: {pos.entry_price}")
                        found = True
                        break
                
                if not found:
                    print("❌ ERROR: No position found for follower!")
                    if follower_engine.orders:
                        print("Last Order:", follower_engine.orders[-1])
                else:
                    print("🎉 SUCCESS: Copy Trading Flow Verified!")

            finally:
                # Cleanup
                print("Cleaning up test data...")
                db.query(CopyTradeRelationTable).filter(CopyTradeRelationTable.follower_id == follower_id).delete()
                db.query(SocialProfileTable).filter(SocialProfileTable.user_id == leader_id).delete()
                db.query(UserTable).filter(UserTable.id.in_([leader_id, follower_id])).delete()
                db.commit()
                print("✅ Cleanup Complete")

    except Exception as e:
        print("\n\n❌ FATAL ERROR during verification:")
        print(str(e))
        traceback.print_exc()

if __name__ == "__main__":
    verify_social_flow()
