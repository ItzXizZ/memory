"""
Core memory engine - CRUD operations, search, and memory store management.

This module handles the fundamental operations of reading, writing, and
searching memory stores. It provides both System 1 (fast, pattern-matching)
and System 2 (deliberate, graph-traversal) retrieval mechanisms.
"""

from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .models import (
    MemoryNode,
    MemoryType,
    RelationType,
    Connection,
    generate_memory_id,
)


MEMORY_DIR = Path(".memory")


class MemoryStore:
    """Manages a single memory store file (episodic, semantic, or procedural)."""

    def __init__(self, store_path: Path):
        self.path = store_path
        self._data = self._load()

    def _load(self) -> dict:
        if self.path.exists():
            with open(self.path) as f:
                return json.load(f)
        return {"memories": [], "total_count": 0, "last_consolidation": None}

    def save(self):
        self._data["total_count"] = len(self._data["memories"])
        with open(self.path, "w") as f:
            json.dump(self._data, f, indent=2)

    def add(self, memory: MemoryNode) -> str:
        self._data["memories"].append(memory.to_dict())
        self.save()
        return memory.id

    def get(self, memory_id: str) -> Optional[MemoryNode]:
        for m in self._data["memories"]:
            if m["id"] == memory_id:
                return MemoryNode.from_dict(m)
        return None

    def update(self, memory: MemoryNode):
        for i, m in enumerate(self._data["memories"]):
            if m["id"] == memory.id:
                self._data["memories"][i] = memory.to_dict()
                self.save()
                return
        raise KeyError(f"Memory {memory.id} not found in store")

    def remove(self, memory_id: str) -> bool:
        before = len(self._data["memories"])
        self._data["memories"] = [m for m in self._data["memories"] if m["id"] != memory_id]
        if len(self._data["memories"]) < before:
            self.save()
            return True
        return False

    def all_memories(self) -> list[MemoryNode]:
        return [MemoryNode.from_dict(m) for m in self._data["memories"]]

    def count(self) -> int:
        return len(self._data["memories"])


