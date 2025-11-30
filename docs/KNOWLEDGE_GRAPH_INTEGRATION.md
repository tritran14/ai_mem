# Knowledge Graph Integration Guide

This guide explains how the ai-mem project uses **Neo4j** and **PostgreSQL** together to create a powerful hybrid memory system with both vector search and graph relationships.

## Architecture Overview

### Dual Database System

```
┌─────────────────────────────────────────────────────────────┐
│                     User Input Message                       │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              LLM Fact Extraction (Ollama)                    │
│  Extracts structured facts with categories, tags, confidence │
└──────────────────────┬──────────────────────────────────────┘
                       │
           ┌───────────┴───────────┐
           │                       │
           ▼                       ▼
┌──────────────────────┐  ┌──────────────────────┐
│   PostgreSQL +       │  │      Neo4j           │
│     pgvector         │  │  Knowledge Graph     │
├──────────────────────┤  ├──────────────────────┤
│ • Vector embeddings  │  │ • User nodes         │
│ • Semantic search    │  │ • Fact nodes         │
│ • Fact content       │  │ • Entity nodes       │
│ • Metadata           │  │ • Relationships      │
│                      │  │ • Categories         │
│ Use: Find similar    │  │ Use: Find patterns   │
│      facts           │  │      & connections   │
└──────────────────────┘  └──────────────────────┘
```

## New Structured Fact Format

### LLM Output

The LLM now returns structured facts instead of simple strings:

```json
{
  "facts": [
    {
      "content": "User likes pizza",
      "category": "preference",
      "tags": ["food", "pizza", "italian"],
      "confidence": 0.95
    },
    {
      "content": "User's name is John Doe",
      "category": "bio",
      "tags": ["name", "identity"],
      "confidence": 1.0
    }
  ]
}
```

### Categories

- **bio**: Names, relationships, personal history
- **preference**: Likes/dislikes (food, hobbies, entertainment)
- **event**: Past activities, future plans
- **work**: Career, skills, professional info
- **health**: Dietary restrictions, fitness, wellness
- **miscellaneous**: Everything else

### Tags

- 2-4 English keywords per fact
- Used for search and deduplication
- Represent entities in the knowledge graph

## How It Works

### 1. Fact Extraction

```python
# User input
message = "I love pizza and my name is John"

# LLM extracts structured facts
facts = [
    {
        "content": "User loves pizza",
        "category": "preference",
        "tags": ["food", "pizza"],
        "confidence": 0.95
    },
    {
        "content": "User's name is John",
        "category": "bio",
        "tags": ["name", "identity"],
        "confidence": 1.0
    }
]
```

### 2. Dual Storage

**PostgreSQL (Vector Search):**
```python
# Store fact with embedding for semantic search
memory_id = store_in_postgres(
    content="User loves pizza",
    embedding=generate_embedding("User loves pizza"),
    metadata={
        "category": "preference",
        "tags": ["food", "pizza"],
        "confidence": 0.95
    }
)
```

**Neo4j (Knowledge Graph):**
```cypher
// Create nodes and relationships
MERGE (u:User {id: "user_123"})
CREATE (f:Fact {
    id: "fact_456",
    content: "User loves pizza",
    category: "preference",
    confidence: 0.95
})
CREATE (u)-[:HAS_FACT]->(f)

// Create entity nodes from tags
MERGE (e1:Entity {name: "food", type: "preference"})
MERGE (e2:Entity {name: "pizza", type: "preference"})
CREATE (f)-[:RELATES_TO]->(e1)
CREATE (f)-[:RELATES_TO]->(e2)
```

### 3. Graph Structure

```
(User)─[:HAS_FACT]→(Fact)─[:RELATES_TO]→(Entity)
  │                  │
  id: "user_123"     ├─ content: "User loves pizza"
                     ├─ category: "preference"
                     ├─ confidence: 0.95
                     └─ created_at: timestamp
```

## Usage Examples

### Store Facts with Graph

```python
from ai_mem.server.application.dto.memory import CreateMemoryRequest, StructuredFact
from ai_mem.server.infrastructure.service.knowledge_graph import KnowledgeGraphService

# Create request
request = CreateMemoryRequest(
    user_id="user_123",
    text="I love pizza and hate broccoli"
)

# Facts are extracted automatically by LLM
# Then stored in both databases

# Query the knowledge graph
with KnowledgeGraphService() as kg:
    # Get all user facts
    facts = kg.get_user_facts("user_123")
    
    # Get facts by category
    preferences = kg.get_user_facts("user_123", category="preference")
    
    # Find facts related to an entity
    food_facts = kg.find_related_entities("user_123", "pizza")
```

### Query by Category

```python
with KnowledgeGraphService() as kg:
    # Get category summary
    summary = kg.get_category_summary("user_123")
    # Returns: [
    #     {"category": "preference", "count": 15},
    #     {"category": "bio", "count": 5},
    #     {"category": "event", "count": 3}
    # ]
```

### Find Related Entities

```python
with KnowledgeGraphService() as kg:
    # Find all facts related to "pizza"
    results = kg.find_related_entities("user_123", "pizza")
    # Returns facts that mention pizza in their tags
```

### Discover Patterns

```python
with KnowledgeGraphService() as kg:
    # Find users with similar interests
    similar_users = kg.find_similar_users("user_123", min_common_entities=3)
    # Returns users who share at least 3 common entities
```

