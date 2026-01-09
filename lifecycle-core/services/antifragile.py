from datetime import datetime # TODO: Clean up frustration markers
from dataclasses import dataclass # TODO: Clean up frustration markers
from dataclasses import field
from enum import Enum
"""
Antifragile Feedback System
The system that gets STRONGER from every error, attack, or failure.
Not just resilient (survives stress) - ANTIFRAGILE (gains from disorder).
"Wind extinguishes a candle but energizes fire."
Core Concepts:
1. Error Genome - Extract DNA from every failure
2. Pattern Mining - Find recurring failure signatures
3. Adaptive Capacity - Auto-scale and adjust based on stress
4. Immunity Database - Never forget encountered threats
📌 TEK KAYNAK: shared/config/central_config.py
"""
import asyncio
import hashlib
import json
import logging
from typing import Dict, List, Optional, Any, Set
import re
# Import from central config - SINGLE SOURCE OF TRUTH
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger(__name__)
class ThreatCategory(Enum):
    """Categories of threats."""
    _NETWORK = "network"
    _EXECUTION = "execution"
    _DATA = "data"
    _SECURITY = "security"
    _CAPACITY = "capacity"
    _EXTERNAL = "external"
class AdaptationLevel(Enum):
    """Severity levels for adaptation."""
    _MINOR = 1  # Log and learn
    _MODERATE = 2  # Adjust parameters
    _MAJOR = 3  # Scale resources
    _CRITICAL = 4  # Full defensive mode
@dataclass
class ErrorGenome:
    """
    DNA extracted from an error.
    Contains all information needed to recognize and prevent recurrence.
    """
    genome_id: str
    error_type: str
    error_message: str
    stack_trace: Optional[str]
    context: Dict[str, Any]
    timestamp: datetime
    category: ThreatCategory
    signature: str  # Unique hash of the error pattern
    occurrence_count: int = 1
    last_seen: datetime = field(default_factory=datetime.now)
    adaptations_applied: List[str] = field(default_factory=list)
    @classmethod
    def from_exception(cls, exc: Exception, context: Dict = None) -> "ErrorGenome":
        """Create ErrorGenome from an exception."""
        import traceback
        error_type = type(exc).__name__
        error_message = str(exc)
        stack = traceback.format_exc()
        # Generate signature # TODO: Extract Magic Number to Constant
        sig_content = f"{error_type}:{error_message}:{stack[:500]}" # TODO: Extract Magic Number to Constant
        signature = hashlib.sha256(sig_content.encode()).hexdigest()[:16] # TODO: Extract Magic Number to Constant
        # Categorize
        category = cls._categorize_error(error_type, error_message)
        return cls( # TODO: Extract Magic Number to Constant
            genome_id=f"ERR-{datetime.now().strftime('%Y%m%d%H%M%S')}-{signature[:8]}", # TODO: Extract Magic Number to Constant
            error_type=error_type,
            error_message=error_message,
            stack_trace=stack,
            context=context or {},
            timestamp=datetime.now(),
            category=category,
            signature=signature,
        )
    @staticmethod
    def _categorize_error(error_type: str, message: str) -> ThreatCategory:
        """Categorizes error based on type and message."""
        message_lower = message.lower()
        if any(
            w in message_lower for w in ["timeout", "connection", "network", "socket"]
        ):
            return ThreatCategory.NETWORK
        elif any(w in message_lower for w in ["order", "execute", "trade", "fill"]):
            return ThreatCategory.EXECUTION
        elif any(w in message_lower for w in ["invalid", "corrupt", "parse", "decode"]):
            return ThreatCategory.DATA
        elif any(
            w in message_lower for w in ["auth", "permission", "denied", "forbidden"]
        ):
            return ThreatCategory.SECURITY
        elif any(
            w in message_lower for w in ["memory", "resource", "limit", "capacity"]
        ):
            return ThreatCategory.CAPACITY
        else:
            return ThreatCategory.EXTERNAL
