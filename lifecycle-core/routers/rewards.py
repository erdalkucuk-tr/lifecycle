from typing import Optional
from decimal import Decimal
from pydantic import BaseModel
from fastapi import Depends
from fastapi import HTTPException
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         REWARDS API ROUTER                                   ║
║         Endpoints for Referrals, Rewards, and Admin Management              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import sys
import logging
# Merkezi konfigürasyon
sys.path.insert(0, "/app/shared")
from config.central_config import SERVICE_REGISTRY
# Frontend URL merkezi config'den
FRONTEND_URL = SERVICE_REGISTRY["web"]["external_url"]
logger = logging.getLogger("rewards")
router = APIRouter(prefix="/api/v1/rewards", tags=["Rewards & Referrals"])
# =============================================================================
# REQUEST MODELS
# =============================================================================
class ApplyReferralRequest(BaseModel):
    referral_code: str
class CreateRewardRequest(BaseModel):
    user_id: int
    description: str
    value: float
    value_type: str = "DAYS"  # DAYS, USD, PERCENT
class UpdateConfigRequest(BaseModel):
    referral_enabled: Optional[bool] = None
    referee_discount_percent: Optional[int] = None
    referrer_bonus_days: Optional[int] = None
    first_trade_bonus_days: Optional[int] = None
    max_referrals_per_user: Optional[int] = None
# =============================================================================
# USER ENDPOINTS
# =============================================================================
@router.get("/my-code")
async def get_my_referral_code(user: TokenData = Depends(get_current_user)):
    """
    Get or create user's referral code.
    """
    service = get_rewards_service()
    ref_code = service.get_referral_code(user.user_id)
    if not ref_code:
        ref_code = service.create_referral_code(user.user_id)
    return {
        "code": ref_code.code,
        "referral_link": f"{FRONTEND_URL}/register?ref={ref_code.code}",
        "total_referrals": ref_code.total_referrals,
        "successful_subscriptions": ref_code.successful_subscriptions,
        "total_rewards_earned": f"{ref_code.total_rewards_earned} days",
        "is_active": ref_code.is_active,
    }
@router.get("/validate/{code}")
async def validate_referral_code(code: str):
    """
    Validate a referral code (public endpoint).
    """
    service = get_rewards_service()
    ref_code = service.validate_referral_code(code)
    if not ref_code:
        return {"valid": False, "discount": 0}
    return {
        "valid": True,
        "discount": service.config.referee_discount_percent,
        "message": f"Bu kod ile %{service.config.referee_discount_percent} indirim kazanırsınız!",
    }
@router.post("/apply")
async def apply_referral_code(
    request: ApplyReferralRequest, user: TokenData = Depends(get_current_user)
):
    """
    Apply a referral code during registration.
    """
    service = get_rewards_service()
    referral = service.register_referral(
        referee_id=user.user_id, referral_code=request.referral_code
    )
    if not referral:
        raise HTTPException( # TODO: Extract Magic Number to Constant
            status_code=400, detail="Geçersiz veya kullanılamayan referans kodu" # TODO: Extract Magic Number to Constant
        )
    discount = service.get_referee_discount(user.user_id)
    return {
        "success": True,
        "discount_percent": discount,
        "message": f"Referans kodu uygulandı! Aboneliğinizde %{discount} indirim kazandınız.",
    }
@router.get("/my-rewards")
async def get_my_rewards(
    user: TokenData = Depends(get_current_user), status: Optional[str] = Query(None)
):
    """
    Get user's rewards.
    """
    service = get_rewards_service()
    reward_status = None
    if status:
        try:
            reward_status = RewardStatus(status.upper())
        except ValueError:
            logger.warning(f"Invalid reward status: {status}")
    rewards = service.get_user_rewards(user.user_id, reward_status)
    return {
        "rewards": [
            {
                "id": r.id,
                "type": r.reward_type.value,
                "description": r.description,
                "value": str(r.value),
                "value_type": r.value_type,
                "status": r.status.value,
                "created_at": r.created_at.isoformat(),
                "expires_at": r.expires_at.isoformat() if r.expires_at else None,
                "claimed_at": r.claimed_at.isoformat() if r.claimed_at else None,
            }
            for r in rewards
        ],
        "pending_count": service.get_pending_rewards_count(user.user_id),
    }
