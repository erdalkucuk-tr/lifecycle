import os
import time
# Force localhost for testing outside Docker
os.environ["DATABASE_URL"] = "postgresql+asyncpg://admin:admin@localhost:5433/lifecycle"

import sys
import traceback

# Add parent directory to path so we can import services
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_db_session_sync
from orm import UserTable, StrategyMarketplaceItemTable, StrategySubscriptionTable
from services.marketplace_service import marketplace_service

def verify_marketplace_flow():
    print("🚀 Starting Marketplace Ecosystem Verification...")
    
    dev_id = None
    user_id = None
    strat_id = None
    
    try:
        with get_db_session_sync() as db:
            # 1. Create Dummy Users (Developer & Consumer)
            print("Creating dummy users...")
            dev_email = f"dev_{int(time.time())}@test.com"
            user_email = f"consumer_{int(time.time())}@test.com"
            
            dev = UserTable(email=dev_email, role="USER", is_active=True, password_hash="hash")
            consumer = UserTable(email=user_email, role="USER", is_active=True, password_hash="hash")
            
            db.add(dev)
            db.add(consumer)
            db.commit()
            db.refresh(dev)
            db.refresh(consumer)
            
            dev_id = dev.id
            user_id = consumer.id
            print(f"✅ Created Developer (ID: {dev_id}) and Consumer (ID: {user_id})")

            # 2. Publish Strategy
            print("Publishing Strategy...")
            # This uses the service logic involving DB write + verification (mocked)
            strategy = marketplace_service.publish_strategy(
                author_id=str(dev_id),
                name="Super Profit V1",
                desc="Guaranteed profit* (*terms apply)",
                price=9.99,
                code="def strategy(data): return 'BUY'"
            )
            strat_id = int(strategy.id)
            print(f"✅ Strategy Published: {strategy.name} (ID: {strat_id})")
            
            # Verify it's in the list
            items = marketplace_service.get_marketplace_items()
            if any(str(i.id) == str(strat_id) for i in items):
                print("✅ Strategy visible in Marketplace list")
            else:
                print("❌ ERROR: Strategy NOT found in listing!")

            # 3. Purchase Strategy
            print("Purchasing Strategy...")
            success = marketplace_service.purchase_strategy(str(user_id), str(strat_id))
            
            if success:
                print("✅ Purchase successful")
            else:
                print("❌ Purchase failed")
                return

            # 4. Verify Subscription & Counts
            print("Verifying Subscription Records...")
            # Check Subscription Table
            sub = db.query(StrategySubscriptionTable).filter(
                StrategySubscriptionTable.user_id == user_id,
                StrategySubscriptionTable.strategy_id == strat_id
            ).first()
            
            if sub and sub.status == "ACTIVE":
                print(f"✅ Active Subscription Found (Expires: {sub.expires_at})")
            else:
                print("❌ ERROR: Subscription record not found or inactive")
            
            # Check Download Count
            strat_record = db.query(StrategyMarketplaceItemTable).filter(
                StrategyMarketplaceItemTable.id == strat_id
            ).first()
            
            if strat_record.active_subscribers == 1:
                print("✅ Subscriber count incremented correctly")
            else:
                print(f"❌ ERROR: Subscriber count mismatch. Expected 1, got {strat_record.active_subscribers}")

            print("🎉 SUCCESS: Marketplace Flow Verified!")

    except Exception as e:
        print("\n\n❌ FATAL ERROR during verification:")
        print(str(e))
        traceback.print_exc()
    
    finally:
        # Cleanup
        if dev_id and user_id and strat_id:
            print("Cleaning up test data...")
            try:
                with get_db_session_sync() as db:
                     db.query(StrategySubscriptionTable).filter(StrategySubscriptionTable.user_id == user_id).delete()
                     db.query(StrategyMarketplaceItemTable).filter(StrategyMarketplaceItemTable.id == strat_id).delete()
                     db.query(UserTable).filter(UserTable.id.in_([dev_id, user_id])).delete()
                     db.commit()
                print("✅ Cleanup Complete")
            except Exception as e:
                print(f"Cleanup failed: {e}")

if __name__ == "__main__":
    verify_marketplace_flow()
