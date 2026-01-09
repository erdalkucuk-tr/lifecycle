"""
LIFECYCLE-CORE EMAIL SERVICE - Shared Email Integration v5.2
Merkezi shared/email modülünü kullanır.
"""

import sys
import os

# =============================================================================
# SHARED EMAIL INTEGRATION
# =============================================================================
# Standardize sys.path to project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

# Import from shared email_utils module (renamed from email to avoid stdlib conflict)
from internal.email_utils import (
    SharedEmailService,
)

# Backward compatibility
_EmailService = SharedEmailService
EmailService = SharedEmailService
email_service = SharedEmailService() # Singleton instance

__all__ = [
    "email_service",
    "EmailService",
    "SharedEmailService",
    "SMTP_ENABLED",
    "CENTRAL_CONFIG_LOADED",
]