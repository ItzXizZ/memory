"""
Data models for the bio-inspired memory system.

Memory nodes are the fundamental unit, modeled after biological memory traces
(engrams). Each node contains content, context, emotional markers, activation
state, and connections to other nodes forming an associative network.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Optional


class MemoryType(str, Enum):
    EPISODIC = "episodic"       # Specific events and experiences
    SEMANTIC = "semantic"       # Generalized knowledge and facts
    PROCEDURAL = "procedural"   # Learned interaction patterns


class MemorySource(str, Enum):
    DIRECT_STATEMENT = "direct_statement"   # User explicitly said this
    INFERENCE = "inference"                 # Derived from conversation
    OBSERVATION = "observation"             # Observed behavior pattern
    CORRECTION = "correction"              # User corrected a previous memory
    CONSOLIDATION = "consolidation"        # Emerged from consolidation process


class RelationType(str, Enum):
    SEMANTIC = "semantic"       # Conceptually related
    TEMPORAL = "temporal"       # Occurred near in time
    CAUSAL = "causal"          # One caused/led to other
    EMOTIONAL = "emotional"    # Share emotional coloring
    CONTEXTUAL = "contextual"  # Shared conversational context
    CONTRADICTS = "contradicts" # These memories conflict


def generate_memory_id() -> str:
    return f"mem_{uuid.uuid4().hex[:12]}"


@dataclass
class EmotionalValence:
    """Emotional coloring of a memory, inspired by somatic marker hypothesis."""
    significance: float = 0.5       # 0=trivial, 1=core identity
    sentiment: float = 0.0          # -1=very negative, 0=neutral, 1=very positive
    tags: list[str] = field(default_factory=list)  # joy, trust, surprise, etc.

    def to_dict(self) -> dict:
        return {"significance": self.significance, "sentiment": self.sentiment, "tags": self.tags}

    @classmethod
    def from_dict(cls, d: dict) -> EmotionalValence:
        return cls(
            significance=d.get("significance", 0.5),
            sentiment=d.get("sentiment", 0.0),
            tags=d.get("tags", []),
        )


@dataclass
class ActivationState:
    """
    Activation state modeled on ACT-R memory theory.

    Base-level activation reflects long-term strength from repetition and recency.
    Current level includes contextual spreading activation boosts.
    Decay follows a power-law forgetting curve (Ebbinghaus).
    """
    current_level: float = 0.5      # Instantaneous activation (0-1)
    base_strength: float = 0.5      # Long-term strength (0-1)
    access_count: int = 0           # Retrieval count (strengthens with use)
    last_accessed: str = ""         # ISO timestamp of last access
    decay_rate: float = 0.1         # How quickly this fades (0=permanent, 1=ephemeral)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> ActivationState:
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


@dataclass
class Connection:
    """A weighted edge in the associative memory graph."""
    target_id: str
    weight: float           # 0-1, strengthens with co-activation
    relation: str           # RelationType value

    def to_dict(self) -> dict:
        return {"target_id": self.target_id, "weight": self.weight, "relation": self.relation}

    @classmethod
    def from_dict(cls, d: dict) -> Connection:
        return cls(target_id=d["target_id"], weight=d["weight"], relation=d["relation"])


@dataclass
class RevisionEntry:
    """Records a change to a memory (memories are reconstructive, not static)."""
    timestamp: str
    previous_content: str
    reason: str

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> RevisionEntry:
        return cls(**d)


@dataclass
class MemoryMetadata:
    """Metadata about memory formation and reliability."""
    confidence: float = 0.8             # 0-1, how reliable this memory is
    source: str = "observation"         # MemorySource value
    consolidated: bool = False          # Has this been through consolidation?
    supersedes: list[str] = field(default_factory=list)  # IDs of replaced memories
    revision_history: list[RevisionEntry] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "confidence": self.confidence,
            "source": self.source,
            "consolidated": self.consolidated,
            "supersedes": self.supersedes,
            "revision_history": [r.to_dict() for r in self.revision_history],
        }

    @classmethod
    def from_dict(cls, d: dict) -> MemoryMetadata:
        return cls(
            confidence=d.get("confidence", 0.8),
            source=d.get("source", "observation"),
            consolidated=d.get("consolidated", False),
            supersedes=d.get("supersedes", []),
            revision_history=[RevisionEntry.from_dict(r) for r in d.get("revision_history", [])],
        )


@dataclass
class MemoryContext:
    """Contextual information about when and how a memory formed."""
    session_id: str = ""
    timestamp: str = ""
    topic: str = ""
    trigger: str = ""           # What caused this memory to form
    participants: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> MemoryContext:
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


@dataclass
class MemoryNode:
    """
    A single memory node - the fundamental unit of the memory system.

    Modeled after biological engrams: each memory is a distributed pattern of
    activation with content, emotional coloring, contextual grounding, and
    associative connections to other memories.
    """
    id: str
    type: str                           # MemoryType value
    content: str                        # The actual memory content
    context: MemoryContext = field(default_factory=MemoryContext)
    emotional_valence: EmotionalValence = field(default_factory=EmotionalValence)
    activation: ActivationState = field(default_factory=ActivationState)
    connections: list[Connection] = field(default_factory=list)
    metadata: MemoryMetadata = field(default_factory=MemoryMetadata)
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self):
        now = datetime.now(timezone.utc).isoformat()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now
        if not self.activation.last_accessed:
            self.activation.last_accessed = now
        if not self.context.timestamp:
            self.context.timestamp = now

    @classmethod
    def create(
        cls,
        content: str,
        memory_type: str = "episodic",
        significance: float = 0.5,
        sentiment: float = 0.0,
        emotional_tags: list[str] | None = None,
        source: str = "observation",
        confidence: float = 0.8,
        topic: str = "",
        trigger: str = "",
        session_id: str = "",
        decay_rate: float = 0.1,
    ) -> MemoryNode:
        """Factory method for creating new memory nodes with sensible defaults."""
        now = datetime.now(timezone.utc).isoformat()
        return cls(
            id=generate_memory_id(),
            type=memory_type,
            content=content,
            context=MemoryContext(
                session_id=session_id,
                timestamp=now,
                topic=topic,
                trigger=trigger,
            ),
            emotional_valence=EmotionalValence(
                significance=significance,
                sentiment=sentiment,
                tags=emotional_tags or [],
            ),
            activation=ActivationState(
                current_level=0.7 + (significance * 0.3),  # New memories start active
                base_strength=0.3 + (significance * 0.4),  # Important memories start stronger
                access_count=1,
                last_accessed=now,
                decay_rate=decay_rate,
            ),
            metadata=MemoryMetadata(
                confidence=confidence,
                source=source,
            ),
            created_at=now,
            updated_at=now,
        )

    def record_access(self):
        """Record that this memory was retrieved, strengthening it."""
        now = datetime.now(timezone.utc).isoformat()
        self.activation.access_count += 1
        self.activation.last_accessed = now
        # Each access strengthens base strength (diminishing returns)
        strength_boost = 0.05 * (1.0 - self.activation.base_strength)
        self.activation.base_strength = min(1.0, self.activation.base_strength + strength_boost)
        self.activation.current_level = min(1.0, self.activation.base_strength + 0.3)
        self.updated_at = now

    def revise(self, new_content: str, reason: str):
        """Update memory content, preserving revision history (reconstructive memory)."""
        now = datetime.now(timezone.utc).isoformat()
        self.metadata.revision_history.append(RevisionEntry(
            timestamp=now,
            previous_content=self.content,
            reason=reason,
        ))
        self.content = new_content
        self.updated_at = now

    def add_connection(self, target_id: str, weight: float, relation: str):
        """Add or update a connection to another memory."""
        for conn in self.connections:
            if conn.target_id == target_id:
                # Strengthen existing connection (Hebbian learning)
                conn.weight = min(1.0, conn.weight + weight * 0.3)
                return
        self.connections.append(Connection(target_id=target_id, weight=weight, relation=relation))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "content": self.content,
            "context": self.context.to_dict(),
            "emotional_valence": self.emotional_valence.to_dict(),
            "activation": self.activation.to_dict(),
            "connections": [c.to_dict() for c in self.connections],
            "metadata": self.metadata.to_dict(),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> MemoryNode:
        node = cls(
            id=d["id"],
            type=d["type"],
            content=d["content"],
            context=MemoryContext.from_dict(d.get("context", {})),
            emotional_valence=EmotionalValence.from_dict(d.get("emotional_valence", {})),
            activation=ActivationState.from_dict(d.get("activation", {})),
            connections=[Connection.from_dict(c) for c in d.get("connections", [])],
            metadata=MemoryMetadata.from_dict(d.get("metadata", {})),
            created_at=d.get("created_at", ""),
            updated_at=d.get("updated_at", ""),
        )
        return node

    def __repr__(self) -> str:
        return (
            f"MemoryNode(id={self.id!r}, type={self.type!r}, "
            f"content={self.content[:50]!r}..., "
            f"activation={self.activation.current_level:.2f}, "
            f"strength={self.activation.base_strength:.2f})"
        )
