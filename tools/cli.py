"""
CLI interface for the bio-inspired memory system.

Provides command-line tools for memory management, inspection,
consolidation, and diagnostics.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import MemoryEngine
from .consolidation import ConsolidationEngine
from .decay import DecayEngine


def get_engine(base_dir: str = ".") -> MemoryEngine:
    return MemoryEngine(base_dir)


def cmd_status(args):
    """Show memory system status."""
    engine = get_engine(args.dir)
    counts = engine.memory_count()
    total = sum(counts.values())

    print(f"Memory System Status")
    print(f"{'─' * 40}")
    print(f"Total memories: {total}")
    for mtype, count in counts.items():
        print(f"  {mtype}: {count}")

    # Identity status
    identity = engine.identity
    name = identity.get("name") or "(unknown)"
    print(f"\nUser identity: {name}")
    print(f"Identity confidence: {identity.get('confidence', 0)}")

    # Graph stats
    graph = engine._graph
    print(f"\nAssociative graph:")
    print(f"  Edges: {len(graph.get('edges', []))}")
    print(f"  Clusters: {len(graph.get('clusters', []))}")

    # High activation memories
    high = engine.get_high_activation_memories(threshold=0.5, limit=5)
    if high:
        print(f"\nTop active memories:")
        for mem in high:
            preview = mem.content[:60].replace("\n", " ")
            print(f"  [{mem.activation.current_level:.2f}] {preview}")


def cmd_search(args):
    """Search memories using System 1 or System 2."""
    engine = get_engine(args.dir)

    if args.system == 1:
        results = engine.system1_retrieve(query=args.query, top_k=args.limit)
        print(f"System 1 results for '{args.query}':")
    else:
        results = engine.system2_retrieve(query=args.query, max_results=args.limit)
        print(f"System 2 results for '{args.query}':")

    if not results:
        print("  (no matches)")
        return

    for mem in results:
        preview = mem.content[:80].replace("\n", " ")
        print(f"\n  [{mem.id}] ({mem.type})")
        print(f"    {preview}")
        print(f"    activation={mem.activation.current_level:.2f} "
              f"strength={mem.activation.base_strength:.2f} "
              f"significance={mem.emotional_valence.significance:.2f}")


def cmd_consolidate(args):
    """Run memory consolidation."""
    engine = get_engine(args.dir)
    consolidation = ConsolidationEngine(engine)

    print("Running memory consolidation...")
    report = consolidation.run_full_consolidation()
    for line in report:
        print(f"  {line}")


def cmd_decay(args):
    """Show decay status and forecast."""
    engine = get_engine(args.dir)
    decay_engine = DecayEngine(engine)

    if args.forecast:
        forecast = decay_engine.get_decay_forecast(hours_ahead=args.hours)
        print(f"Decay forecast ({args.hours}h lookahead):")
        if not forecast:
            print("  No significant decay predicted")
        for item in forecast:
            print(f"\n  [{item['id']}] ({item['type']})")
            print(f"    {item['content_preview']}")
            print(f"    {item['current_activation']:.3f} -> {item['predicted_activation']:.3f} "
                  f"({'AT RISK' if item['at_risk'] else 'stable'})")
    else:
        summary = decay_engine.apply_decay()
        print(f"Decay status:")
        print(f"  Total: {summary['total_processed']}")
        print(f"  Vivid (>0.6): {summary['vivid']}")
        print(f"  Clear (0.3-0.6): {summary['clear']}")
        print(f"  Fading (0.1-0.3): {summary['fading']}")
        print(f"  Dim (0.05-0.1): {summary['dim']}")
        print(f"  Forgotten (<0.05): {summary['forgotten']}")


def cmd_inspect(args):
    """Inspect a specific memory by ID."""
    engine = get_engine(args.dir)
    mem = engine.get_memory(args.id)

    if not mem:
        print(f"Memory {args.id} not found")
        sys.exit(1)

    print(json.dumps(mem.to_dict(), indent=2))


def cmd_dump(args):
    """Dump all memories as JSON."""
    engine = get_engine(args.dir)
    all_mems = engine.get_all_memories()
    output = [mem.to_dict() for mem in all_mems]
    print(json.dumps(output, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description="Bio-Inspired Memory System CLI",
        prog="memory",
    )
    parser.add_argument("--dir", default=".", help="Base directory for memory store")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Status
    sub = subparsers.add_parser("status", help="Show memory system status")
    sub.set_defaults(func=cmd_status)

    # Search
    sub = subparsers.add_parser("search", help="Search memories")
    sub.add_argument("query", help="Search query")
    sub.add_argument("--system", type=int, default=2, choices=[1, 2],
                     help="Retrieval system (1=fast, 2=thorough)")
    sub.add_argument("--limit", type=int, default=10, help="Max results")
    sub.set_defaults(func=cmd_search)

    # Consolidate
    sub = subparsers.add_parser("consolidate", help="Run memory consolidation")
    sub.set_defaults(func=cmd_consolidate)

    # Decay
    sub = subparsers.add_parser("decay", help="Show decay status")
    sub.add_argument("--forecast", action="store_true", help="Show decay forecast")
    sub.add_argument("--hours", type=float, default=168, help="Forecast lookahead in hours")
    sub.set_defaults(func=cmd_decay)

    # Inspect
    sub = subparsers.add_parser("inspect", help="Inspect a specific memory")
    sub.add_argument("id", help="Memory ID")
    sub.set_defaults(func=cmd_inspect)

    # Dump
    sub = subparsers.add_parser("dump", help="Dump all memories as JSON")
    sub.set_defaults(func=cmd_dump)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
