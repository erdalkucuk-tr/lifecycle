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
# Standardize sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Import from internal utils
from internal.utils.cache import *
