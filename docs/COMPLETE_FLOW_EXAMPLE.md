# Knowledge Graph Integration - Complete Flow Example

This document demonstrates the complete flow of fact extraction and storage with the new knowledge graph integration.

## Complete Flow

```
User Input
    ↓
LLM Extraction (Structured Facts)
    ↓
    ├─→ PostgreSQL + pgvector (Vector Search)
    └─→ Neo4j (Knowledge Graph)
```

## Example Usage

### 1. Simple Fact Extraction

```python
from ai_mem.server.application.dto.memory import CreateMemoryRequest

# Create request
request = CreateMemoryRequest(
    user_id="user_123",
    text="I love pizza and my name is John Doe. I work as a software engineer."
)

# Process through use case (automatically extracts and stores)
result = memory_use_case.add(request)

# Result:
# {
#     "success": True,
#     "message": "Created 3 memories",
#     "facts_count": 3,
#     "created_count": 3,
#     "failed_count": 0,
#     "graph_stored_count": 3,
#     "memories": [
#         {
#             "id": "uuid-1",
#             "content": "User loves pizza",
#             "category": "preference",
#             "tags": ["food", "pizza"],
#             "confidence": 0.95,
#             "stored_in_graph": True
#         },
#         {
#             "id": "uuid-2",
#             "content": "User's name is John Doe",
#             "category": "bio",
#             "tags": ["name", "identity"],
#             "confidence": 1.0,
#             "stored_in_graph": True
#         },
#         {
#             "id": "uuid-3",
#             "content": "User works as a software engineer",
#             "category": "work",
#             "tags": ["job", "software", "engineer"],
#             "confidence": 0.9,
#             "stored_in_graph": True
#         }
#     ]
# }
```

### 2. What Gets Stored

#### PostgreSQL (Vector Search)
```sql
-- Memory table with embeddings
id: "uuid-1"
vector: [0.123, 0.456, ...] -- embedding of "User loves pizza"
metadata: {
    "user_id": "user_123",
    "fact": "User loves pizza",
    "category": "preference",
    "tags": ["food", "pizza"],
    "confidence": 0.95,
    "created_at": "2025-11-23T12:00:00"
}
```

#### Neo4j (Knowledge Graph)
```cypher
// User node
(u:User {id: "user_123"})

// Fact nodes
(f1:Fact {
    id: "uuid-1",
    content: "User loves pizza",
    category: "preference",
    confidence: 0.95
})

(f2:Fact {
    id: "uuid-2",
    content: "User's name is John Doe",
    category: "bio",
    confidence: 1.0
})

(f3:Fact {
    id: "uuid-3",
    content: "User works as a software engineer",
    category: "work",
    confidence: 0.9
})

// Entity nodes from tags
(e1:Entity {name: "food", type: "preference"})
(e2:Entity {name: "pizza", type: "preference"})
(e3:Entity {name: "name", type: "bio"})
(e4:Entity {name: "identity", type: "bio"})
(e5:Entity {name: "job", type: "work"})
(e6:Entity {name: "software", type: "work"})
(e7:Entity {name: "engineer", type: "work"})

// Relationships
(u)-[:HAS_FACT]->(f1)
(u)-[:HAS_FACT]->(f2)
(u)-[:HAS_FACT]->(f3)
(f1)-[:RELATES_TO]->(e1)
(f1)-[:RELATES_TO]->(e2)
(f2)-[:RELATES_TO]->(e3)
(f2)-[:RELATES_TO]->(e4)
(f3)-[:RELATES_TO]->(e5)
(f3)-[:RELATES_TO]->(e6)
(f3)-[:RELATES_TO]->(e7)
```

### 3. Query Examples

#### Get All User Facts
```python
from ai_mem.server.infrastructure.service.knowledge_graph import KnowledgeGraphService

with KnowledgeGraphService() as kg:
    facts = kg.get_user_facts("user_123")
    # Returns all facts for the user
```

#### Get Facts by Category
```python
with KnowledgeGraphService() as kg:
    # Get all preferences
    preferences = kg.get_user_facts("user_123", category="preference")
    
    # Get bio information
    bio = kg.get_user_facts("user_123", category="bio")
    
    # Get work-related facts
    work = kg.get_user_facts("user_123", category="work")
```