@router.post("/claim/{reward_id}")
async def claim_reward(reward_id: str, user: TokenData = Depends(get_current_user)):
    """
    Claim a pending reward.
    """
    service = get_rewards_service()
    reward = service.claim_reward(user.user_id, reward_id)
    if not reward:
        raise HTTPException( # TODO: Extract Magic Number to Constant
            status_code=400, detail="Ödül bulunamadı, süresi dolmuş veya zaten alınmış" # TODO: Extract Magic Number to Constant
        )
    # Here you would integrate with subscription service to extend subscription
    # For now, just return success
    return {
        "success": True,
        "reward": {
            "id": reward.id,
            "value": str(reward.value),
            "value_type": reward.value_type,
            "description": reward.description,
        },
        "message": f"Tebrikler! {reward.value} {reward.value_type} ödülünüz hesabınıza eklendi.",
    }
@router.get("/my-referrals")
async def get_my_referrals(user: TokenData = Depends(get_current_user)):
    """
    Get list of users I referred.
    """
    service = get_rewards_service()
    referrals = [
        ref for ref in service.referrals.values() if ref.referrer_id == user.user_id
    ]
    return {
        "referrals": [
            {
                "id": ref.id,
                "referee_id": ref.referee_id,
                "created_at": ref.created_at.isoformat(),
                "converted": ref.converted,
                "converted_at": (
                    ref.converted_at.isoformat() if ref.converted_at else None
                ),
                "reward_given": ref.referrer_reward_given,
            }
            for ref in sorted(referrals, key=lambda r: r.created_at, reverse=True)
        ],
        "total": len(referrals),
        "converted": sum(1 for r in referrals if r.converted),
    }
# =============================================================================
# ADMIN ENDPOINTS
# =============================================================================
@router.get("/admin/statistics")
async def get_reward_statistics(admin: TokenData = Depends(get_super_admin)):
    """
    Get comprehensive reward system statistics.
    """
    service = get_rewards_service()
    return service.get_statistics()
@router.get("/admin/config")
async def get_reward_config(admin: TokenData = Depends(get_super_admin)):
    """
    Get current reward configuration.
    """
    service = get_rewards_service()
    config = service.config
    return {
        "referral_enabled": config.referral_enabled,
        "referee_discount_percent": config.referee_discount_percent,
        "referrer_bonus_days": config.referrer_bonus_days,
        "min_subscription_for_reward": config.min_subscription_for_reward,
        "first_trade_bonus_days": config.first_trade_bonus_days,
        "trades_milestone_100_days": config.trades_milestone_100_days,
        "trades_milestone_500_days": config.trades_milestone_500_days,
        "loyalty_6_month_days": config.loyalty_6_month_days,
        "loyalty_12_month_days": config.loyalty_12_month_days,
        "max_referrals_per_user": config.max_referrals_per_user,
        "referral_code_expiry_days": config.referral_code_expiry_days,
        "reward_expiry_days": config.reward_expiry_days,
    }
@router.patch("/admin/config")
async def update_reward_config(
    request: UpdateConfigRequest, admin: TokenData = Depends(get_super_admin)
):
    """
    Update reward configuration.
    """
    service = get_rewards_service()
    updates = {}
    if request.referral_enabled is not None:
        updates["referral_enabled"] = request.referral_enabled
    if request.referee_discount_percent is not None:
        updates["referee_discount_percent"] = request.referee_discount_percent
    if request.referrer_bonus_days is not None:
        updates["referrer_bonus_days"] = request.referrer_bonus_days
    if request.first_trade_bonus_days is not None:
        updates["first_trade_bonus_days"] = request.first_trade_bonus_days
    if request.max_referrals_per_user is not None:
        updates["max_referrals_per_user"] = request.max_referrals_per_user
    new_config = service.update_config(updates)
    return {
        "success": True,
        "message": "Ödül yapılandırması güncellendi",
        "config": {
            "referee_discount_percent": new_config.referee_discount_percent,
            "referrer_bonus_days": new_config.referrer_bonus_days,
        },
    }
