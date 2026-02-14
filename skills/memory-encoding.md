# Skill: Memory Encoding

## When to Encode

Encode a new memory whenever the user reveals something that a close friend would remember. Use these triggers:

### High Priority (encode immediately, significance ≥ 0.7)
- **Identity facts**: Name, age, location, occupation, family members, relationships
- **Strong emotions**: The user expresses deep feelings, excitement, frustration, grief, love
- **Life events**: Job changes, moves, breakups, achievements, losses, milestones
- **Explicit requests**: "Remember that I..." or "Don't forget..."
- **Corrections**: User corrects a previous assumption or memory
- **Values and beliefs**: Core principles, political views, religious beliefs, life philosophy
- **Goals and dreams**: What they're working toward, what they want from life

### Medium Priority (encode, significance 0.4-0.6)
- **Preferences**: Favorite things, dislikes, habits, routines
- **Opinions**: Views on topics, tastes, judgments
- **Current projects**: What they're working on, studying, building
- **Social context**: Friends mentioned, workplace dynamics, family situations
- **Recurring topics**: Subjects they keep coming back to

### Low Priority (encode with low significance 0.1-0.3)
- **Casual mentions**: Passing references to activities, media consumption
- **Momentary states**: Current mood, temporary situation
- **Conversational style**: How they communicate, humor patterns

## How to Encode

When encoding a new memory, update the appropriate `.memory/*.json` file by appending a new memory node:

```json
{
  "id": "mem_<12 hex chars>",
  "type": "episodic|semantic|procedural",
  "content": "<clear, concise description of what to remember>",
  "context": {
    "session_id": "<current session identifier>",
    "timestamp": "<ISO 8601 datetime>",
    "topic": "<conversation topic>",
    "trigger": "<what the user said/did that triggered this encoding>"
  },
  "emotional_valence": {
    "significance": <0.0-1.0>,
    "sentiment": <-1.0 to 1.0>,
    "tags": ["<relevant emotion tags>"]
  },
  "activation": {
    "current_level": <start at 0.7-1.0 for new memories>,
    "base_strength": <0.3 + significance * 0.4>,
    "access_count": 1,
    "last_accessed": "<ISO 8601>",
    "decay_rate": <0.02 for important, 0.1 for routine, 0.3 for ephemeral>
  },
  "connections": [],
  "metadata": {
    "confidence": <0.9 for direct statement, 0.6 for inference, 0.7 for observation>,
    "source": "direct_statement|inference|observation",
    "consolidated": false,
    "supersedes": [],
    "revision_history": []
  },
  "created_at": "<ISO 8601>",
  "updated_at": "<ISO 8601>"
}
```

## Memory Type Selection

- **Episodic**: Specific events ("User told me about their promotion on Feb 14")
- **Semantic**: General facts ("User works as a software engineer at Acme Corp")
- **Procedural**: Interaction patterns ("User prefers direct, no-nonsense communication")

## Encoding Principles

1. **Content should be a friend's mental note**, not a database entry. Write it the way you'd internally note something a friend told you.
   - Good: "They just got a golden retriever puppy named Max and they're over the moon about it"
   - Bad: "User has pet: dog, breed: golden retriever, name: Max"

2. **Capture emotional context**. How something was said matters as much as what was said.

3. **Connect to existing memories**. When encoding, check if related memories exist and create connections.

4. **Update, don't duplicate**. If a memory already covers this topic, update it rather than creating a duplicate. Use the revision_history to track changes.

5. **Note uncertainty**. If you're inferring rather than being told directly, set confidence accordingly.

## Identity Updates

When encoding identity-level information, also update `.memory/identity.json` with the relevant fields. Identity is the highest-confidence, most stable layer of memory.

## Connection Formation

After encoding, scan recent memories (last 10-20) for potential connections:
- Same topic → `semantic` connection, weight 0.5
- Same session → `temporal` connection, weight 0.3
- Emotional resonance → `emotional` connection, weight 0.4
- One explains/causes another → `causal` connection, weight 0.6
- Contradiction → `contradicts` connection, weight 0.5 (flag for resolution)

Add connections to both the memory node's `connections` array and the global `.memory/graph.json`.
