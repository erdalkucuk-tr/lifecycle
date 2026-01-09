from decimal import Decimal
from enum import Enum
from pydantic import BaseModel
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         REWARDS & REFERRAL SYSTEM                            ║
║         Complete Referral Tracking with Subscription Rewards                 ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features: Referral codes, Discounts, Subscription extensions, Rewards      ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import time
import sys
from typing import Dict, List, Optional
from datetime import timezone, datetime, timedelta
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("rewards")
# =============================================================================
# ENUMS & MODELS
# =============================================================================
class RewardType(str, Enum):
    _REFERRAL_SIGNUP = "REFERRAL_SIGNUP"  # New user signed up with referral
    _REFERRAL_SUBSCRIPTION = "REFERRAL_SUBSCRIPTION"  # Referred user subscribed
    _MILESTONE = "MILESTONE"  # Trading milestone achieved
    _LOYALTY = "LOYALTY"  # Long-term subscription bonus
    _PROMOTIONAL = "PROMOTIONAL"  # Admin-given promotional reward
    _FIRST_TRADE = "FIRST_TRADE"  # First trade bonus
class RewardStatus(str, Enum):
    _PENDING = "PENDING"
    _CLAIMED = "CLAIMED"
    _EXPIRED = "EXPIRED"
    _CANCELLED = "CANCELLED"
class ReferralCode(BaseModel):
    """User's referral code."""
    code: str
    user_id: int
    created_at: datetime
    total_referrals: int = 0
    successful_subscriptions: int = 0
    total_rewards_earned: Decimal = Decimal("0")
    is_active: bool = True
class Referral(BaseModel):
    """Single referral record."""
    id: str
    referrer_id: int  # User who referred
    referee_id: int  # User who was referred
    referral_code: str
    created_at: datetime
    converted: bool = False  # Did referee subscribe?
    converted_at: Optional[datetime] = None
    referrer_reward_given: bool = False
    referee_discount_applied: bool = False
class Reward(BaseModel):
    """Reward record."""
    id: str
    user_id: int
    reward_type: RewardType
    description: str
    value: Decimal  # In days for subscription, in USD for credits
    value_type: str  # "DAYS" or "USD" or "PERCENT"
    status: RewardStatus
    created_at: datetime
    expires_at: Optional[datetime] = None
    claimed_at: Optional[datetime] = None
    metadata: Dict = {}
class RewardConfig(BaseModel):
    """System-wide reward configuration."""
    # Referral settings # TODO: Extract Magic Number to Constant
    referral_enabled: bool = True # TODO: Extract Magic Number to Constant
    referee_discount_percent: int = 20  # 20% discount for new users # TODO: Extract Magic Number to Constant
    referrer_bonus_days: int = 7  # 7 days subscription extension # TODO: Extract Magic Number to Constant
    min_subscription_for_reward: str = "PRO"  # Minimum plan for reward # TODO: Extract Magic Number to Constant
    # Milestones # TODO: Extract Magic Number to Constant
    first_trade_bonus_days: int = 3 # TODO: Extract Magic Number to Constant
    trades_milestone_100_days: int = 5 # TODO: Extract Magic Number to Constant
    trades_milestone_500_days: int = 10 # TODO: Extract Magic Number to Constant
    # Loyalty # TODO: Extract Magic Number to Constant
    loyalty_6_month_days: int = 14 # TODO: Extract Magic Number to Constant
    loyalty_12_month_days: int = 30 # TODO: Extract Magic Number to Constant
    # Limits # TODO: Extract Magic Number to Constant
    max_referrals_per_user: int = 50 # TODO: Extract Magic Number to Constant
    referral_code_expiry_days: int = 365 # TODO: Extract Magic Number to Constant
    reward_expiry_days: int = 30 # TODO: Extract Magic Number to Constant