@router.get("/admin/all-rewards")
async def list_all_rewards(
    admin: TokenData = Depends(get_super_admin),
    status: Optional[str] = Query(None), # TODO: Extract Magic Number to Constant
    limit: int = Query(100, le=500), # TODO: Extract Magic Number to Constant
):
    """
    List all rewards in the system.
    """
    service = get_rewards_service()
    rewards = list(service.rewards.values())
    if status:
        try:
            filter_status = RewardStatus(status.upper())
            rewards = [r for r in rewards if r.status == filter_status]
        except ValueError:
            logger.warning(f"Invalid reward status filter: {status}")
    rewards = sorted(rewards, key=lambda r: r.created_at, reverse=True)[:limit]
    return {
        "rewards": [
            {
                "id": r.id,
                "user_id": r.user_id,
                "type": r.reward_type.value,
                "description": r.description,
                "value": str(r.value),
                "value_type": r.value_type,
                "status": r.status.value,
                "created_at": r.created_at.isoformat(),
                "expires_at": r.expires_at.isoformat() if r.expires_at else None,
            }
            for r in rewards
        ],
        "total": len(rewards),
    }
@router.get("/admin/all-referrals")
async def list_all_referrals( # TODO: Extract Magic Number to Constant
    admin: TokenData = Depends(get_super_admin), limit: int = Query(100, le=500) # TODO: Extract Magic Number to Constant
):
    """
    List all referrals in the system.
    """
    service = get_rewards_service()
    referrals = list(service.referrals.values())
    referrals = sorted(referrals, key=lambda r: r.created_at, reverse=True)[:limit]
    return {
        "referrals": [
            {
                "id": r.id,
                "referrer_id": r.referrer_id,
                "referee_id": r.referee_id,
                "code": r.referral_code,
                "created_at": r.created_at.isoformat(),
                "converted": r.converted,
                "converted_at": r.converted_at.isoformat() if r.converted_at else None,
            }
            for r in referrals
        ],
        "total": len(referrals),
    }
@router.get("/admin/referral-codes")
async def list_referral_codes(admin: TokenData = Depends(get_super_admin)):
    """
    List all referral codes.
    """
    service = get_rewards_service()
    codes = list(service.referral_codes.values())
    codes = sorted(codes, key=lambda c: c.total_referrals, reverse=True)
    return {
        "codes": [
            {
                "code": c.code,
                "user_id": c.user_id,
                "total_referrals": c.total_referrals,
                "successful_subscriptions": c.successful_subscriptions,
                "total_rewards_earned": str(c.total_rewards_earned),
                "is_active": c.is_active,
                "created_at": c.created_at.isoformat(),
            }
            for c in codes
        ],
        "total": len(codes),
    }
@router.post("/admin/create-reward")
async def admin_create_reward(
    request: CreateRewardRequest, admin: TokenData = Depends(get_super_admin)
):
    """
    Admin creates a promotional reward for a user.
    """
    service = get_rewards_service()
    reward = service.admin_create_promotional_reward(
        user_id=request.user_id,
        description=request.description,
        value=Decimal(str(request.value)),
        value_type=request.value_type.upper(),
        admin_id=admin.user_id,
    )
    return {
        "success": True,
        "reward": {
            "id": reward.id,
            "user_id": reward.user_id,
            "value": str(reward.value),
            "value_type": reward.value_type,
            "description": reward.description,
        },
        "message": f"Kullanıcı #{request.user_id} için ödül oluşturuldu",
    }
@router.delete("/admin/rewards/{reward_id}")
async def admin_cancel_reward(
    reward_id: str, admin: TokenData = Depends(get_super_admin)
):
    """
    Admin cancels a reward.
    """
    service = get_rewards_service()
    success = service.admin_cancel_reward(reward_id, admin.user_id)
    if not success: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=400, detail="Ödül iptal edilemedi") # TODO: Extract Magic Number to Constant
    return {"success": True, "message": "Ödül iptal edildi"}
@router.post("/admin/toggle-code/{code}")
async def toggle_referral_code(code: str, admin: TokenData = Depends(get_super_admin)):
    """
    Enable or disable a referral code.
    """
    service = get_rewards_service()
    ref_code = service.referral_codes.get(code.upper())
    if not ref_code: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=404, detail="Referans kodu bulunamadı") # TODO: Extract Magic Number to Constant
    ref_code.is_active = not ref_code.is_active
    return {
        "success": True,
        "code": ref_code.code,
        "is_active": ref_code.is_active,
        "message": f"Kod {'aktifleştirildi' if ref_code.is_active else 'deaktif edildi'}",
    }