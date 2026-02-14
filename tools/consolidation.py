"""
Memory consolidation - mimicking biological sleep-based memory processing.

During biological sleep, the brain:
1. Replays recent experiences (hippocampal replay)
2. Extracts patterns and generalizations (semantic consolidation)
3. Strengthens important memories (synaptic homeostasis)
4. Prunes weak/redundant connections (synaptic downscaling)
5. Integrates new memories with existing knowledge

This module implements analogous processes for our memory system.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .models import MemoryNode, MemoryType
from .engine import MemoryEngine


class ConsolidationEngine:
    """
    Implements memory consolidation processes.

    Should be run periodically (analogous to sleep cycles) to:
    - Extract semantic memories from episodic patterns
    - Strengthen frequently co-activated connections
    - Prune weak memories and connections
    - Identify and resolve contradictions
    - Update consolidation state
    """

    def __init__(self, engine: MemoryEngine):
        self.engine = engine
        self.state_path = engine.memory_dir / "consolidation_state.json"
        self.state = self._load_state()
        self.report: list[str] = []

    def _load_state(self) -> dict:
        if self.state_path.exists():
            with open(self.state_path) as f:
                return json.load(f)
        return {
            "last_full_consolidation": None,
            "last_decay_pass": None,
            "last_pruning_pass": None,
            "pending_consolidations": [],
            "consolidation_history": [],
            "statistics": {
                "total_memories_created": 0,
                "total_memories_pruned": 0,
                "total_memories_consolidated": 0,
                "total_connections_formed": 0,
                "total_connections_pruned": 0,
            },
        }

    def _save_state(self):
        with open(self.state_path, "w") as f:
            json.dump(self.state, f, indent=2)

    def run_full_consolidation(self) -> list[str]:
        """
        Run a complete consolidation cycle (analogous to a full sleep cycle).

        Returns a report of what was done.
        """
        self.report = []
        now = datetime.now(timezone.utc).isoformat()

        self.report.append(f"=== Consolidation started at {now} ===")

        # Phase 1: Decay pass - update activation levels
        self._decay_pass()

        # Phase 2: Prune weak memories
        pruned = self._pruning_pass()

        # Phase 3: Strengthen frequently co-accessed patterns
        self._strengthen_patterns()

        # Phase 4: Extract semantic memories from episodic clusters
        extracted = self._extract_semantic_patterns()

        # Phase 5: Prune weak graph connections
        self._prune_connections()

        # Phase 6: Detect contradictions
        self._detect_contradictions()

        # Update state
        self.state["last_full_consolidation"] = now
        self.state["consolidation_history"].append({
            "timestamp": now,
            "memories_pruned": pruned,
            "semantic_extracted": extracted,
        })
        # Keep only last 50 consolidation records
        self.state["consolidation_history"] = self.state["consolidation_history"][-50:]
        self._save_state()

        self.report.append(f"=== Consolidation complete ===")
        return self.report

    def _decay_pass(self):
        """Apply time-based decay to all memory activation levels."""
        now = datetime.now(timezone.utc)
        updated = 0

        for memory_type in ["episodic", "semantic", "procedural"]:
            store = self.engine._stores.get(memory_type)
            if not store:
                continue
            for mem in store.all_memories():
                old_level = mem.activation.current_level
                new_level = self.engine._compute_activation(mem, now)
                if abs(old_level - new_level) > 0.01:
                    mem.activation.current_level = new_level
                    store.update(mem)
                    updated += 1

        self.state["last_decay_pass"] = now.isoformat()
        self.report.append(f"Decay pass: updated {updated} memory activation levels")

    def _pruning_pass(self) -> int:
        """
        Prune memories that have decayed below viability threshold.

        Biological analog: synaptic downscaling during sleep removes weak traces.
        Memories are only fully pruned if they:
        - Have very low base strength (<0.1)
        - Have low emotional significance (<0.2)
        - Haven't been accessed recently
        - Have low confidence
        """
        pruned = 0
        now = datetime.now(timezone.utc)

        for memory_type in ["episodic", "semantic", "procedural"]:
            store = self.engine._stores.get(memory_type)
            if not store:
                continue

            to_remove = []
            for mem in store.all_memories():
                activation = self.engine._compute_activation(mem, now)
                should_prune = (
                    activation < 0.05
                    and mem.activation.base_strength < 0.1
                    and mem.emotional_valence.significance < 0.2
                    and mem.metadata.confidence < 0.5
                    and mem.activation.access_count < 3
                )
                if should_prune:
                    to_remove.append(mem.id)

            for mem_id in to_remove:
                store.remove(mem_id)
                self._remove_graph_edges(mem_id)
                pruned += 1

        self.state["last_pruning_pass"] = now.isoformat()
        self.state["statistics"]["total_memories_pruned"] += pruned
        self.report.append(f"Pruning pass: removed {pruned} weak memories")
        return pruned

    def _strengthen_patterns(self):
        """
        Strengthen connections between frequently co-activated memories.

        Biological analog: hippocampal replay strengthens associated traces.
        """
        strengthened = 0
        edges = self.engine._graph.get("edges", [])

        for edge in edges:
            source = self.engine._get_memory_by_id(edge["source"])
            target = self.engine._get_memory_by_id(edge["target"])
            if not source or not target:
                continue

            # If both memories have been accessed multiple times, strengthen
            co_activation = min(source.activation.access_count, target.activation.access_count)
            if co_activation >= 2:
                boost = min(0.1, co_activation * 0.02)
                old_weight = edge["weight"]
                edge["weight"] = min(1.0, edge["weight"] + boost)
                if edge["weight"] > old_weight:
                    strengthened += 1

        if strengthened > 0:
            self.engine._save_graph()
        self.report.append(f"Pattern strengthening: reinforced {strengthened} connections")

    def _extract_semantic_patterns(self) -> int:
        """
        Extract semantic memories from repeated episodic patterns.

        Biological analog: repeated experiences get abstracted into general knowledge.
        When multiple episodic memories share common themes, a semantic memory
        is created capturing the generalization.
        """
        extracted = 0
        episodic_mems = self.engine.episodic.all_memories()

        if len(episodic_mems) < 3:
            self.report.append("Semantic extraction: insufficient episodic memories")
            return 0

        # Group by topic
        topic_groups: dict[str, list[MemoryNode]] = defaultdict(list)
        for mem in episodic_mems:
            if mem.context.topic:
                topic_groups[mem.context.topic.lower()].append(mem)

        for topic, mems in topic_groups.items():
            if len(mems) < 3:
                continue

            # Check if a semantic memory already exists for this topic
            existing = [
                m for m in self.engine.semantic.all_memories()
                if topic in m.content.lower() and m.metadata.source == "consolidation"
            ]
            if existing:
                continue

            # Create a consolidated semantic memory
            avg_significance = sum(m.emotional_valence.significance for m in mems) / len(mems)
            avg_sentiment = sum(m.emotional_valence.sentiment for m in mems) / len(mems)

            # Collect unique emotional tags
            all_tags = set()
            for m in mems:
                all_tags.update(m.emotional_valence.tags)

            semantic_content = f"[Consolidated from {len(mems)} episodes] Topic: {topic}"

            semantic_mem = MemoryNode.create(
                content=semantic_content,
                memory_type="semantic",
                significance=min(1.0, avg_significance + 0.1),
                sentiment=avg_sentiment,
                emotional_tags=list(all_tags),
                source="consolidation",
                confidence=0.7,
                topic=topic,
                trigger="consolidation_process",
                decay_rate=0.02,  # Semantic memories decay very slowly
            )

            self.engine.encode(semantic_mem)

            # Connect to source episodic memories
            for mem in mems:
                self.engine.connect(semantic_mem.id, mem.id, 0.6, "semantic")
                # Mark episodic memory as consolidated
                mem.metadata.consolidated = True
                self.engine._update_memory_in_store(mem)

            extracted += 1

        self.state["statistics"]["total_memories_consolidated"] += extracted
        self.report.append(f"Semantic extraction: created {extracted} semantic memories from episodic patterns")
        return extracted

    def _prune_connections(self):
        """Remove very weak connections from the graph."""
        pruned = 0
        edges = self.engine._graph.get("edges", [])
        strong_edges = []

        for edge in edges:
            if edge["weight"] >= 0.05:
                strong_edges.append(edge)
            else:
                pruned += 1

        if pruned > 0:
            self.engine._graph["edges"] = strong_edges
            self.engine._save_graph()
            self.state["statistics"]["total_connections_pruned"] += pruned

        self.report.append(f"Connection pruning: removed {pruned} weak connections")

    def _detect_contradictions(self):
        """
        Detect potentially contradictory memories.

        Biological analog: interference effects in memory retrieval.
        """
        contradictions = []
        semantic_mems = self.engine.semantic.all_memories()

        # Simple heuristic: find memories about the same topic with different sentiments
        topic_mems: dict[str, list[MemoryNode]] = defaultdict(list)
        for mem in semantic_mems:
            if mem.context.topic:
                topic_mems[mem.context.topic.lower()].append(mem)

        for topic, mems in topic_mems.items():
            if len(mems) < 2:
                continue
            sentiments = [m.emotional_valence.sentiment for m in mems]
            if max(sentiments) - min(sentiments) > 1.0:
                contradictions.append((topic, [m.id for m in mems]))

        if contradictions:
            self.report.append(
                f"Contradiction detection: found {len(contradictions)} potential conflicts"
            )
            for topic, ids in contradictions:
                self.report.append(f"  - Topic '{topic}': memories {ids}")
        else:
            self.report.append("Contradiction detection: no conflicts found")

    def _remove_graph_edges(self, memory_id: str):
        """Remove all graph edges involving a given memory."""
        edges = self.engine._graph.get("edges", [])
        self.engine._graph["edges"] = [
            e for e in edges
            if e["source"] != memory_id and e["target"] != memory_id
        ]