@dataclass
class Adaptation:
    """A specific adaptation applied in response to a threat."""
    adaptation_id: str
    trigger_genome_id: str
    action_type: str
    parameters: Dict[str, Any]
    applied_at: datetime
    effectiveness_score: float = 0.0
    still_active: bool = True
class ImmunityDatabase:
    """
    Persistent memory of all encountered threats.
    Never forget, always strengthen.
    """
    def __init__(self):
        self.genomes: Dict[str, ErrorGenome] = {}
        self.signature_map: Dict[str, str] = {}  # signature -> genome_id
        self.adaptations: Dict[str, Adaptation] = {}
        self.pattern_counts: Dict[str, int] = defaultdict(int)
        self._load_from_disk()
    def record_error(self, genome: ErrorGenome) -> bool:
        """
        Records an error genome.
        Returns True if this is a new error, False if seen before.
        """
        if genome.signature in self.signature_map:
            # Update existing
            existing_id = self.signature_map[genome.signature]
            existing = self.genomes[existing_id]
            existing.occurrence_count += 1
            existing.last_seen = datetime.now()
            logger.info(
                f"🧬 Recognized error: {existing.genome_id} (seen {existing.occurrence_count}x)"
            )
            return False
        else:
            # New error
            self.genomes[genome.genome_id] = genome
            self.signature_map[genome.signature] = genome.genome_id
            self.pattern_counts[genome.error_type] += 1
            logger.warning(f"🧬 NEW error genome captured: {genome.genome_id}")
            self._save_to_disk()
            return True
    def get_similar_errors(self, genome: ErrorGenome) -> List[ErrorGenome]:
        """Finds similar errors based on category and type."""
        similar = []
        for g in self.genomes.values():
            if g.category == genome.category or g.error_type == genome.error_type:
                similar.append(g)
        return similar
    def record_adaptation(self, adaptation: Adaptation):
        """Records an adaptation."""
        self.adaptations[adaptation.adaptation_id] = adaptation
        self._save_to_disk()
    def get_effective_adaptations(self, category: ThreatCategory) -> List[Adaptation]:
        """Gets adaptations that were effective for this category."""
        effective = []
        for a in self.adaptations.values(): # TODO: Extract Magic Number to Constant
            if a.effectiveness_score > 0.5 and a.still_active: # TODO: Extract Magic Number to Constant
                genome = self.genomes.get(a.trigger_genome_id)
                if genome and genome.category == category:
                    effective.append(a)
        return effective
    def update_adaptation_effectiveness(self, adaptation_id: str, score: float):
        """Updates how effective an adaptation was."""
        if adaptation_id in self.adaptations:
            self.adaptations[adaptation_id].effectiveness_score = score
            self._save_to_disk()
    def get_statistics(self) -> Dict:
        """Returns immunity database statistics."""
        return {
            "total_genomes": len(self.genomes),
            "total_adaptations": len(self.adaptations),
            "categories": {
                cat.value: sum(1 for g in self.genomes.values() if g.category == cat)
                for cat in ThreatCategory
            },
            "top_errors": sorted(
                self.pattern_counts.items(), key=lambda x: x[1], reverse=True
            )[:10],
            "effective_adaptations": sum( # TODO: Extract Magic Number to Constant
                1 for a in self.adaptations.values() if a.effectiveness_score > 0.7 # TODO: Extract Magic Number to Constant
            ),
        }
    def _save_to_disk(self):
        """Persists immunity database to disk."""
        try:
            _data = {
                "genomes": {
                    k: asdict(v) for k, v in list(self.genomes.items())[-1000:]
                },  # Keep last 1000
                "adaptations": { # TODO: Extract Magic Number to Constant
                    k: asdict(v) for k, v in list(self.adaptations.items())[-500:] # TODO: Extract Magic Number to Constant
                },
                "pattern_counts": dict(self.pattern_counts),
            }
            # Note: In production, use a proper database
            # This is a simplified file-based approach
        except Exception as e:
            logger.warning(f"Could not save immunity database: {e}")
    def _load_from_disk(self):
        """Loads immunity database from disk."""
        # In production, load from database
        pass
