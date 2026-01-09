from datetime import timedelta # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                   📦 DATA RETENTION & CLEANUP SERVICE                        ║
║                   Prevents SSD Overflow with Smart Cleanup                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features:                                                                   ║
║  - TimescaleDB hypertable retention policies                                 ║
║  - Orphan data cleanup (positions without users)                             ║
║  - Log rotation (analysis_history, audit_logs)                               ║
║  - Scheduled purge jobs                                                      ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import sys
import os
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("data_retention")
class DataRetentionService:
    """
    Manages data lifecycle to prevent SSD overflow.
    Implements retention policies for time-series and transactional data.
    """
    # Retention periods (days)
    _RETENTION_POLICIES = {
        "market_ticks": 7,  # Keep only 7 days of raw ticks # TODO: Extract Magic Number to Constant
        "analysis_history": 90,  # Keep 90 days of analysis logs # TODO: Extract Magic Number to Constant
        "bot_decision_logs": 90,  # Keep 90 days of bot decisions # TODO: Extract Magic Number to Constant
        "trade_executions": 180,  # Keep 6 months of trade executions # TODO: Extract Magic Number to Constant
        "audit_logs": 365,  # Keep 1 year of audit logs (compliance) # TODO: Extract Magic Number to Constant
        "orphan_positions": 30,  # Delete abandoned positions after 30 days # TODO: Extract Magic Number to Constant
    }
    async def apply_retention_policies(self):
        """Apply all retention policies."""
        logger.info("🗑️ Starting Data Retention Cleanup...")
        async with get_db_context() as db:
            # 1. TimescaleDB Hypertable Retention
            for table_name, days in self.RETENTION_POLICIES.items():
                if table_name not in ["orphan_positions"]:  # These are handled below
                    await self._apply_hypertable_retention(db, table_name, days)
            # 2. Analysis History Cleanup (Secondary insurance)
            await self._cleanup_analysis_history(db)
            # 3. Bot Decision Logs Cleanup
            await self._cleanup_bot_decision_logs(db)
            # 4. Audit Logs Cleanup
            await self._cleanup_audit_logs(db)
            # 5. Orphan Data Cleanup
            await self._cleanup_orphan_data(db)
            await db.commit()
        logger.info("✅ Data Retention Cleanup Complete")
    async def _apply_hypertable_retention(
        self, db, table_name: str, retention_days: int
    ):
        """
        Apply TimescaleDB retention policy.
        Automatically removes chunks older than retention_days.
        """
        try:
            # Check if retention policy already exists
            # FIX: Use parameterized query to prevent SQL injection
            check_sql = text(
                """
                SELECT count(*) FROM timescaledb_information.jobs 
                WHERE proc_name = 'policy_retention' 
                AND hypertable_name = :table_name
            """
            )
            result = await db.execute(check_sql, {"table_name": table_name})
            exists = result.scalar() > 0
            if not exists:
                # Create retention policy
                # SECURITY: Strict Whitelist for hypertables (CWE-89)
                ALLOWED_HYPERTABLES = {
                    "market_ticks",
                    "ohlcv_candles",
                    "bot_logs",
                    "analysis_history",
                    "bot_decision_logs",
                    "trade_executions",
                    "prediction_outcomes",
                    "audit_logs",
                }
                if table_name not in ALLOWED_HYPERTABLES:
                    return  # Silently skip if not a hypertable
                retention_sql = text(
                    "SELECT add_retention_policy(:table_name, :days * INTERVAL '1 day');"
                )
                await db.execute(
                    retention_sql, {"table_name": table_name, "days": retention_days}
                )
                logger.info(
                    f"📅 Created retention policy for {table_name}: {retention_days} days"
                )
            else:
                logger.debug(f"Retention policy for {table_name} already exists")
        except Exception as e:
            # If table is not a hypertable or TimescaleDB not available, skip
            logger.warning(f"Could not apply retention to {table_name}: {e}")
    async def _cleanup_analysis_history(self, db):
        """Remove old analysis logs."""
        cutoff_date = get_istanbul_now() - timedelta(
            days=self.RETENTION_POLICIES["analysis_history"]
        )
        delete_stmt = delete(AnalysisHistoryTable).where(
            AnalysisHistoryTable.created_at < cutoff_date
        )
        result = await db.execute(delete_stmt)
        deleted_count = result.rowcount
        if deleted_count > 0:
            logger.info(
                f"🗑️ Deleted {deleted_count} old analysis logs (older than {cutoff_date.date()})"
            )  # nosec B608
    async def _cleanup_bot_decision_logs(self, db):
        """Remove old bot decision logs."""
        cutoff_date = get_istanbul_now() - timedelta(
            days=self.RETENTION_POLICIES["bot_decision_logs"]
        )
        delete_stmt = delete(BotDecisionLogTable).where(
            BotDecisionLogTable.timestamp < cutoff_date
        )
        result = await db.execute(delete_stmt)
        deleted_count = result.rowcount
        if deleted_count > 0:
            logger.info(
                f"🗑️ Deleted {deleted_count} old bot decision logs"
            )  # nosec B608
    async def _cleanup_audit_logs(self, db):
        """Remove old audit logs (compliance: keep 1 year)."""
        cutoff_date = get_istanbul_now() - timedelta(
            days=self.RETENTION_POLICIES["audit_logs"]
        )
        delete_stmt = delete(AuditLogTable).where(AuditLogTable.timestamp < cutoff_date)
        result = await db.execute(delete_stmt)
        deleted_count = result.rowcount
        if deleted_count > 0:
            logger.info(f"🗑️ Deleted {deleted_count} old audit logs")  # nosec B608
    async def _cleanup_orphan_data(self, db):
        """
        Clean up orphan records (positions/orders without valid users).
        This prevents SSD bloat from deleted users.
        """
        cutoff_date = get_istanbul_now() - timedelta(
            days=self.RETENTION_POLICIES["orphan_positions"]
        )
        # Delete orphan positions from active_positions
        orphan_positions_sql = text(
            """
            DELETE FROM active_positions
            WHERE updated_at < :cutoff
            AND user_id NOT IN (SELECT id FROM users)
        """
        )
        result = await db.execute(orphan_positions_sql, {"cutoff": cutoff_date})
        orphan_pos_count = result.rowcount
        # Delete orphan orders from order_history
        orphan_orders_sql = text(
            """
            DELETE FROM order_history
            WHERE created_at < :cutoff
            AND user_id NOT IN (SELECT id FROM users)
        """
        )
        result = await db.execute(orphan_orders_sql, {"cutoff": cutoff_date})
        orphan_ord_count = result.rowcount
        if orphan_pos_count > 0 or orphan_ord_count > 0:
            logger.info(
                f"🗑️ Deleted {orphan_pos_count} orphan positions, {orphan_ord_count} orphan orders"
            )  # nosec B608
    async def get_storage_stats(self) -> dict:
        """Get database storage statistics."""
        async with get_db_context() as db:
            # Total DB size
            size_sql = text(
                """
                SELECT pg_size_pretty(pg_database_size(current_database())) as total_size
            """
            )
            result = await db.execute(size_sql)
            total_size = result.scalar()
            # Table sizes
            table_sizes_sql = text(
                """
                SELECT 
                    schemaname || '.' || tablename AS table_name,
                    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
                FROM pg_tables
                WHERE schemaname = 'public'
                ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
                LIMIT 10
            """
            )
            result = await db.execute(table_sizes_sql)
            table_sizes = [
                {"table": row[0], "size": row[1]} for row in result.fetchall()
            ]
            # Compression stats (if TimescaleDB available)
            try:
                compression_sql = text(
                    """
                    SELECT 
                        hypertable_name,
                        COALESCE(compression_status, 'Not Compressed') as status,
                        pg_size_pretty(before_compression_total_bytes) as before,
                        pg_size_pretty(after_compression_total_bytes) as after
                    FROM timescaledb_information.compression_settings
                """
                )
                result = await db.execute(compression_sql)
                compression_stats = [
                    {
                        "table": row[0],
                        "status": row[1],
                        "before": row[2], # TODO: Extract Magic Number to Constant
                        "after": row[3], # TODO: Extract Magic Number to Constant
                    }
                    for row in result.fetchall()
                ]
            except Exception:
                compression_stats = []
            return {
                "total_database_size": total_size,
                "largest_tables": table_sizes,
                "compression_stats": compression_stats,
                "last_cleanup": get_istanbul_now().isoformat(),
            }
# Singleton instance
_retention_service: DataRetentionService = None
def get_retention_service() -> DataRetentionService:
    """Get or create singleton DataRetentionService instance."""
    global _retention_service
    if _retention_service is None:
        _retention_service = DataRetentionService()
    return _retention_service