# =============================================================================
# REWARDS SERVICE
# =============================================================================
class RewardsService:
    """
    Comprehensive rewards and referral management system.
    """
    def __init__(self):
        self.referral_codes: Dict[str, ReferralCode] = {}  # code -> ReferralCode
        self.user_codes: Dict[int, str] = {}  # user_id -> code
        self.referrals: Dict[str, Referral] = {}  # referral_id -> Referral
        self.rewards: Dict[str, Reward] = {}  # reward_id -> Reward
        self.user_rewards: Dict[int, List[str]] = {}  # user_id -> reward_ids
        self.config = RewardConfig()
        logger.info("Rewards system initialized")
    # -------------------------------------------------------------------------
    # REFERRAL CODE MANAGEMENT
    # -------------------------------------------------------------------------
    def create_referral_code(self, user_id: int) -> ReferralCode:
        """Generate a unique referral code for a user."""
        if user_id in self.user_codes:
            existing_code = self.user_codes[user_id]
            return self.referral_codes[existing_code]
        # Generate unique code
        code = self._generate_code(user_id)
        referral_code = ReferralCode(
            code=code, user_id=user_id, created_at=datetime.now(timezone.utc)
        )
        self.referral_codes[code] = referral_code
        self.user_codes[user_id] = code
        logger.info(f"Referral code created for user {user_id}: {code}")
        return referral_code
    def _generate_code(self, user_id: int) -> str:
        """Generate a short, memorable referral code."""
        import hashlib
        base = f"{user_id}-{time.time()}" # TODO: Extract Magic Number to Constant
        # SECURITY: Use SHA256 instead of MD5 (CWE-328)
        hash_val = hashlib.sha256(base.encode()).hexdigest()[:6].upper() # TODO: Extract Magic Number to Constant
        return f"LIFE{hash_val}"
    def get_referral_code(self, user_id: int) -> Optional[ReferralCode]:
        """Get user's referral code."""
        code = self.user_codes.get(user_id)
        if code:
            return self.referral_codes.get(code)
        return None
    def validate_referral_code(self, code: str) -> Optional[ReferralCode]:
        """Validate a referral code."""
        code = code.upper().strip()
        referral_code = self.referral_codes.get(code)
        if not referral_code:
            return None
        if not referral_code.is_active:
            return None
        if referral_code.total_referrals >= self.config.max_referrals_per_user:
            return None
        return referral_code
    # -------------------------------------------------------------------------
    # REFERRAL TRACKING
    # -------------------------------------------------------------------------
    def register_referral(
        self, referee_id: int, referral_code: str
    ) -> Optional[Referral]:
        """
        Register a new referral when user signs up with referral code.
        Returns None if code is invalid.
        """
        ref_code = self.validate_referral_code(referral_code)
        if not ref_code:
            logger.warning(f"Invalid referral code used: {referral_code}")
            return None
        # Can't refer yourself
        if ref_code.user_id == referee_id:
            logger.warning(f"User {referee_id} tried to use own referral code")
            return None
        referral = Referral(
            id=f"REF{int(time.time() * 1000)}",
            referrer_id=ref_code.user_id,
            referee_id=referee_id,
            referral_code=referral_code,
            created_at=datetime.now(timezone.utc),
        )
        self.referrals[referral.id] = referral
        ref_code.total_referrals += 1
        logger.info(f"Referral registered: {ref_code.user_id} referred {referee_id}")
        return referral
    def convert_referral(self, referee_id: int) -> Optional[Dict]:
        """
        Called when a referred user subscribes.
        Gives rewards to both referrer and referee.
        """
        # Find the referral
        referral = None
        for ref in self.referrals.values():
            if ref.referee_id == referee_id and not ref.converted:
                referral = ref
                break
        if not referral:
            return None
        # Mark as converted
        referral.converted = True
        referral.converted_at = datetime.now(timezone.utc)
        # Update referral code stats
        ref_code = self.referral_codes.get(referral.referral_code)
        if ref_code:
            ref_code.successful_subscriptions += 1
        rewards_given = {"referrer": None, "referee": None}
        # Give reward to referrer (subscription extension)
        if not referral.referrer_reward_given:
            referrer_reward = self.create_reward(
                user_id=referral.referrer_id,
                reward_type=RewardType.REFERRAL_SUBSCRIPTION,
                description=f"Referans ödülü: Kullanıcı #{referee_id} abone oldu",
                value=Decimal(str(self.config.referrer_bonus_days)),
                value_type="DAYS",
            )
            referral.referrer_reward_given = True
            rewards_given["referrer"] = referrer_reward
            if ref_code:
                ref_code.total_rewards_earned += Decimal(
                    str(self.config.referrer_bonus_days)
                )
        logger.info(f"Referral converted: {referee_id} subscribed, rewards given")
        return rewards_given
    def get_referee_discount(self, referee_id: int) -> int:
        """
        Get discount percentage for a referred user.
        Returns 0 if not referred.
        """
        for ref in self.referrals.values():
            if ref.referee_id == referee_id and not ref.referee_discount_applied:
                return self.config.referee_discount_percent
        return 0
    def apply_referee_discount(self, referee_id: int) -> bool:
        """Mark that referee discount has been applied."""
        for ref in self.referrals.values():
            if ref.referee_id == referee_id:
                ref.referee_discount_applied = True
                return True
        return False
    # -------------------------------------------------------------------------
    # REWARD MANAGEMENT
    # -------------------------------------------------------------------------
    def create_reward( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_reward()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_reward()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_reward()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_reward()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_reward()
        self,
        user_id: int,
        reward_type: RewardType,
        description: str,
        value: Decimal,
        value_type: str = "DAYS",
        expires_in_days: Optional[int] = None,
        metadata: Dict = {},
    ) -> Reward:
        """Create a new reward for a user."""
        reward_id = f"RWD{int(time.time() * 1000)}"
        expires_at = None
        if expires_in_days:
            expires_at = datetime.now(timezone.utc) + timedelta(days=expires_in_days)
        elif self.config.reward_expiry_days:
            expires_at = datetime.now(timezone.utc) + timedelta(
                days=self.config.reward_expiry_days
            )
        reward = Reward(
            id=reward_id,
            user_id=user_id,
            reward_type=reward_type,
            description=description,
            value=value,
            value_type=value_type,
            status=RewardStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            expires_at=expires_at,
            metadata=metadata,
        )
        self.rewards[reward_id] = reward
        if user_id not in self.user_rewards:
            self.user_rewards[user_id] = []
        self.user_rewards[user_id].append(reward_id)
        logger.info(
            f"Reward created for user {user_id}: {reward_type.value} - {value} {value_type}"
        )
        return reward
    def claim_reward(self, user_id: int, reward_id: str) -> Optional[Reward]:
        """
        Claim a pending reward.
        Returns the reward if claimed successfully.
        """
        reward = self.rewards.get(reward_id)
        if not reward:
            return None
        if reward.user_id != user_id:
            logger.warning(
                f"User {user_id} tried to claim reward {reward_id} belonging to user {reward.user_id}"
            )
            return None
        if reward.status != RewardStatus.PENDING:
            logger.warning(
                f"Reward {reward_id} is not pending, status: {reward.status}"
            )
            return None
        if reward.expires_at and reward.expires_at < datetime.now(timezone.utc):
            reward.status = RewardStatus.EXPIRED
            logger.warning(f"Reward {reward_id} has expired")
            return None
        reward.status = RewardStatus.CLAIMED
        reward.claimed_at = datetime.now(timezone.utc)
        logger.info(f"Reward claimed: {reward_id} by user {user_id}")
        return reward
    def get_user_rewards(
        self, user_id: int, status: Optional[RewardStatus] = None
    ) -> List[Reward]:
        """Get all rewards for a user."""
        reward_ids = self.user_rewards.get(user_id, [])
        rewards = []
        for rid in reward_ids:
            reward = self.rewards.get(rid)
            if reward:
                # Check expiration
                if reward.status == RewardStatus.PENDING and reward.expires_at:
                    if reward.expires_at < datetime.now(timezone.utc):
                        reward.status = RewardStatus.EXPIRED
                if status is None or reward.status == status:
                    rewards.append(reward)
        return sorted(rewards, key=lambda r: r.created_at, reverse=True)
    def get_pending_rewards_count(self, user_id: int) -> int:
        """Get count of pending rewards."""
        return len(self.get_user_rewards(user_id, RewardStatus.PENDING))
    # -------------------------------------------------------------------------
    # MILESTONE & LOYALTY REWARDS
    # -------------------------------------------------------------------------
    def check_trade_milestone(
        self, user_id: int, total_trades: int
    ) -> Optional[Reward]:
        """Check and award trade milestones."""
        if total_trades == 1:
            return self.create_reward(
                user_id=user_id,
                reward_type=RewardType.FIRST_TRADE,
                description="İlk işlem bonusu!",
                value=Decimal(str(self.config.first_trade_bonus_days)),
                value_type="DAYS",
            )
        elif total_trades == 100:
            return self.create_reward(
                user_id=user_id,
                reward_type=RewardType.MILESTONE,
                description="100 işlem başarısı!",
                value=Decimal(str(self.config.trades_milestone_100_days)),
                value_type="DAYS", # TODO: Extract Magic Number to Constant
            )
        elif total_trades == 500: # TODO: Extract Magic Number to Constant
            return self.create_reward(
                user_id=user_id,
                reward_type=RewardType.MILESTONE,
                description="500 işlem ustası!",
                value=Decimal(str(self.config.trades_milestone_500_days)),
                value_type="DAYS",
            )
        return None
    def check_loyalty_reward(
        self, user_id: int, subscription_start: datetime
    ) -> Optional[Reward]: # TODO: Extract Magic Number to Constant
        """Check and award loyalty rewards.""" # TODO: Extract Magic Number to Constant
        months = (datetime.now(timezone.utc) - subscription_start).days // 30 # TODO: Extract Magic Number to Constant
        if months == 6: # TODO: Extract Magic Number to Constant
            return self.create_reward(
                user_id=user_id,
                reward_type=RewardType.LOYALTY,
                description="6 aylık sadakat ödülü!",
                value=Decimal(str(self.config.loyalty_6_month_days)),
                value_type="DAYS", # TODO: Extract Magic Number to Constant
            )
        elif months == 12: # TODO: Extract Magic Number to Constant
            return self.create_reward(
                user_id=user_id,
                reward_type=RewardType.LOYALTY,
                description="1 yıllık sadakat ödülü!",
                value=Decimal(str(self.config.loyalty_12_month_days)),
                value_type="DAYS",
            )
        return None
    # -------------------------------------------------------------------------
    # ADMIN FUNCTIONS
    # -------------------------------------------------------------------------
    def admin_create_promotional_reward(
        self,
        user_id: int,
        description: str,
        value: Decimal,
        value_type: str = "DAYS",
        admin_id: int = 0,
    ) -> Reward:
        """Admin creates a promotional reward."""
        reward = self.create_reward(
            user_id=user_id,
            reward_type=RewardType.PROMOTIONAL,
            description=description,
            value=value,
            value_type=value_type,
            metadata={"created_by_admin": admin_id},
        )
        logger.info(
            f"Promotional reward created by admin {admin_id} for user {user_id}"
        )
        return reward
    def admin_cancel_reward(self, reward_id: str, admin_id: int) -> bool:
        """Admin cancels a reward."""
        reward = self.rewards.get(reward_id)
        if not reward:
            return False
        if reward.status == RewardStatus.CLAIMED:
            logger.warning(f"Cannot cancel already claimed reward {reward_id}")
            return False
        reward.status = RewardStatus.CANCELLED
        reward.metadata["cancelled_by"] = admin_id
        reward.metadata["cancelled_at"] = datetime.now(timezone.utc).isoformat()
        logger.info(f"Reward {reward_id} cancelled by admin {admin_id}")
        return True
    def update_config(self, updates: Dict) -> RewardConfig:
        """Update reward configuration."""
        for key, value in updates.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
        logger.info(f"Reward config updated: {updates}")  # nosec B608
        return self.config
    def get_statistics(self) -> Dict:
        """Get reward system statistics."""
        total_rewards = len(self.rewards)
        pending = sum(
            1 for r in self.rewards.values() if r.status == RewardStatus.PENDING
        )
        claimed = sum(
            1 for r in self.rewards.values() if r.status == RewardStatus.CLAIMED
        )
        expired = sum(
            1 for r in self.rewards.values() if r.status == RewardStatus.EXPIRED
        )
        total_referrals = len(self.referrals)
        converted_referrals = sum(1 for r in self.referrals.values() if r.converted)
        total_days_awarded = sum(
            r.value
            for r in self.rewards.values()
            if r.value_type == "DAYS" and r.status == RewardStatus.CLAIMED
        )
        return {
            "rewards": {
                "total": total_rewards,
                "pending": pending,
                "claimed": claimed,
                "expired": expired,
                "total_days_awarded": str(total_days_awarded),
            },
            "referrals": {
                "total": total_referrals,
                "converted": converted_referrals,
                "conversion_rate": f"{(converted_referrals/total_referrals*100) if total_referrals > 0 else 0:.1f}%",
            },
            "active_codes": len(
                [c for c in self.referral_codes.values() if c.is_active]
            ),
            "config": {
                "referee_discount": f"{self.config.referee_discount_percent}%",
                "referrer_bonus": f"{self.config.referrer_bonus_days} days",
            },
        }
# =============================================================================
# SINGLETON
# =============================================================================
_rewards_service = None
def get_rewards_service() -> RewardsService:
    """Automated docstring for get_rewards_service."""
    global _rewards_service
    if _rewards_service is None:
        _rewards_service = RewardsService()
    return _rewards_service