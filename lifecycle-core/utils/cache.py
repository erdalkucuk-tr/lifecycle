"""
LIFECYCLE-CORE CACHE UTILITIES - Shared Utils Integration
Bu dosya artık internal/utils modülünü kullanır.
Tüm cache işlemleri merkezi shared modül üzerinden yapılır.
"""

import sys
import os

# =============================================================================
# SHARED UTILS INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "shared"))

# Import everything from shared utils
