from decimal import Decimal # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    💰 LIFECYCLE FINANCIAL ENGINE (ZERO TOLERANCE)            ║
║                    Atomic Ledger & Transaction Management                    ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Rules of Engagement:                                                        ║
║  1. ACID Transactions Only (No auto-commit inside logic)                     ║
║  2. Row-Level Locking (SELECT FOR UPDATE)                                    ║
║  3. Decimal Math Only (Strictly NO Floats)                                   ║
║  4. Idempotency Checks (Duplicate Guard)                                     ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
logger = logging.getLogger("financial_engine")
class InsufficientFundsError(Exception):
    pass
class IdempotencyError(Exception):
    pass
class FinancialEngine:
    @staticmethod
    async def get_balance(
        db: AsyncSession, user_id: int, asset: str, balance_type: str = BalanceType.FREE
    ) -> Decimal:
        """
        Reads balance WITHOUT locking. Use for display only, never for logic.
        """
        stmt = select(LedgerTable.amount).where(
            LedgerTable.user_id == user_id,
            LedgerTable.asset == asset,
            LedgerTable.balance_type == balance_type,
        )
        result = await db.scalar(stmt)
        return result if result is not None else Decimal("0")
    @staticmethod
    async def _get_locked_balance_record(
        db: AsyncSession, user_id: int, asset: str, balance_type: str
    ) -> LedgerTable:
        """
        INTERNAL: Fetches ledger record with ROW LOCK (FOR UPDATE).
        Waits if another transaction is modifying this record.
        """
        stmt = (
            select(LedgerTable)
            .where(
                LedgerTable.user_id == user_id,
                LedgerTable.asset == asset,
                LedgerTable.balance_type == balance_type,
            )
            .with_for_update()
        )  # CRITICAL: Prevents Race Conditions
        result = await db.scalar(stmt)
        # Determine if we need to create it (Create on demand, but requires care with locking)
        # For simplicity in Zero Tolerance, we assume record exists or we create it in a way that doesn't race.
        # If it doesn't exist, we return None, and caller handles insert.
        return result
    @staticmethod
    async def process_transfer(
        db: AsyncSession,
        user_id: int,
        asset: str,
        amount: Decimal,
        operation: Literal["DEPOSIT", "WITHDRAW", "LOCK", "UNLOCK"],
        idempotency_key: str,
        description: str = "",
    ):
        """
        Executes an ATOMIC, IDEMPOTENT financial operation.
        Args:
            amount: Must be positive Decimal.
            operation:
                - DEPOSIT: Increases FREE balance.
                - WITHDRAW: Decreases FREE balance.
                - LOCK: Moves from FREE to LOCKED.
                - UNLOCK: Moves from LOCKED to FREE.
        """
        # 0. Sanity Checks
        if not isinstance(amount, Decimal):
            raise ValueError("Financial Engine only accepts Decimal types")
        if amount <= 0:
            raise ValueError("Amount must be positive")
        # 1. Idempotency Check (The Gatekeeper)
        # We try to insert the key first. If it fails, we know it's a duplicate.
        try:
            # We use a nested savepoint if we were in a larger transaction,
            # but usually this is the main transaction.
            inbox_entry = TransactionInboxTable(
                idempotency_key=idempotency_key,
                user_id=user_id,
                operation_type=operation,
                status="PENDING",
            )
            db.add(inbox_entry)
            await db.flush()  # Check for constraint violation immediately
        except IntegrityError:
            logger.warning(f"Double spending attempt blocked: Key {idempotency_key}")
            raise IdempotencyError(f"Transaction {idempotency_key} already processed")
        # 2. Logic Execution based on Operation
        if operation == "DEPOSIT":
            await FinancialEngine._modify_balance(
                db, user_id, asset, BalanceType.FREE, amount, 1
            )
        elif operation == "WITHDRAW":
            await FinancialEngine._modify_balance(
                db, user_id, asset, BalanceType.FREE, amount, -1
            )
        elif operation == "LOCK":
            # Decrement Free, Increment Locked
            await FinancialEngine._modify_balance(
                db, user_id, asset, BalanceType.FREE, amount, -1
            )
            await FinancialEngine._modify_balance(
                db, user_id, asset, BalanceType.LOCKED, amount, 1
            )
        elif operation == "UNLOCK":
            # Decrement Locked, Increment Free
            await FinancialEngine._modify_balance(
                db, user_id, asset, BalanceType.LOCKED, amount, -1
            )
            await FinancialEngine._modify_balance(
                db, user_id, asset, BalanceType.FREE, amount, 1
            )
        # 3. Update Inbox Status
        inbox_entry.status = "COMPLETED"
        # Commit happens at caller level (FastAPI dependency injection usually handles commit on success)
    @staticmethod
    async def _modify_balance(
        db: AsyncSession,
        user_id: int,
        asset: str,
        balance_type: str,
        amount: Decimal,
        sign: int,
    ):
        """
        Internal core logic with LOCKING and ZERO CHECK.
        Sign: 1 for add, -1 for subtract.
        """
        # A. Lock the row
        record = await FinancialEngine._get_locked_balance_record(
            db, user_id, asset, balance_type
        )
        # B. Prepare current balance
        current_balance = record.amount if record else Decimal("0")
        # C. Calculate new balance
        delta = amount * sign
        new_balance = current_balance + delta
        # D. Business Logic Validation (Zero Tolerance)
        if new_balance < 0:
            raise InsufficientFundsError(
                f"Insufficient {balance_type} balance for {asset}. Current: {current_balance}, Required: {amount}"
            )
        # E. Update or Insert
        if record:
            record.amount = new_balance
            # Explicitly mark as modified for SQLAlchemy
            db.add(record)
        else:
            # If creating a new record, ensure we aren't subtracting
            if new_balance < 0:
                raise InsufficientFundsError(
                    "Cannot create ledger with negative balance"
                )
            new_record = LedgerTable(
                user_id=user_id,
                asset=asset,
                balance_type=balance_type,
                amount=new_balance,
            )
            db.add(new_record)
        logger.info(
            f"💰 Ledger Update: User={user_id} Asset={asset} Type={balance_type} {current_balance} -> {new_balance}"  # nosec B608
        )  # nosec B608