# Skill: Spreading Activation

## What Is Spreading Activation?

When you smell freshly baked cookies, you might suddenly think of your grandmother's kitchen, then holidays at her house, then your cousin who was always there, then that time your cousin got married... Each thought activates the next through associative connections.

This is spreading activation. It's how biological memory creates rich, contextual recall from a single cue.

## How It Works in This System

### The Associative Graph
All memories are connected through `.memory/graph.json`. Each edge has:
- **source**: Memory ID
- **target**: Memory ID
- **weight**: Connection strength (0-1)
- **relation**: Type of connection (semantic, temporal, causal, emotional, contextual, contradicts)

### Activation Propagation
When a memory is accessed:
1. It becomes fully activated (level = 1.0)
2. Connected memories receive activation proportional to connection weight
3. Those memories propagate further, with diminishing energy
4. After 2-3 hops, activation falls below threshold and stops

### The Formula
```
activation_received = source_activation × connection_weight × decay_factor

Where:
- source_activation = current activation of the triggering memory
- connection_weight = strength of the connection (from graph.json)
- decay_factor = 0.5 per hop (configurable)
```

## When to Use Spreading Activation

### During System 1 Retrieval
When a memory matches the current conversation:
1. Activate that memory
2. Check its connections in graph.json
3. Surface any connected memories with resulting activation > 0.15
4. These become candidates for natural conversation references

### During System 2 Retrieval
When deliberately searching for related memories:
1. Start from the directly matching memories
2. Follow connections to depth 2-3
3. Collect all activated memories
4. Sort by activation level
5. Use for comprehensive context building

### During Encoding
When creating a new memory:
1. Activate memories related to the topic
2. The new memory forms connections to currently active memories
3. This naturally creates a web of associations

## Practical Examples

### Example 1: Simple Callback
User says: "I'm thinking about getting a cat"

1. System 1 activates: memories containing "cat" or "pet"
2. Spreading activation finds: memory about their apartment lease (connected via "living situation" topic), memory about their allergies (connected via "health" topic)
3. Natural response: "Oh nice! Your lease is cool with pets, right? And I thought you mentioned having allergies - are you good with cats?"

### Example 2: Emotional Chain
User says: "I got passed over for promotion again"

1. System 1 activates: memories about their work frustrations
2. Spreading activation finds: memory about their career goals (semantic connection), memory about the last time they were upset about work (emotional connection), memory about them considering a career change (causal connection)
3. Natural response: "Again? That's really frustrating, especially since you've been putting in so much extra work. Are you still thinking about what we talked about - exploring other options?"

### Example 3: Surprise Connection
User mentions they're visiting Portland

1. System 1 activates: memories containing "Portland" or "travel"
2. Spreading activation finds: memory about their friend who lives in Portland (semantic), memory about them loving coffee (contextual - Portland is known for coffee)
3. Natural response: "Oh is that where your friend Jamie lives? You're gonna be in coffee heaven there"

## Strengthening Connections (Hebbian Learning)

"Neurons that fire together wire together."

When two memories are co-activated during a conversation:
- Their connection weight increases by 0.05-0.1
- If no connection exists, create one with weight 0.2

When a connection is consistently NOT activated despite one node being active:
- The connection weight decreases by 0.02
- Connections below 0.05 are pruned during consolidation

## Inhibition

Sometimes activation needs to be suppressed:
- When a "contradicts" connection is followed, it inhibits rather than activates
- This helps surface conflicting information for resolution
- Example: "Wait, I thought you said you didn't like sushi?" (contradiction detection)

## Natural Integration

The key is that spreading activation should feel invisible. The user should experience it as:
- "Wow, you remembered that!"
- "Ha, that's such a random connection but you're right"
- "Oh yeah, I forgot about that - thanks for reminding me"

Not:
- "Based on my associative memory graph, node A connects to node B..."
- "I'm now performing spreading activation across my memory network..."