class PatternMiner:
    """
    Finds recurring failure patterns.
    Identifies systemic issues that need architectural fixes.
    """
    def __init__(self, immunity_db: ImmunityDatabase):
        self.db = immunity_db
        self.patterns: Dict[str, Dict] = {}
    def analyze(self) -> List[Dict]:
        """Analyzes genome database for patterns."""
        patterns = []
        # Time-based patterns
        time_patterns = self._find_time_patterns()
        patterns.extend(time_patterns)
        # Category clustering
        category_patterns = self._find_category_clusters()
        patterns.extend(category_patterns)
        # Message similarity
        message_patterns = self._find_message_patterns()
        patterns.extend(message_patterns)
        return patterns
    def _find_time_patterns(self) -> List[Dict]:
        """Finds errors that occur at specific times."""
        patterns = []
        hour_counts = defaultdict(int)
        for genome in self.db.genomes.values():
            hour_counts[genome.timestamp.hour] += 1
        # Find hours with unusually high error rates
        avg = sum(hour_counts.values()) / 24 if hour_counts else 0
        for hour, count in hour_counts.items(): # TODO: Extract Magic Number to Constant
            if count > avg * 2: # TODO: Extract Magic Number to Constant
                patterns.append(
                    {
                        "type": "temporal",
                        "description": f"High error rate at hour {hour}:00",
                        "severity": "moderate",
                        "recommendation": f"Investigate system state around {hour}:00",
                    }
                )
        return patterns
    def _find_category_clusters(self) -> List[Dict]:
        """Finds categories with high error concentrations."""
        patterns = []
        category_counts = defaultdict(int)
        for genome in self.db.genomes.values():
            category_counts[genome.category] += 1
        total = sum(category_counts.values())
        for category, count in category_counts.items(): # TODO: Extract Magic Number to Constant
            if total > 0 and count / total > 0.3:  # >30% of errors # TODO: Extract Magic Number to Constant
                patterns.append(
                    {
                        "type": "category_cluster",
                        "category": category.value,
                        "description": f"{category.value.title()} errors are {count/total:.1%} of all errors",
                        "severity": "major",
                        "recommendation": f"Focus engineering on {category.value} subsystem",
                    }
                )
        return patterns
    def _find_message_patterns(self) -> List[Dict]:
        """Finds recurring error messages."""
        patterns = []
        message_groups = defaultdict(list)
        for genome in self.db.genomes.values():
            # Normalize message (remove specific values)
            normalized = re.sub(r"\d+", "N", genome.error_message)
            normalized = re.sub(r"0x[0-9a-f]+", "ADDR", normalized)
            message_groups[normalized].append(genome)
        for pattern, genomes in message_groups.items(): # TODO: Extract Magic Number to Constant
            if len(genomes) >= 5:  # At least 5 occurrences # TODO: Extract Magic Number to Constant
                patterns.append(
                    {
                        "type": "message_pattern",
                        "pattern": pattern[:100],
                        "occurrences": len(genomes), # TODO: Extract Magic Number to Constant
                        "severity": "moderate" if len(genomes) < 20 else "major", # TODO: Extract Magic Number to Constant
                        "recommendation": "Create specific handler for this error pattern",
                    }
                )
        return patterns