#### Find Facts by Entity
```python
with KnowledgeGraphService() as kg:
    # Find all facts related to "pizza"
    pizza_facts = kg.find_related_entities("user_123", "pizza")
    
    # Find all facts related to "software"
    software_facts = kg.find_related_entities("user_123", "software")
```

#### Get Category Summary
```python
with KnowledgeGraphService() as kg:
    summary = kg.get_category_summary("user_123")
    # Returns:
    # [
    #     {"category": "preference", "count": 15},
    #     {"category": "bio", "count": 5},
    #     {"category": "work", "count": 8},
    #     {"category": "event", "count": 3}
    # ]
```

## Response Format

### Success Response
```json
{
    "success": true,
    "message": "Created 3 memories",
    "facts_count": 3,
    "created_count": 3,
    "failed_count": 0,
    "graph_stored_count": 3,
    "memories": [
        {
            "id": "uuid-1",
            "content": "User loves pizza",
            "category": "preference",
            "tags": ["food", "pizza"],
            "confidence": 0.95,
            "stored_in_graph": true
        }
    ],
    "failures": null
}
```

### Partial Success (Some Facts Failed)
```json
{
    "success": true,
    "message": "Created 2 memories",
    "facts_count": 3,
    "created_count": 2,
    "failed_count": 1,
    "graph_stored_count": 2,
    "memories": [...],
    "failures": [
        {
            "fact": "Invalid fact",
            "error": "Validation error"
        }
    ]
}
```

### No Facts Extracted
```json
{
    "success": false,
    "message": "No facts extracted",
    "facts_count": 0
}
```

## Logging Output

```
INFO - Processing 3 structured facts for user user_123
DEBUG - Processing fact 1/3: User loves pizza (category: preference, confidence: 0.95)
DEBUG - ✓ Stored fact 1/3: uuid-1 (graph: yes)
DEBUG - Processing fact 2/3: User's name is John Doe (category: bio, confidence: 1.0)
DEBUG - ✓ Stored fact 2/3: uuid-2 (graph: yes)
DEBUG - Processing fact 3/3: User works as a software engineer (category: work, confidence: 0.9)
DEBUG - ✓ Stored fact 3/3: uuid-3 (graph: yes)
INFO - Memory creation complete: 3 succeeded, 0 failed, 3 stored in knowledge graph
```

## Error Handling

### Neo4j Not Available
```
INFO - Knowledge graph not available - facts will only be stored in PostgreSQL
```

Facts are still stored in PostgreSQL for vector search, but graph relationships are not created.

### Individual Fact Failure
```
ERROR - Failed to store fact 2/3: Invalid content
```

Other facts continue to be processed. Failed facts are included in the response.

## Testing the Flow

### 1. Test with API

```bash
curl -X POST http://localhost:8000/api/v1/ai-mem/ \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_123",
    "text": "I love pizza and my name is John"
  }'
```

### 2. Check PostgreSQL

```sql
SELECT * FROM memories WHERE metadata->>'user_id' = 'user_123';
```

### 3. Check Neo4j

Open Neo4j Browser at http://localhost:7474 and run:

```cypher
MATCH (u:User {id: "user_123"})-[:HAS_FACT]->(f:Fact)
RETURN u, f
LIMIT 25
```

### 4. Visualize Graph

```cypher
MATCH (u:User {id: "user_123"})-[:HAS_FACT]->(f:Fact)-[:RELATES_TO]->(e:Entity)
RETURN u, f, e
```

## Benefits

✅ **Dual Storage**: Vector search + graph relationships  
✅ **Rich Metadata**: Categories, tags, confidence scores  
✅ **Automatic Extraction**: LLM extracts structured facts  
✅ **Graceful Degradation**: Works even if Neo4j is unavailable  
✅ **Detailed Logging**: Track every step of the process  
✅ **Error Recovery**: Individual fact failures don't stop the process  

## Next Steps

1. **Test the integration** with real user messages
2. **Explore the graph** in Neo4j Browser
3. **Build custom queries** for your specific use cases
4. **Visualize relationships** between facts and entities
5. **Implement recommendations** based on graph patterns

The complete flow is now ready to use! 🚀