class MemoryEngine:
    """
    The core memory engine implementing biologically-inspired memory operations.

    Manages all memory stores and provides both System 1 (fast/intuitive) and
    System 2 (deliberate/analytical) retrieval mechanisms.
    """

    def __init__(self, base_dir: Path | str = "."):
        self.base_dir = Path(base_dir)
        self.memory_dir = self.base_dir / ".memory"

        # Initialize stores
        self.episodic = MemoryStore(self.memory_dir / "episodic.json")
        self.semantic = MemoryStore(self.memory_dir / "semantic.json")
        self.procedural = MemoryStore(self.memory_dir / "procedural.json")
        self._stores = {
            "episodic": self.episodic,
            "semantic": self.semantic,
            "procedural": self.procedural,
        }

        # Load graph
        self._graph = self._load_graph()

        # Load identity
        self._identity = self._load_identity()

    def _load_graph(self) -> dict:
        path = self.memory_dir / "graph.json"
        if path.exists():
            with open(path) as f:
                return json.load(f)
        return {"edges": [], "clusters": [], "total_edges": 0, "last_updated": None}

    def _save_graph(self):
        self._graph["total_edges"] = len(self._graph["edges"])
        self._graph["last_updated"] = datetime.now(timezone.utc).isoformat()
        with open(self.memory_dir / "graph.json", "w") as f:
            json.dump(self._graph, f, indent=2)

    def _load_identity(self) -> dict:
        path = self.memory_dir / "identity.json"
        if path.exists():
            with open(path) as f:
                return json.load(f)
        return {}

    def save_identity(self, identity: dict):
        self._identity = identity
        identity["last_updated"] = datetime.now(timezone.utc).isoformat()
        with open(self.memory_dir / "identity.json", "w") as f:
            json.dump(identity, f, indent=2)

    @property
    def identity(self) -> dict:
        return self._identity

    # ── Memory Creation ─────────────────────────────────────────────

    def encode(self, memory: MemoryNode) -> str:
        """
        Encode a new memory into the appropriate store.
        Mimics biological encoding: attention + emotional significance determine
        initial trace strength.
        """
        store = self._stores.get(memory.type)
        if not store:
            raise ValueError(f"Unknown memory type: {memory.type}")

        memory_id = store.add(memory)

        # Auto-connect to recent memories in same store (temporal proximity)
        recent = self._get_recent_memories(memory.type, limit=5)
        for recent_mem in recent:
            if recent_mem.id != memory.id:
                self._add_graph_edge(memory.id, recent_mem.id, 0.3, "temporal")
                memory.add_connection(recent_mem.id, 0.3, "temporal")

        store.update(memory)
        self._save_graph()
        return memory_id

    def encode_quick(
        self,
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
    ) -> str:
        """Convenience method for quick memory encoding."""
        memory = MemoryNode.create(
            content=content,
            memory_type=memory_type,
            significance=significance,
            sentiment=sentiment,
            emotional_tags=emotional_tags,
            source=source,
            confidence=confidence,
            topic=topic,
            trigger=trigger,
            session_id=session_id,
        )
        return self.encode(memory)

    # ── System 1: Fast Retrieval ────────────────────────────────────

    def system1_retrieve(
        self,
        query: str = "",
        top_k: int = 10,
        activation_threshold: float = 0.3,
    ) -> list[MemoryNode]:
        """
        System 1 retrieval: fast, automatic, pattern-matching.

        Returns high-activation memories that match the query through simple
        keyword overlap. Mimics the automatic surfacing of memories in human
        cognition - you don't "try" to remember, relevant memories just appear.

        Strategy:
        1. Get all memories above activation threshold
        2. Score by keyword overlap with query + activation level
        3. Return top-k results sorted by combined score
        """
        all_memories = []
        for store in self._stores.values():
            all_memories.extend(store.all_memories())

        # Apply decay to activation levels
        now = datetime.now(timezone.utc)
        for mem in all_memories:
            mem.activation.current_level = self._compute_activation(mem, now)

        # Filter by activation threshold
        active = [m for m in all_memories if m.activation.current_level >= activation_threshold]

        if not query:
            # No query - just return most active memories
            active.sort(key=lambda m: m.activation.current_level, reverse=True)
            return active[:top_k]

        # Score by keyword overlap + activation + emotional significance
        query_terms = set(query.lower().split())
        scored = []
        for mem in active:
            content_terms = set(mem.content.lower().split())
            topic_terms = set(mem.context.topic.lower().split()) if mem.context.topic else set()
            all_terms = content_terms | topic_terms

            # Keyword overlap score
            if query_terms:
                overlap = len(query_terms & all_terms) / len(query_terms)
            else:
                overlap = 0

            # Combined score: keyword match + activation + emotional significance
            score = (
                overlap * 0.4
                + mem.activation.current_level * 0.35
                + mem.emotional_valence.significance * 0.25
            )
            scored.append((score, mem))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [mem for _, mem in scored[:top_k]]

    # ── System 2: Deliberate Retrieval ──────────────────────────────

    def system2_retrieve(
        self,
        query: str,
        memory_types: list[str] | None = None,
        min_confidence: float = 0.0,
        include_weak: bool = True,
        max_results: int = 20,
        search_depth: int = 2,
    ) -> list[MemoryNode]:
        """
        System 2 retrieval: deliberate, analytical, graph-traversing.

        Performs a thorough search across memory stores, follows associative
        connections, and reasons about relevance. Mimics effortful recall -
        "let me think about this" - actively searching and reconstructing.

        Strategy:
        1. Full-text search across all relevant stores
        2. Follow associative connections from matches (spreading activation)
        3. Rank by relevance, confidence, and connection strength
        4. Return comprehensive results with connection context
        """
        types = memory_types or ["episodic", "semantic", "procedural"]
        query_lower = query.lower()
        query_terms = set(query_lower.split())

        # Phase 1: Direct content search across all stores
        direct_matches: list[tuple[float, MemoryNode]] = []
        for type_name in types:
            store = self._stores.get(type_name)
            if not store:
                continue
            for mem in store.all_memories():
                if not include_weak and mem.activation.base_strength < 0.2:
                    continue
                if mem.metadata.confidence < min_confidence:
                    continue

                score = self._relevance_score(mem, query_lower, query_terms)
                if score > 0.1:
                    direct_matches.append((score, mem))

        # Phase 2: Spreading activation from direct matches
        activated_ids: dict[str, float] = {}
        for score, mem in direct_matches:
            # Activate connected memories
            connected = self._get_connected(mem.id, depth=search_depth)
            for conn_id, conn_weight in connected:
                if conn_id not in activated_ids:
                    activated_ids[conn_id] = 0
                activated_ids[conn_id] += score * conn_weight

        # Phase 3: Retrieve activated memories not already in direct matches
        direct_ids = {mem.id for _, mem in direct_matches}
        for mem_id, activation_score in activated_ids.items():
            if mem_id in direct_ids:
                continue
            mem = self._get_memory_by_id(mem_id)
            if mem and activation_score > 0.05:
                direct_matches.append((activation_score * 0.7, mem))

        # Sort by score and return
        direct_matches.sort(key=lambda x: x[0], reverse=True)

        results = []
        seen = set()
        for _, mem in direct_matches:
            if mem.id not in seen:
                seen.add(mem.id)
                mem.record_access()
                self._update_memory_in_store(mem)
                results.append(mem)
            if len(results) >= max_results:
                break

        return results

    # ── Spreading Activation ────────────────────────────────────────

    def spread_activation(
        self,
        source_id: str,
        activation_energy: float = 1.0,
        decay_factor: float = 0.5,
        max_depth: int = 3,
        threshold: float = 0.05,
    ) -> dict[str, float]:
        """
        Spreading activation from a source memory node.

        When a memory is accessed, activation spreads to connected memories
        proportional to connection weight, decaying with distance. This mimics
        the biological process of neural spreading activation.

        Returns dict of {memory_id: activation_level} for all activated nodes.
        """
        activated = {}
        frontier = [(source_id, activation_energy)]
        visited = set()

        for depth in range(max_depth):
            next_frontier = []
            for node_id, energy in frontier:
                if node_id in visited or energy < threshold:
                    continue
                visited.add(node_id)
                activated[node_id] = energy

                # Spread to connected nodes
                for edge in self._graph.get("edges", []):
                    if edge["source"] == node_id:
                        target = edge["target"]
                        spread_energy = energy * edge["weight"] * decay_factor
                        if target not in visited and spread_energy >= threshold:
                            next_frontier.append((target, spread_energy))
                    elif edge["target"] == node_id:
                        target = edge["source"]
                        spread_energy = energy * edge["weight"] * decay_factor
                        if target not in visited and spread_energy >= threshold:
                            next_frontier.append((target, spread_energy))

            frontier = next_frontier

        return activated

    # ── Connection Management ───────────────────────────────────────

    def connect(
        self,
        source_id: str,
        target_id: str,
        weight: float = 0.5,
        relation: str = "semantic",
    ):
        """Create or strengthen a connection between two memories."""
        self._add_graph_edge(source_id, target_id, weight, relation)

        # Update the memory nodes themselves
        source = self._get_memory_by_id(source_id)
        target = self._get_memory_by_id(target_id)
        if source:
            source.add_connection(target_id, weight, relation)
            self._update_memory_in_store(source)
        if target:
            target.add_connection(source_id, weight, relation)
            self._update_memory_in_store(target)

        self._save_graph()

    def strengthen_connection(self, source_id: str, target_id: str, boost: float = 0.1):
        """Strengthen an existing connection (Hebbian learning)."""
        for edge in self._graph.get("edges", []):
            if (edge["source"] == source_id and edge["target"] == target_id) or \
               (edge["source"] == target_id and edge["target"] == source_id):
                edge["weight"] = min(1.0, edge["weight"] + boost)
                self._save_graph()
                return True
        return False

    # ── Query Helpers ───────────────────────────────────────────────

    def get_all_memories(self, memory_type: str | None = None) -> list[MemoryNode]:
        """Get all memories, optionally filtered by type."""
        if memory_type:
            store = self._stores.get(memory_type)
            return store.all_memories() if store else []
        result = []
        for store in self._stores.values():
            result.extend(store.all_memories())
        return result

    def get_memory(self, memory_id: str) -> Optional[MemoryNode]:
        """Retrieve a specific memory by ID."""
        return self._get_memory_by_id(memory_id)

    def get_high_activation_memories(self, threshold: float = 0.5, limit: int = 20) -> list[MemoryNode]:
        """Get memories with activation above threshold."""
        now = datetime.now(timezone.utc)
        all_mems = self.get_all_memories()
        active = []
        for mem in all_mems:
            level = self._compute_activation(mem, now)
            if level >= threshold:
                mem.activation.current_level = level
                active.append(mem)
        active.sort(key=lambda m: m.activation.current_level, reverse=True)
        return active[:limit]

    def get_recent_memories(self, limit: int = 10) -> list[MemoryNode]:
        """Get the most recently created memories."""
        all_mems = self.get_all_memories()
        all_mems.sort(key=lambda m: m.created_at, reverse=True)
        return all_mems[:limit]

    def get_important_memories(self, limit: int = 10) -> list[MemoryNode]:
        """Get the most emotionally significant memories."""
        all_mems = self.get_all_memories()
        all_mems.sort(key=lambda m: m.emotional_valence.significance, reverse=True)
        return all_mems[:limit]

    def memory_count(self) -> dict[str, int]:
        """Return count of memories by type."""
        return {name: store.count() for name, store in self._stores.items()}

    # ── Internal Helpers ────────────────────────────────────────────

    def _compute_activation(self, memory: MemoryNode, now: datetime) -> float:
        """
        Compute current activation level using power-law decay (Ebbinghaus curve).

        A(t) = B + (P - B) * t^(-d)

        Where:
        - B = base strength (long-term, from repetition/significance)
        - P = peak activation (1.0 at time of last access)
        - t = time since last access (in hours)
        - d = decay rate
        """
        try:
            last = datetime.fromisoformat(memory.activation.last_accessed)
            hours_elapsed = max(0.1, (now - last).total_seconds() / 3600)
        except (ValueError, TypeError):
            hours_elapsed = 24  # Default to 1 day if parse fails

        base = memory.activation.base_strength
        decay = memory.activation.decay_rate

        # Power-law decay from peak (1.0) toward base strength
        if hours_elapsed <= 0.1:
            return min(1.0, base + 0.5)

        decayed = base + (1.0 - base) * (hours_elapsed ** (-decay))

        # Emotional significance provides a floor
        emotional_floor = memory.emotional_valence.significance * 0.3

        return min(1.0, max(emotional_floor, decayed))

    def _relevance_score(self, memory: MemoryNode, query_lower: str, query_terms: set) -> float:
        """Compute relevance score for System 2 retrieval."""
        content_lower = memory.content.lower()

        # Exact substring match (strongest signal)
        if query_lower in content_lower:
            substring_score = 0.8
        else:
            substring_score = 0.0

        # Word overlap
        content_terms = set(content_lower.split())
        topic_terms = set(memory.context.topic.lower().split()) if memory.context.topic else set()
        all_terms = content_terms | topic_terms
        if query_terms:
            overlap = len(query_terms & all_terms) / len(query_terms)
        else:
            overlap = 0

        # Emotional significance bonus
        significance_bonus = memory.emotional_valence.significance * 0.1

        # Confidence factor
        confidence_factor = memory.metadata.confidence

        return (substring_score + overlap * 0.5 + significance_bonus) * confidence_factor

    def _get_memory_by_id(self, memory_id: str) -> Optional[MemoryNode]:
        """Look up a memory by ID across all stores."""
        for store in self._stores.values():
            mem = store.get(memory_id)
            if mem:
                return mem
        return None

    def _update_memory_in_store(self, memory: MemoryNode):
        """Update a memory in its appropriate store."""
        store = self._stores.get(memory.type)
        if store:
            try:
                store.update(memory)
            except KeyError:
                pass

    def _get_recent_memories(self, memory_type: str, limit: int = 5) -> list[MemoryNode]:
        """Get the most recent memories of a given type."""
        store = self._stores.get(memory_type)
        if not store:
            return []
        mems = store.all_memories()
        mems.sort(key=lambda m: m.created_at, reverse=True)
        return mems[:limit]

    def _add_graph_edge(self, source: str, target: str, weight: float, relation: str):
        """Add or update an edge in the memory graph."""
        for edge in self._graph.get("edges", []):
            if (edge["source"] == source and edge["target"] == target) or \
               (edge["source"] == target and edge["target"] == source):
                edge["weight"] = min(1.0, max(edge["weight"], weight))
                return
        self._graph.setdefault("edges", []).append({
            "source": source,
            "target": target,
            "weight": weight,
            "relation": relation,
        })

    def _get_connected(self, memory_id: str, depth: int = 1) -> list[tuple[str, float]]:
        """Get connected memory IDs with their connection weights, up to given depth."""
        result = []
        visited = {memory_id}
        frontier = [memory_id]

        for _ in range(depth):
            next_frontier = []
            for node_id in frontier:
                for edge in self._graph.get("edges", []):
                    if edge["source"] == node_id and edge["target"] not in visited:
                        result.append((edge["target"], edge["weight"]))
                        visited.add(edge["target"])
                        next_frontier.append(edge["target"])
                    elif edge["target"] == node_id and edge["source"] not in visited:
                        result.append((edge["source"], edge["weight"]))
                        visited.add(edge["source"])
                        next_frontier.append(edge["source"])
            frontier = next_frontier

        return result
