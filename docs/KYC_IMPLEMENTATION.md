# KYC (Know Your Customer) System - Implementation Guide

## Overview
The KYC system is designed to verify user identities for compliance and security.

## Database Schema
Already implemented in `UserProfileTable`:
- `kyc_status`: PENDING, VERIFIED, REJECTED
- `kyc_level`: 0 (None), 1 (Basic), 2 (Advanced)
- `kyc_submitted_at`: Submission timestamp
- `kyc_verified_at`: Verification timestamp
- `kyc_verified_by`: Admin who verified
- `kyc_rejection_reason`: Reason if rejected

## Implementation Steps

### 1. Document Upload Endpoint
```python
# routers/kyc.py
@router.post("/kyc/submit")
async def submit_kyc(
    id_document: UploadFile,
    proof_of_address: UploadFile,
    selfie: UploadFile,
    user: TokenData = Depends(get_current_user)
):
    # Save documents to secure storage (S3, MinIO, etc.)
    # Update user profile kyc_status to PENDING
    # Notify admins for review
    pass
```

### 2. Admin Review Interface
Add to admin panel:
- Document viewer
- Approve/Reject buttons
- Rejection reason input
- KYC level selector

### 3. Document Storage
Recommended: AWS S3 or MinIO for secure document storage
- Encrypt documents at rest
- Set expiration policies
- Implement access controls

### 4. Verification Process
1. User uploads documents
2. Admin reviews documents
3. Admin approves/rejects with reason
4. User receives email notification
5. If approved, unlock higher trading limits

## Security Considerations
- Encrypt documents
- Audit all KYC actions
- GDPR compliance (data retention, deletion)
- Secure document transmission (HTTPS only)

## Status: ⚠️ READY FOR IMPLEMENTATION
All database tables and models are in place. Only need to add:
- File upload handling
- Admin review UI
- Document storage integration
