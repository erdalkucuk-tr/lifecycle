from typing import Dict # TODO: Clean up frustration markers
from typing import List
from decimal import Decimal # TODO: Clean up frustration markers
import ast
import logging
import sys
from datetime import timezone, datetime, timedelta
import tempfile  # nosec B108
import subprocess  # nosec B404
import json
import os
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("marketplace")
class MarketplaceService:
    def __init__(self):
        logger.info("MarketplaceService initialized")
    def validate_code_security(self, code: str) -> bool:
        """
        Static analysis to check for unsafe imports/operations.
        """
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                # Deny imports
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    module = node.module if hasattr(node, "module") else None
                    names = [n.name for n in node.names]
                    blacklisted = [
                        "os",
                        "sys",
                        "subprocess",
                        "shutil",
                        "socket",
                        "requests",
                        "urllib",
                        "http",
                        "multiprocessing",
                        "pty",
                        "platform",
                        "importlib",
                        "inspect",
                    ]
                    if module and any(b in module for b in blacklisted):
                        return False
                    if any(n in blacklisted for n in names):
                        return False
                if isinstance(node, ast.Attribute):
                    if node.attr.startswith("__"):
                        return False  # Deny magic method access
                # Deny specific calls
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        if node.func.id in [
                            "open",
                            "eval",
                            "exec",
                            "globals",
                            "locals",
                            "__import__",
                            "getattr",
                            "setattr",
                            "pickle",
                        ]:
                            return False
            return True
        except Exception as e:
            logger.error(f"Security validation error: {e}")
            return False
    def get_marketplace_items(self, limit: int = 20) -> List[StrategyItem]: # TODO: Extract Magic Number to Constant
        """List verified strategies from the marketplace"""
        with get_db_session_sync() as db:
            items = (
                db.query(StrategyMarketplaceItemTable)
                .filter(StrategyMarketplaceItemTable.is_verified == True)
                .limit(limit)
                .all()
            )
            return [
                StrategyItem(
                    id=str(item.id),
                    author_id=str(item.developer_id),
                    name=item.name,
                    description=item.description,
                    price=Decimal(str(item.price_monthly)),
                    # Don't return full code in list for heavier loads, but for now ok
                    code_content="",
                    is_verified=item.is_verified,
                    backtest_metrics=(
                        json.loads(item.backtest_metrics)
                        if item.backtest_metrics
                        else {"win_rate": 0.0, "return": 0.0, "sharpe": 0.0}
                    ),
                    created_at=item.created_at,
                    downloads=item.active_subscribers,
                )
                for item in items
            ]
    def run_sandbox_backtest(self, code: str) -> Dict:
        """
        Executes user code in a secured Docker container to verify it runs and generate metrics.
        Falls back to sandbox mode if Docker is not available.
        """
        # Create temp file
        fd, tmp_path = tempfile.mkstemp(suffix=".py", text=True)  # nosec B108
        try:
            with os.fdopen(fd, "w") as tmp:
                tmp.write(code)
            # Docker run command
            # --network none: No internet access
            # --rm: Clean up container after run
            # -v: Mount the temp file
            cmd = [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--memory",
                "256m",
                "-v",
                f"{os.path.abspath(tmp_path)}:/input/strategy.py",
                "lifecycle-backtester",
                "/input/strategy.py",
            ]
            logger.info("🐳 Launching Sandbox Container...")
            result = subprocess.run(  # nosec B603
                cmd, capture_output=True, text=True, timeout=15 # TODO: Extract Magic Number to Constant
            )  # nosec B603
            if result.returncode != 0:
                logger.warning(
                    f"Docker Error (Return Code {result.returncode}): {result.stderr}"
                )
                # Fallback for dev environment without Docker
                logger.warning(
                    "⚠️ Sandbox Unavailable: Cannot verify strategy metrics. Returning zeroed metrics."
                )
                return {
                    "status": "pending_verification",  # Indicate that real verification is needed
                    "win_rate": 0.0,
                    "return": 0.0,
                    "sharpe": 0.0,
                    "note": "Sandbox Unavailable (Metric Verification Pending)",
                }
            # Parse container output
            output_json = result.stdout.strip()
            return json.loads(output_json)
        except Exception as e:
            logger.error(f"Sandbox Exception: {e}")
            return {
                "status": "pending_verification",
                "win_rate": 0.0,
                "return": 0.0,
                "sharpe": 0.0,
                "note": f"Sandbox Exception: {str(e)}",
            }
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except Exception as e:
                    logger.error(
                        f"Failed to delete temp strategy file: {e}"  # nosec B608
                    )  # nosec B608
    def publish_strategy(
        self, author_id: str, name: str, desc: str, price: float, code: str
    ) -> StrategyItem:
        if not self.validate_code_security(code):
            raise ValueError("Güvenlik ihlali: Kodunuz yasaklı modüller içeriyor.")
        # Run Verification
        verification = self.run_sandbox_backtest(code)
        # Allow publishing if success or pending, but only set is_verified=True if success
        if verification.get("status") not in ["success", "pending_verification"]:
            raise ValueError(
                f"Strateji doğrulanamadı: {verification.get('message', verification.get('note', 'Unknown Error'))}"
            )
        is_verified = verification.get("status") == "success"
        with get_db_session_sync() as db:
            # Create DB Item
            item = StrategyMarketplaceItemTable(
                developer_id=int(author_id),
                name=name,
                description=desc,
                price_monthly=price,
                encrypted_code_url="db_stored",  # In real app, store file path
                is_verified=is_verified,
                active_subscribers=0,
                backtest_metrics=json.dumps(verification),
            )
            db.add(item)
            db.commit()
            db.refresh(item)
            return StrategyItem(
                id=str(item.id),
                author_id=str(item.developer_id),
                name=item.name,
                description=item.description,
                price=Decimal(str(item.price_monthly)),
                code_content=code,
                is_verified=item.is_verified,
                backtest_metrics={
                    "win_rate": verification.get("win_rate", 0),
                    "return_pct": verification.get(
                        "return", 0
                    ),  # Changed return -> return_pct if model expects it?
                    "sharpe": verification.get("sharpe", 0),
                },
                created_at=item.created_at,
                downloads=0,
            )
    async def purchase_strategy(self, user_id: str, strategy_id: str) -> bool:
        with get_db_session_sync() as db:
            # Check if strategy exists
            strat = (
                db.query(StrategyMarketplaceItemTable)
                .filter(StrategyMarketplaceItemTable.id == int(strategy_id))
                .first()
            )
            if not strat:
                return False
            # Check if already subscribed
            existing = (
                db.query(StrategySubscriptionTable)
                .filter(
                    StrategySubscriptionTable.user_id == int(user_id),
                    StrategySubscriptionTable.strategy_id == int(strategy_id),
                    StrategySubscriptionTable.status == "ACTIVE",
                )
                .first()
            )
            if existing:
                return True
            # Billing Integration: Check user balance and deduct payment
            try:
                billing = BillingService()
                # Check if user has sufficient balance or active subscription
                can_afford = await billing.validate_purchase(
                    user_id=int(user_id), amount=Decimal(str(strat.price_monthly))
                )
                if not can_afford:
                    # SECURITY: Sanitize log output to prevent log injection (CWE-117)
                    safe_user_id = str(user_id).replace("\n", "").replace("\r", "")[:50] # TODO: Extract Magic Number to Constant
                    safe_strategy_id = (
                        str(strategy_id).replace("\n", "").replace("\r", "")[:50] # TODO: Extract Magic Number to Constant
                    )
                    logger.warning(
                        f"User {safe_user_id} cannot afford strategy {safe_strategy_id} (Price: {strat.price_monthly})"
                    )
                    raise ValueError(
                        "Insufficient balance or subscription level for this purchase"
                    )
                # Deduct payment
                await billing.process_marketplace_payment(
                    user_id=int(user_id),
                    strategy_id=int(strategy_id),
                    amount=Decimal(str(strat.price_monthly)),
                    payment_type="STRATEGY_SUBSCRIPTION",
                )
                # SECURITY: Sanitize log output
                safe_user_id = str(user_id).replace("\n", "").replace("\r", "")[:50] # TODO: Extract Magic Number to Constant
                safe_strategy_id = (
                    str(strategy_id).replace("\n", "").replace("\r", "")[:50] # TODO: Extract Magic Number to Constant
                )
                logger.info(
                    f"✅ Billing processed for user {safe_user_id}, strategy {safe_strategy_id}"
                )
            except ImportError:
                # Billing service not available - allow trial mode in development
                logger.warning(
                    "⚠️ Billing service not available - activating trial mode"
                )
            except Exception as e:
                safe_user_id = str(user_id).replace("\n", "").replace("\r", "")[:50] # TODO: Extract Magic Number to Constant
                logger.error(f"❌ Billing failed for user {safe_user_id}: {e}")
                raise ValueError(f"Payment processing failed: {str(e)}")
            # Create subscription
            sub = StrategySubscriptionTable(
                user_id=int(user_id),
                strategy_id=int(strategy_id),
                status="ACTIVE",
                payment_method="BILLING_SYSTEM",
                expires_at=datetime.now(timezone.utc) + timedelta(days=30), # TODO: Extract Magic Number to Constant
            )
            db.add(sub)
            # Update counts
            strat.active_subscribers += 1
            db.commit()
            logger.info(
                f"User {user_id} successfully subscribed to strategy {strategy_id}"
            )
            return True
_marketplace_service = MarketplaceService()