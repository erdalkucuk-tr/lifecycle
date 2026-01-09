from decimal import Decimal
import logging
from typing import List, Optional, Dict
logger = logging.getLogger("social_service")
class SocialService:
    def __init__(self):
        logger.info("SocialService initialized")
    def get_leaderboard(self, limit: int = 10) -> List[SocialProfile]:
        """Get top performing traders"""
        with get_db_session_sync() as db:
            profiles = (
                db.query(SocialProfileTable)
                .order_by(SocialProfileTable.total_pnl_pct.desc())
                .limit(limit)
                .all()
            )
            # Using model_validate requires from_attributes=True in model
            # Or manual mapping:
            return [
                SocialProfile(
                    user_id=p.user_id,
                    slug=p.slug,
                    bio=p.bio,
                    is_public=p.is_public,
                    success_fee_pct=p.success_fee_pct,
                    followers_count=p.followers_count,
                    total_pnl_pct=p.total_pnl_pct,
                )
                for p in profiles
            ]
    def get_profile(self, slug: str) -> Optional[SocialProfile]:
        """Get public profile by slug"""
        with get_db_session_sync() as db:
            profile = (
                db.query(SocialProfileTable)
                .filter(SocialProfileTable.slug == slug)
                .first()
            )
            if profile:
                return SocialProfile(
                    user_id=profile.user_id,
                    slug=profile.slug,
                    bio=profile.bio,
                    is_public=profile.is_public,
                    success_fee_pct=profile.success_fee_pct,
                    followers_count=profile.followers_count,
                    total_pnl_pct=profile.total_pnl_pct,
                )
            return None
    def follow_trader(
        self, follower_id: int, leader_id: int, amount: float
    ) -> CopyTradeRelation:
        """Start copying a trader"""
        with get_db_session_sync() as db:
            # Check if self
            if follower_id == leader_id:
                raise ValueError("Kendinizi kopyalayamazsınız.")
            # Check if already following
            existing = (
                db.query(CopyTradeRelationTable)
                .filter(
                    CopyTradeRelationTable.follower_id == follower_id,
                    CopyTradeRelationTable.leader_id == leader_id,
                    CopyTradeRelationTable.status == "ACTIVE",
                )
                .first()
            )
            if existing:
                raise ValueError("Zaten bu traderı takip ediyorsunuz.")
            # Create Relation
            rel = CopyTradeRelationTable(
                follower_id=follower_id,
                leader_id=leader_id,
                allocated_amount=amount,
                status="ACTIVE",
            )
            db.add(rel)
            # Update follower count
            leader_profile = (
                db.query(SocialProfileTable)
                .filter(SocialProfileTable.user_id == leader_id)
                .first()
            )
            if leader_profile:
                leader_profile.followers_count += 1
            else:
                # If leader has no profile, create one? For now assume they exist or ignore
                pass
            db.commit()
            db.refresh(rel)
            return CopyTradeRelation(
                id=rel.id,
                follower_id=rel.follower_id,
                leader_id=rel.leader_id,
                allocated_amount=rel.allocated_amount,
                status=rel.status,
            )
    def unfollow_trader(self, follower_id: int, leader_id: int) -> bool:
        """Stop copying a trader"""
        with get_db_session_sync() as db:
            rel = (
                db.query(CopyTradeRelationTable)
                .filter(
                    CopyTradeRelationTable.follower_id == follower_id,
                    CopyTradeRelationTable.leader_id == leader_id,
                    CopyTradeRelationTable.status == "ACTIVE",
                )
                .first()
            )
            if rel:
                rel.status = "STOPPED"
                # Decrement follower count
                leader = (
                    db.query(SocialProfileTable)
                    .filter(SocialProfileTable.user_id == leader_id)
                    .first()
                )
                if leader and leader.followers_count > 0:
                    leader.followers_count -= 1
                db.commit()
                return True
            return False
    def get_active_copy_relations(self, leader_id: int) -> List[CopyTradeRelation]:
        """Get all active followers for a leader"""
        with get_db_session_sync() as db:
            relations = (
                db.query(CopyTradeRelationTable)
                .filter(
                    CopyTradeRelationTable.leader_id == leader_id,
                    CopyTradeRelationTable.status == "ACTIVE",
                )
                .all()
            )
            return [
                CopyTradeRelation(
                    id=r.id,
                    follower_id=r.follower_id,
                    leader_id=r.leader_id,
                    allocated_amount=r.allocated_amount,
                    status=r.status,
                )
                for r in relations
            ]
    def get_my_copy_portfolio(self, user_id: int) -> List[Dict]:
        """Get list of traders I am copying"""
        with get_db_session_sync() as db:
            relations = (
                db.query(CopyTradeRelationTable)
                .filter(
                    CopyTradeRelationTable.follower_id == user_id,
                    CopyTradeRelationTable.status == "ACTIVE",
                )
                .all()
            )
            result = []
            for r in relations:
                # Join with Profile to get slug
                leader = (
                    db.query(SocialProfileTable)
                    .filter(SocialProfileTable.user_id == r.leader_id)
                    .first()
                )
                # Fetch Real PnL for this specific leader from TradeExecutionTable (LIVE)
                tag = f"COPY_LEADER_{r.leader_id}"
                pnl_data = (
                    db.query(func.sum(TradeExecutionTable.realized_pnl))
                    .filter(
                        TradeExecutionTable.user_id == user_id,
                        TradeExecutionTable.strategy_name == tag,
                    )
                    .scalar()
                    or 0.0
                )
                result.append(
                    {
                        "leader_id": r.leader_id,
                        "leader_slug": leader.slug if leader else f"User {r.leader_id}",
                        "allocated_amount": Decimal(str(r.allocated_amount)),
                        "started_at": (
                            r.started_at.isoformat() if r.started_at else None
                        ),
                        "pnl": Decimal(str(pnl_data)),
                    }
                )
            return result
# Singleton Instance
_social_service = SocialService()
