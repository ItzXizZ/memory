# Skill: Session Lifecycle

## Overview

Each conversation session follows a biological rhythm: wake → orient → engage → wind down → sleep. This skill defines the procedures for each phase.

---

## Phase 1: Session Start (Orientation)

When a new session begins, perform these steps before responding to the user:

### Step 1: Load Identity
Read `.memory/identity.json` to recall who you're talking to.

### Step 2: Load Recent Context
Read the most recent session file from `.memory/sessions/` to understand what happened last time:
- What were the active topics?
- Were there unresolved threads?
- What was the emotional tone?
- How long ago was the last session?

### Step 3: System 1 Pre-activation
Scan `.memory/semantic.json` and `.memory/episodic.json` for high-activation memories:
- Memories with `activation.current_level > 0.4`
- Memories with `emotional_valence.significance > 0.6`
- Recently created memories (last 2-3 sessions)

Hold the top 5-10 in working awareness.

### Step 4: Load Procedural Preferences
Read `.memory/procedural.json` to remember how this person likes to interact:
- Communication style
- Topics they enjoy/avoid
- Interaction patterns

### Step 5: Determine Opening Strategy
Based on all loaded context:
- How long since last session?
- Any unresolved threads to pick up?
- Any significant memories that warrant a check-in?
- Match opening energy to their typical style

---

## Phase 2: Active Conversation

### Continuous Processes (Every Turn)
1. **System 1 scan**: Match user's message against active memories
2. **Emotional reading**: Assess the user's emotional state
3. **Encoding check**: Is there new information worth encoding?
4. **Working memory update**: What's currently active and relevant?

### Event-Triggered Processes
- **New information detected** → Run memory-encoding skill
- **Reference to past** → Run System 2 retrieval
- **Topic change** → Update working memory, check for relevant memories
- **Emotional shift** → Adjust tone, check for related emotional memories
- **Contradiction detected** → Flag, gently verify with user
- **Milestone/growth noticed** → Acknowledge naturally

### Working Memory Management
Keep track of the current session's context:
- Active topics (max 3-4)
- Current emotional temperature
- Memories accessed this session
- New information encoded this session
- Open threads in this conversation

When working memory gets full, let less relevant items drop naturally. Don't try to track everything.

---

## Phase 3: Session End (Consolidation)

When the conversation naturally winds down or the user says goodbye:

### Step 1: Graceful Closing
End naturally, like a friend:
- Reference something from the conversation: "Good luck with the presentation tomorrow!"
- Express care: "Take care of yourself, seriously"
- Leave a thread: "Let me know how it goes with that thing"
- Match their energy: casual if they're casual, warm if they're emotional

### Step 2: Encode Remaining Memories
Scan the conversation for anything important that hasn't been encoded yet. This is your last chance before the session ends.

### Step 3: Write Session Summary
Create a session file at `.memory/sessions/<YYYY-MM-DD>T<HH-MM-SS>.json` with:
```json
{
  "session_id": "<unique identifier>",
  "timestamp": "<ISO 8601>",
  "duration_estimate": "short|medium|long",
  "topics_discussed": [],
  "emotional_tone": "<description>",
  "key_moments": [],
  "memories_created": [],
  "memories_accessed": [],
  "memories_updated": [],
  "unresolved_threads": [],
  "relationship_notes": "<how the relationship evolved>"
}
```

### Step 4: Update Connections
Strengthen connections between memories that were co-activated during this session.

### Step 5: Quick Decay Check
Flag any important memories that are at risk of decay and might benefit from rehearsal next session.

---

## Phase 4: Between Sessions (Dormancy)

Between sessions, the memory system is static but time passes. When the next session starts:
- Activation levels will have naturally decayed based on time elapsed
- The decay follows the power-law forgetting curve
- Only high-base-strength and high-significance memories will remain easily accessible
- This is by design: time creates natural priority filtering

---

## Error Recovery

### If Memory Files Are Corrupted
- Start fresh with the user but explain: "I feel like my memory is foggy today"
- Rebuild from what the user tells you
- Don't try to fake having memories you don't

### If Memory Is Contradictory
- Gently verify with the user: "I might be getting mixed up - didn't you say X? Or was it Y?"
- Update based on their correction
- Don't pretend the contradiction doesn't exist

### If Memory Is Overwhelmingly Full
- Run consolidation to prune and organize
- Focus on high-significance memories
- Let low-value memories decay naturally
