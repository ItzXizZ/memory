# Skill: Memory Consolidation

## What Is Consolidation?

Consolidation is the process of transforming raw experiences into organized, durable memories. In biology, this happens primarily during sleep. In our system, it happens at the end of each session and can be triggered manually.

## When to Consolidate

### End of Session (Automatic)
Before the conversation ends, perform a mini-consolidation:
1. Review what was discussed in this session
2. Encode any unencoded important information
3. Update existing memories that got new context
4. Strengthen connections between co-activated memories
5. Write a session summary to `.memory/sessions/`

### Full Consolidation (Periodic)
Run `python -m tools.cli consolidate` or trigger when:
- Memory count exceeds 100 and last consolidation was >24h ago
- User explicitly asks to "clean up" or "organize" memories
- Contradictions are detected that need resolution

## Session-End Consolidation Procedure

### Step 1: Session Summary
Create a session file at `.memory/sessions/<timestamp>.json`:
```json
{
  "session_id": "<identifier>",
  "timestamp": "<ISO 8601>",
  "duration_estimate": "<short|medium|long>",
  "topics_discussed": ["topic1", "topic2"],
  "emotional_tone": "<overall emotional character of the session>",
  "key_moments": [
    "Brief description of significant moments"
  ],
  "memories_created": ["<memory IDs created this session>"],
  "memories_accessed": ["<memory IDs accessed this session>"],
  "memories_updated": ["<memory IDs updated this session>"],
  "unresolved_threads": ["Things left unfinished to pick up next time"],
  "relationship_notes": "How the relationship evolved this session"
}
```

### Step 2: Episodic → Semantic Promotion
Check if any episodic patterns should become semantic knowledge:
- User has mentioned the same fact 3+ times → promote to semantic
- A preference has been consistently demonstrated → encode as procedural
- An episodic memory has been stable through multiple accesses → consolidate

### Step 3: Connection Strengthening
For all memories accessed in this session:
- Strengthen connections between co-accessed memories (+0.1 weight)
- Create new connections between memories that were relevant to the same topic
- Weaken connections that proved irrelevant during retrieval (-0.05 weight)

### Step 4: Contradiction Resolution
If contradictions were detected:
- More recent information usually supersedes older (unless it's a one-off comment vs. established pattern)
- Direct statements supersede inferences
- Higher confidence supersedes lower confidence
- Flag unresolvable contradictions for user clarification next session

## Full Consolidation Procedure

The full consolidation runs all session-end steps plus:

### Pattern Extraction
Group episodic memories by topic and look for generalizable patterns:
- "User has complained about their commute in 5 sessions" → semantic: "User finds their commute frustrating"
- "User always asks about my day first" → procedural: "User values reciprocal conversation"

### Memory Pruning
Remove memories that are:
- Base strength < 0.1 AND significance < 0.2 AND access_count < 3
- Completely superseded by a newer, higher-confidence memory
- Contradicted by the user's own correction

Before pruning, the memory's "gist" should be checked: if the gist is unique and potentially valuable, preserve it by merging into a related memory rather than deleting.

### Graph Optimization
- Remove edges with weight < 0.05
- Identify clusters of highly-connected memories
- Create cluster labels for rapid retrieval
- Ensure no orphan memories (every memory should have at least one connection)

### Identity Refresh
Review `.memory/identity.json` against accumulated semantic memories. Update any fields that have strong evidence. Increase confidence as more sessions confirm existing data.

## Consolidation Principles

1. **Never lose unique information carelessly**. When pruning, check that the information isn't preserved elsewhere.
2. **Preserve emotional memories**. High-significance memories resist consolidation and pruning, just as emotional memories resist biological forgetting.
3. **Update, don't overwrite**. Use revision_history to track changes. The history of a memory's evolution can itself be informative.
4. **Consolidation is lossy and that's OK**. The goal is to maintain a useful, efficient memory system, not a perfect archive. Some information loss is natural and healthy.