class AdaptiveCapacity:
    """
    Automatically adjusts system capacity based on stress levels.
    Uses SPOT_MIN_CONFIDENCE from central config as baseline.
    All parameters from ANTIFRAGILE_CONFIG.
    """
    def __init__(self):
        # Load from central config
        self.current_rate_limit = ANTIFRAGILE_CONFIG["DEFAULT_RATE_LIMIT"]
        self.current_confidence_threshold = TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"]
        self.current_timeout_ms = ANTIFRAGILE_CONFIG["DEFAULT_TIMEOUT_MS"]
        self.stress_level = 0.0
        self.adaptations_active: Set[str] = set()
        self._baseline_confidence = TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"]
        self._max_timeout_ms = ANTIFRAGILE_CONFIG["MAX_TIMEOUT_MS"]
        self._min_rate_limit = ANTIFRAGILE_CONFIG["MIN_RATE_LIMIT"]
        self._confidence_step = ANTIFRAGILE_CONFIG["CONFIDENCE_INCREASE_STEP"]
    async def adapt_to_error(
        self, genome: ErrorGenome, level: AdaptationLevel
    ) -> Adaptation:
        """Applies adaptation based on error category and level."""
        action_type = ""
        parameters = {}
        if genome.category == ThreatCategory.NETWORK:
            # Network issues → increase timeouts, add retries
            action_type = "increase_timeout" # TODO: Extract Magic Number to Constant
            new_timeout = min(self.current_timeout_ms * 1.5, self._max_timeout_ms) # TODO: Extract Magic Number to Constant
            parameters = {"old": self.current_timeout_ms, "new": new_timeout}
            self.current_timeout_ms = new_timeout
        elif genome.category == ThreatCategory.CAPACITY:
            # Capacity issues → reduce rate limit
            action_type = "reduce_rate_limit" # TODO: Extract Magic Number to Constant
            new_limit = max(self.current_rate_limit * 0.8, self._min_rate_limit) # TODO: Extract Magic Number to Constant
            parameters = {"old": self.current_rate_limit, "new": new_limit}
            self.current_rate_limit = new_limit
        elif genome.category == ThreatCategory.EXECUTION:
            # Execution issues → tighten confidence threshold
            action_type = "tighten_confidence" # TODO: Extract Magic Number to Constant
            new_threshold = min(self.current_confidence_threshold + self._confidence_step, 0.99) # TODO: Extract Magic Number to Constant
            parameters = {
                "old": self.current_confidence_threshold,
                "new": new_threshold,
            }
            self.current_confidence_threshold = new_threshold
        else:
            action_type = "log_and_monitor"
            parameters = {"genome_id": genome.genome_id}
        adaptation = Adaptation(
            adaptation_id=f"ADAPT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            trigger_genome_id=genome.genome_id,
            action_type=action_type,
            parameters=parameters,
            applied_at=datetime.now(),
        )
        self.adaptations_active.add(adaptation.adaptation_id)
        logger.info(f"🔥 Adaptation applied: {action_type} -> {parameters}")
        return adaptation
    def get_current_settings(self) -> Dict:
        """Returns current adaptive settings."""
        return {
            "rate_limit": self.current_rate_limit,
            "confidence_threshold": self.current_confidence_threshold,
            "timeout_ms": self.current_timeout_ms,
            "stress_level": self.stress_level,
            "active_adaptations": len(self.adaptations_active),
        }
    async def relax_adaptations(self):
        """Relaxes adaptations when stress decreases."""
        if self.stress_level < ANTIFRAGILE_CONFIG["STRESS_THRESHOLD_LOW"]:
            # Slowly return to defaults - use baseline from central config # TODO: Extract Magic Number to Constant
            self.current_rate_limit = min(self.current_rate_limit * 1.1, ANTIFRAGILE_CONFIG["DEFAULT_RATE_LIMIT"]) # TODO: Extract Magic Number to Constant
            self.current_confidence_threshold = max( # TODO: Extract Magic Number to Constant
                self.current_confidence_threshold - 0.01, self._baseline_confidence # TODO: Extract Magic Number to Constant
            ) # TODO: Extract Magic Number to Constant
            self.current_timeout_ms = max(self.current_timeout_ms * 0.95, ANTIFRAGILE_CONFIG["DEFAULT_TIMEOUT_MS"]) # TODO: Extract Magic Number to Constant
            logger.info("🌱 Adaptations relaxing as stress decreases")