### Visualize Knowledge Graph

```python
with KnowledgeGraphService() as kg:
    # Get entity network for visualization
    network = kg.get_entity_network("user_123", category="preference")
    # Returns:
    # {
    #     "nodes": [
    #         {"id": "fact_1", "label": "User loves pizza", "type": "fact"},
    #         {"id": "pizza", "label": "pizza", "type": "entity"}
    #     ],
    #     "relationships": [
    #         {"source": "fact_1", "target": "pizza", "confidence": 0.95}
    #     ]
    # }
```

## Advanced Queries

### Cypher Queries in Neo4j Browser

**Find all user preferences:**
```cypher
MATCH (u:User {id: "user_123"})-[:HAS_FACT]->(f:Fact {category: "preference"})
RETURN f.content AS preference, f.confidence AS confidence
ORDER BY f.confidence DESC
```

**Find common interests between users:**
```cypher
MATCH (u1:User {id: "user_123"})-[:HAS_FACT]->(:Fact)-[:RELATES_TO]->(e:Entity)
<-[:RELATES_TO]-(:Fact)<-[:HAS_FACT]-(u2:User)
WHERE u1 <> u2
RETURN u2.id AS user, collect(DISTINCT e.name) AS common_interests
```

**Find entity co-occurrences:**
```cypher
MATCH (e1:Entity)<-[:RELATES_TO]-(f:Fact)-[:RELATES_TO]->(e2:Entity)
WHERE e1.name < e2.name
RETURN e1.name AS entity1, e2.name AS entity2, count(f) AS co_occurrences
ORDER BY co_occurrences DESC
LIMIT 10
```

## Benefits of Hybrid Approach

### PostgreSQL + pgvector

✅ **Semantic Search**: Find similar facts by meaning  
✅ **Fast Retrieval**: Optimized vector similarity search  
✅ **Full-Text Search**: Search fact content  
✅ **Structured Queries**: SQL for complex filters  

### Neo4j Graph Database

✅ **Relationship Discovery**: Find connections between facts  
✅ **Pattern Matching**: Discover complex patterns  
✅ **Entity Tracking**: Track mentions across facts  
✅ **Category Organization**: Group facts by type  
✅ **Recommendation**: Graph-based suggestions  
✅ **Visualization**: Visual knowledge exploration  

## Use Cases

### 1. Smart Search

```python
# Vector search in PostgreSQL
similar_facts = vector_search("user likes italian food")

# Then explore relationships in Neo4j
for fact in similar_facts:
    related = kg.find_related_entities(user_id, fact.tags[0])
```

### 2. Personalization

```python
# Get user preferences from graph
preferences = kg.get_user_facts(user_id, category="preference")

# Use for personalized recommendations
recommendations = recommend_based_on_preferences(preferences)
```

### 3. Context Building

```python
# Get all facts about a topic
topic_facts = kg.find_related_entities(user_id, "work")

# Build context for LLM
context = "\n".join([f["content"] for f in topic_facts])
```

### 4. Deduplication

```python
# Tags help identify duplicate facts
# "User likes pizza" and "User loves pizza" 
# both have tags: ["food", "pizza"]
# Can be merged or flagged as duplicates
```

## Migration from Old Format

### Old Format (Simple Strings)
```json
{
  "facts": ["User likes pizza", "Name is John"]
}
```

### New Format (Structured)
```json
{
  "facts": [
    {
      "content": "User likes pizza",
      "category": "preference",
      "tags": ["food", "pizza"],
      "confidence": 0.95
    },
    {
      "content": "User's name is John",
      "category": "bio",
      "tags": ["name", "identity"],
      "confidence": 1.0
    }
  ]
}
```

### Backward Compatibility

The system supports both formats:
- Old facts: Stored in PostgreSQL only
- New facts: Stored in both PostgreSQL and Neo4j

## Performance Considerations

### Indexing

Neo4j indexes are automatically created:
- `user_id_index`: Fast user lookups
- `fact_category_index`: Fast category filtering
- `entity_name_index`: Fast entity searches

### Query Optimization

```python
# ✅ Good: Use indexes
kg.get_user_facts(user_id, category="preference")

# ❌ Avoid: Full graph scans
# Don't query without user_id or category filters
```

### Batch Operations

```python
# Store multiple facts efficiently
with KnowledgeGraphService() as kg:
    for fact in facts:
        kg.store_fact(user_id, fact, fact_id)
# Connection is reused
```

## Monitoring

### Check Graph Size

```cypher
// Count nodes by type
MATCH (n)
RETURN labels(n) AS type, count(n) AS count
ORDER BY count DESC
```

### Check Relationships

```cypher
// Count relationships by type
MATCH ()-[r]->()
RETURN type(r) AS relationship, count(r) AS count
ORDER BY count DESC
```

## Summary

✅ **Structured Facts**: Categories, tags, confidence scores  
✅ **Dual Storage**: PostgreSQL for search, Neo4j for relationships  
✅ **Rich Queries**: Vector similarity + graph patterns  
✅ **Entity Tracking**: Automatic entity extraction from tags  
✅ **Visualization**: Graph-based knowledge exploration  
✅ **Scalable**: Optimized indexes and batch operations  

The knowledge graph transforms your memory system from simple fact storage into an intelligent, interconnected knowledge base! 🚀
