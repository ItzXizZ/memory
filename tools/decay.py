"""
Memory decay and forgetting mechanisms.

Biological forgetting serves essential functions:
1. Reduces interference from irrelevant memories
2. Keeps memory systems efficient and relevant
3. Allows generalizations to emerge from specifics
4. Protects against overwhelming detail

This module implements graceful degradation where memories don't disappear
instantly but lose specificity over time - preserving the gist while losing
details, just like biological memory.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .models import MemoryNode
from .engine import MemoryEngine


class DecayEngine:
    """
    Implements memory decay and graceful forgetting.

    Decay follows the Ebbinghaus forgetting curve modified by:
    - Emotional significance (emotional memories resist decay)
    - Repetition (frequently accessed memories decay slower)
    - Connection density (well-connected memories persist)
    - Memory type (semantic decays slower than episodic)
    """

    def __init__(self, engine: MemoryEngine):
        self.engine = engine

    def apply_decay(self) -> dict:
        """
        Apply decay to all memories and return a summary.

        Returns dict with counts of memories in each decay stage.
        """
        now = datetime.now(timezone.utc)
        summary = {
            "total_processed": 0,
            "vivid": 0,       # activation > 0.6 (recently accessed, well-maintained)
            "clear": 0,       # activation 0.3-0.6 (reliably retrievable)
            "fading": 0,      # activation 0.1-0.3 (gist preserved, details fuzzy)
            "dim": 0,         # activation 0.05-0.1 (barely accessible)
            "forgotten": 0,   # activation < 0.05 (effectively lost)
        }

        for memory_type in ["episodic", "semantic", "procedural"]:
            store = self.engine._stores.get(memory_type)
            if not store:
                continue

            for mem in store.all_memories():
                activation = self.engine._compute_activation(mem, now)
                mem.activation.current_level = activation

                # Apply graceful degradation for very faded memories
                if activation < 0.1 and mem.type == "episodic":
                    self._degrade_gracefully(mem)

                store.update(mem)
                summary["total_processed"] += 1

                # Classify
                if activation > 0.6:
                    summary["vivid"] += 1
                elif activation > 0.3:
                    summary["clear"] += 1
                elif activation > 0.1:
                    summary["fading"] += 1
                elif activation > 0.05:
                    summary["dim"] += 1
                else:
                    summary["forgotten"] += 1

        return summary

    def _degrade_gracefully(self, memory: MemoryNode):
        """
        Apply graceful degradation to a fading memory.

        Instead of losing the memory entirely, we lose specificity:
        - Exact quotes become paraphrases
        - Specific dates become "a while ago"
        - Details blur while gist is preserved

        This mimics how biological memory preserves schema while losing details.
        """
        content = memory.content

        # Don't degrade already-degraded or semantic memories
        if "[faded]" in content or memory.type != "episodic":
            return

        # Don't degrade highly significant memories (emotional preservation)
        if memory.emotional_valence.significance > 0.7:
            return

        # Mark as faded but preserve the core content
        if memory.metadata.confidence > 0.5:
            memory.metadata.confidence *= 0.8  # Reduce confidence
            memory.revise(
                f"[faded] {content}",
                reason="graceful_degradation"
            )

    def get_decay_forecast(self, hours_ahead: float = 168) -> list[dict]:
        """
        Forecast which memories will decay to each level in the next N hours.

        Default is 168 hours (1 week) lookahead.
        """
        now = datetime.now(timezone.utc)
        forecast = []

        for mem in self.engine.get_all_memories():
            current = self.engine._compute_activation(mem, now)

            # Simulate decay at future timepoint
            future_base = mem.activation.base_strength
            hours = hours_ahead
            decay = mem.activation.decay_rate
            if hours > 0.1:
                future_level = future_base + (1.0 - future_base) * (hours ** (-decay))
                emotional_floor = mem.emotional_valence.significance * 0.3
                future_level = max(emotional_floor, future_level)
            else:
                future_level = current

            if current - future_level > 0.1:  # Significant decay predicted
                forecast.append({
                    "id": mem.id,
                    "content_preview": mem.content[:80],
                    "type": mem.type,
                    "current_activation": round(current, 3),
                    "predicted_activation": round(future_level, 3),
                    "decay_amount": round(current - future_level, 3),
                    "at_risk": future_level < 0.1,
                })

        forecast.sort(key=lambda x: x["decay_amount"], reverse=True)
        return forecast

    def rehearse(self, memory_id: str) -> bool:
        """
        Rehearse a memory to prevent decay (like studying/reviewing).

        Biological analog: rehearsal in working memory transfers to long-term storage.
        """
        mem = self.engine.get_memory(memory_id)
        if not mem:
            return False

        mem.record_access()
        # Rehearsal also boosts base strength more than passive retrieval
        boost = 0.1 * (1.0 - mem.activation.base_strength)
        mem.activation.base_strength = min(1.0, mem.activation.base_strength + boost)
        # Reduce decay rate slightly (spaced repetition effect)
        mem.activation.decay_rate = max(0.01, mem.activation.decay_rate * 0.95)

        self.engine._update_memory_in_store(mem)
        return True