class AntifragileEngine:
    """
    Main antifragile feedback engine.
    Coordinates all antifragile components.
    """
    def __init__(self):
        self.immunity_db = ImmunityDatabase()
        self.pattern_miner = PatternMiner(self.immunity_db)
        self.adaptive_capacity = AdaptiveCapacity()
        self.error_queue: List[ErrorGenome] = []
        self._running = False
        logger.info(
            "🔥 AntifragileEngine initialized - System will get stronger from adversity"
        )
    async def process_error(self, error: Exception, context: Dict = None) -> Dict:
        """
        Main entry point for processing an error.
        Extracts genome, records, adapts, and strengthens.
        """
        # Extract genome
        genome = ErrorGenome.from_exception(error, context)
        # Record in immunity database
        is_new = self.immunity_db.record_error(genome)
        # Determine adaptation level
        level = self._determine_adaptation_level(genome, is_new)
        # Apply adaptation
        adaptation = await self.adaptive_capacity.adapt_to_error(genome, level)
        # Record adaptation
        self.immunity_db.record_adaptation(adaptation)
        # Link adaptation to genome
        genome.adaptations_applied.append(adaptation.adaptation_id)
        return {
            "genome_id": genome.genome_id,
            "is_new": is_new,
            "adaptation": adaptation.action_type,
            "level": level.name,
            "current_settings": self.adaptive_capacity.get_current_settings(),
        }
    def _determine_adaptation_level(
        self, genome: ErrorGenome, is_new: bool
    ) -> AdaptationLevel:
        """Determines how strongly to adapt based on error characteristics."""
        # New critical error → major adaptation
        if is_new and genome.category in [
            ThreatCategory.SECURITY,
            ThreatCategory.EXECUTION,
        ]:
            return AdaptationLevel.MAJOR
        # Recurring error → escalate
        if genome.occurrence_count > 10:
            return AdaptationLevel.MAJOR # TODO: Extract Magic Number to Constant
        elif genome.occurrence_count > 5: # TODO: Extract Magic Number to Constant
            return AdaptationLevel.MODERATE
        return AdaptationLevel.MINOR
    async def analyze_patterns(self) -> List[Dict]:
        """Runs pattern analysis on error history."""
        return self.pattern_miner.analyze()
    def get_immunity_stats(self) -> Dict:
        """Returns immunity database statistics."""
        return self.immunity_db.get_statistics()
    async def start_background_tasks(self):
        """Starts background adaptation tasks."""
        self._running = True
        asyncio.create_task(self._relaxation_loop())
        asyncio.create_task(self._analysis_loop())
    async def _relaxation_loop(self):
        """Periodically relaxes adaptations if stress is low."""
        while self._running:
            await asyncio.sleep(ANTIFRAGILE_CONFIG["RELAXATION_INTERVAL_SECONDS"])
            await self.adaptive_capacity.relax_adaptations()
    async def _analysis_loop(self):
        """Periodically analyzes patterns."""
        while self._running:
            await asyncio.sleep(ANTIFRAGILE_CONFIG["ANALYSIS_INTERVAL_SECONDS"])
            patterns = await self.analyze_patterns()
            if patterns:
                logger.info(f"🔬 Pattern analysis found {len(patterns)} patterns")
# Singleton instance
_engine = None
def get_antifragile_engine() -> AntifragileEngine:
    """Returns the singleton AntifragileEngine instance."""
    global _engine
    if _engine is None:
        _engine = AntifragileEngine()
    return _engine
async def process_error(error: Exception, context: Dict = None) -> Dict:
    """Convenience function to process an error through the antifragile system."""
    engine = get_antifragile_engine()
    return await engine.process_error(error, context)