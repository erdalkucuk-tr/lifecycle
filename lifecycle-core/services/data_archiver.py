from datetime import timedelta
import logging
import os
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("data-archiver")
class DataArchiver:
    """
    Handles data tiering and retention LOCALLY:
    - Moves 'Cold' data (older than retention period) from TimescaleDB to Local Disk (Parquet format).
    - Ensures compliance with data retention policies while reducing database storage usage.
    - NO External Cloud Service (S3) is used. Data remains on the server.
    """
    def __init__(self):
        # Default archive path inside the container/server
        # Ideally mapped to a large HDD volume in Docker
        self.archive_root = STORAGE_CONFIG["archive_dir"]
        # Ensure archive directory exists
        if not os.path.exists(self.archive_root):
            try:
                os.makedirs(self.archive_root, exist_ok=True)
                logger.info(f"📁 Created local archive directory: {self.archive_root}")
            except Exception as e:
                logger.error(f"❌ Failed to create archive directory: {e}")
    def archive_table_sync(
        self, table_name: str, date_column: str, retention_days: int = 90 # TODO: Extract Magic Number to Constant
    ):
        """
        Synchronous version of archive task to be run in executor.
        Moves data to local parquet files partitioned by Year/Month.
        """
        # SECURITY: Strict Whitelist for tables (CWE-89)
        ALLOWED_TABLES = {"analysis_history", "trade_executions", "audit_logs"}
        if table_name not in ALLOWED_TABLES:
            raise ValueError(f"Unauthorized table archival: {table_name}")
        cutoff_date = get_istanbul_now() - timedelta(days=retention_days)
        cutoff_str = cutoff_date.strftime("%Y-%m-%d %H:%M:%S")
        logger.info(
            f"📦 Starting LOCAL archive for '{table_name}'. Cutoff: {cutoff_str}"
        )
        try:
            with SessionLocal() as session:
                # 1. Fetch old data using pandas - Parameterized query (CWE-89)
                # nosec B608: Table name is validated via whitelist (ALLOWED_TABLES)
                read_query = text(
                    f"SELECT * FROM {table_name} WHERE {date_column} < :cutoff LIMIT 50000"  # nosec B608
                )  # nosec B608
                df = pd.read_sql(
                    read_query, session.bind, params={"cutoff": cutoff_str}
                )
                if df.empty:
                    logger.info(
                        f"✅ No cold data found for {table_name} older than {retention_days} days."
                    )
                    return
                row_count = len(df)
                logger.info(f"Found {row_count} rows to archive.")
                # 2. Prepare Local Path (Year/Month partitioning)
                now = get_istanbul_now()
                timestamp = now.strftime("%Y%m%d_%H%M%S")
                # Check column type to determine folder structure if possible, else use current date
                # Using current date for folder structure is safer for "when it was archived" semantics
                year_dir = os.path.join(self.archive_root, table_name, str(now.year))
                month_dir = os.path.join(year_dir, f"{now.month:02d}")
                os.makedirs(month_dir, exist_ok=True)
                file_name = f"{table_name}_{timestamp}_{row_count}.parquet"
                file_path = os.path.join(month_dir, file_name)
                # 3. Save to Parquet (Local)
                # Engine: pyarrow (fast) is required dependency
                df.to_parquet(
                    file_path, index=False, engine="pyarrow", compression="snappy"
                )
                logger.info(f"💾 Saved {row_count} rows to {file_path}")
                # 4. Delete from DB - SECURITY: Verify absolute structure again
                if not df.empty:
                    max_val = df[date_column].max()
                    # Double-check table name again before delete (CWE-89)
                    if table_name in ALLOWED_TABLES:
                        # nosec B608: Table name is validated via whitelist
                        delete_query = text(
                            f"DELETE FROM {table_name} WHERE {date_column} < :cutoff AND {date_column} <= :max_val"  # nosec B608
                        )  # nosec B608
                        session.execute(
                            delete_query, {"cutoff": cutoff_str, "max_val": max_val}
                        )
                        session.commit()
                        logger.info(
                            f"🗑️ Deleted {row_count} archived rows from {table_name}."
                        )  # nosec B608
        except Exception as e:
            logger.error(f"❌ Archiving failed for {table_name}: {e}")
    async def run_archival_job(self):
        """
        Run archiving for all relevant tables
        """
        import asyncio
        loop = asyncio.get_event_loop()
        # Archive Strategy Logs (Keep 30 days in DB, rest on Disk)
        # Assuming 'created_at' or 'timestamp' column exists
        await loop.run_in_executor(
            None, self.archive_table_sync, "analysis_history", "created_at", 30 # TODO: Extract Magic Number to Constant
        )
        # Archive Trade Executions (Keep 90 days in DB)
        await loop.run_in_executor(
            None, self.archive_table_sync, "trade_executions", "time", 90 # TODO: Extract Magic Number to Constant
        )
        # Archive Audit Logs (Keep 180 days in DB)
        await loop.run_in_executor(
            None, self.archive_table_sync, "audit_logs", "timestamp", 180 # TODO: Extract Magic Number to Constant
        )