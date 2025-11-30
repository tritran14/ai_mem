# Neo4j Graph Database Integration

This document explains how to use Neo4j graph database in the ai-mem project for storing and querying relationship data.

## Overview

Neo4j has been added to the ai-mem project to provide graph database capabilities for:
- **Relationship Mapping**: Store complex relationships between entities
- **Knowledge Graphs**: Build interconnected knowledge structures
- **Pattern Matching**: Find patterns and connections in data
- **Graph Queries**: Use Cypher query language for powerful graph traversals

## Architecture

### Services

The project now includes two databases:

1. **PostgreSQL + pgvector** (Port 5440)
   - Vector embeddings for semantic search
   - Structured data storage
   - Memory facts and metadata

2. **Neo4j** (Ports 7474, 7687)
   - Graph relationships
   - Entity connections
   - Knowledge graph

## Setup Instructions

### 1. Start Neo4j

```bash
# Start all services including Neo4j
docker compose up -d

# Check Neo4j status
docker compose ps neo4j

# View Neo4j logs
docker compose logs -f neo4j
```

### 2. Access Neo4j Browser

Open your browser and go to: **http://localhost:7474**

**Login credentials:**
- URL: `bolt://localhost:7687`
- Username: `neo4j`
- Password: `ai_mem_pass`

### 3. Verify Connection

In Neo4j Browser, run:
```cypher
RETURN "Hello Neo4j!" AS message
```

You should see the message returned successfully.

## Configuration

### Environment Variables

```bash
# .env file
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=ai_mem_pass
NEO4J_DATABASE=neo4j
```

### Docker Compose Settings

The Neo4j service includes:
- **APOC Plugin**: Advanced procedures and functions
- **Memory Settings**: 512MB initial, 2GB max heap
- **Health Checks**: Automatic health monitoring
- **Persistent Volumes**: Data, logs, imports, plugins

## Usage Examples

### Basic Connection

```python
from ai_mem.server.infrastructure.neo4j_connection import Neo4jConnection

# Create connection
neo4j = Neo4jConnection()

# Connect to database
if neo4j.connect():
    print("Connected to Neo4j!")
    
    # Use the connection
    results = neo4j.execute_query("MATCH (n) RETURN count(n) AS count")
    print(f"Total nodes: {results[0]['count']}")
    
    # Close connection
    neo4j.close()
```

### Using Context Manager

```python
from ai_mem.server.infrastructure.neo4j_connection import Neo4jConnection

# Automatic connection management
with Neo4jConnection() as neo4j:
    # Create a node
    neo4j.execute_write(
        "CREATE (u:User {name: $name, email: $email})",
        {"name": "John Doe", "email": "john@example.com"}
    )
    
    # Query nodes
    users = neo4j.execute_query("MATCH (u:User) RETURN u.name AS name, u.email AS email")
    for user in users:
        print(f"User: {user['name']} ({user['email']})")
```

### Creating Relationships

```python
with Neo4jConnection() as neo4j:
    # Create user and their preferences
    query = """
    MERGE (u:User {id: $user_id})
    SET u.name = $name
    
    MERGE (f:Food {name: $food})
    
    CREATE (u)-[:LIKES {confidence: $confidence}]->(f)
    """
    
    neo4j.execute_write(query, {
        "user_id": "user_123",
        "name": "John",
        "food": "Pizza",
        "confidence": 0.95
    })
```

### Graph Queries

```python
with Neo4jConnection() as neo4j:
    # Find all foods a user likes
    query = """
    MATCH (u:User {id: $user_id})-[r:LIKES]->(f:Food)
    RETURN f.name AS food, r.confidence AS confidence
    ORDER BY r.confidence DESC
    """
    
    results = neo4j.execute_query(query, {"user_id": "user_123"})
    for result in results:
        print(f"{result['food']}: {result['confidence']}")
```

### Pattern Matching

```python
with Neo4jConnection() as neo4j:
    # Find users with similar preferences
    query = """
    MATCH (u1:User {id: $user_id})-[:LIKES]->(f:Food)<-[:LIKES]-(u2:User)
    WHERE u1 <> u2
    RETURN u2.name AS similar_user, count(f) AS common_foods
    ORDER BY common_foods DESC
    LIMIT 5
    """
    
    results = neo4j.execute_query(query, {"user_id": "user_123"})
    for result in results:
        print(f"{result['similar_user']}: {result['common_foods']} common foods")
```

## Common Use Cases

### 1. User Preferences Graph

```python
# Store user preferences as a graph
def store_user_preference(user_id: str, category: str, item: str, sentiment: str):
    query = """
    MERGE (u:User {id: $user_id})
    MERGE (i:Item {name: $item, category: $category})
    MERGE (u)-[r:PREFERENCE {sentiment: $sentiment, timestamp: datetime()}]->(i)
    """
    
    with Neo4jConnection() as neo4j:
        neo4j.execute_write(query, {
            "user_id": user_id,
            "category": category,
            "item": item,
            "sentiment": sentiment
        })
```

### 2. Knowledge Graph

```python
# Build a knowledge graph from facts
def create_fact_relationship(subject: str, predicate: str, object: str):
    query = """
    MERGE (s:Entity {name: $subject})
    MERGE (o:Entity {name: $object})
    MERGE (s)-[r:RELATION {type: $predicate, created: datetime()}]->(o)
    """
    
    with Neo4jConnection() as neo4j:
        neo4j.execute_write(query, {
            "subject": subject,
            "predicate": predicate,
            "object": object
        })

# Example: "John works at Google"
create_fact_relationship("John", "WORKS_AT", "Google")
```

### 3. Recommendation System

```python
# Find recommendations based on graph patterns
def get_recommendations(user_id: str, limit: int = 5):
    query = """
    MATCH (u:User {id: $user_id})-[:LIKES]->(i1:Item)
    MATCH (i1)<-[:LIKES]-(other:User)-[:LIKES]->(i2:Item)
    WHERE NOT (u)-[:LIKES]->(i2)
    RETURN i2.name AS recommendation, count(*) AS score
    ORDER BY score DESC
    LIMIT $limit
    """
    
    with Neo4jConnection() as neo4j:
        return neo4j.execute_query(query, {"user_id": user_id, "limit": limit})
```

## Neo4j Browser Queries

### Useful Cypher Queries

**View all nodes:**
```cypher
MATCH (n) RETURN n LIMIT 25
```

**Count nodes by label:**
```cypher
MATCH (n)
RETURN labels(n) AS label, count(*) AS count
ORDER BY count DESC
```

**View all relationships:**
```cypher
MATCH (n)-[r]->(m)
RETURN n, r, m
LIMIT 25
```

**Delete all data (use with caution!):**
```cypher
MATCH (n) DETACH DELETE n
```

**Create indexes for performance:**
```cypher
CREATE INDEX user_id_index FOR (u:User) ON (u.id)
CREATE INDEX item_name_index FOR (i:Item) ON (i.name)
```

## Best Practices

### 1. Use Parameterized Queries

✅ **Good:**
```python
neo4j.execute_query(
    "MATCH (u:User {id: $user_id}) RETURN u",
    {"user_id": user_id}
)
```

❌ **Bad:**
```python
neo4j.execute_query(f"MATCH (u:User {{id: '{user_id}'}}) RETURN u")
```

### 2. Create Indexes

```python
# Create indexes for frequently queried properties
with Neo4jConnection() as neo4j:
    neo4j.execute_write("CREATE INDEX user_id IF NOT EXISTS FOR (u:User) ON (u.id)")
    neo4j.execute_write("CREATE INDEX item_name IF NOT EXISTS FOR (i:Item) ON (i.name)")
```

### 3. Use MERGE Instead of CREATE

```python
# MERGE prevents duplicate nodes
query = "MERGE (u:User {id: $user_id}) SET u.name = $name"

# CREATE would create duplicates
# query = "CREATE (u:User {id: $user_id, name: $name})"
```

### 4. Batch Operations

```python
# Process multiple operations in one transaction
with Neo4jConnection() as neo4j:
    with neo4j.get_session() as session:
        with session.begin_transaction() as tx:
            for item in items:
                tx.run("CREATE (i:Item {name: $name})", {"name": item})
            tx.commit()
```

## Performance Tips

1. **Create Indexes**: Index frequently queried properties
2. **Use LIMIT**: Limit result sets to avoid memory issues
3. **Profile Queries**: Use `PROFILE` or `EXPLAIN` in Neo4j Browser
4. **Batch Writes**: Group multiple writes in transactions
5. **Connection Pooling**: Reuse connections when possible

## Troubleshooting

### Neo4j Not Starting

```bash
# Check logs
docker compose logs neo4j

# Restart Neo4j
docker compose restart neo4j

# Check if port is available
lsof -i :7474
lsof -i :7687
```

### Connection Refused

```python
# Check if Neo4j is running
docker compose ps neo4j

# Verify connection settings
from ai_mem.server.infrastructure.neo4j_connection import Neo4jConnection

neo4j = Neo4jConnection()
if neo4j.connect():
    print("Connected!")
else:
    print("Connection failed - check logs")
```

### Authentication Failed

```bash
# Reset Neo4j password
docker compose down
docker volume rm ai_mem_neo4j_data
docker compose up -d neo4j
```

## Integration with PostgreSQL

### Hybrid Approach

Use both databases for their strengths:

**PostgreSQL + pgvector:**
- Store fact content and embeddings
- Semantic search
- Structured queries

**Neo4j:**
- Store relationships between facts
- Entity connections
- Graph traversals

### Example: Hybrid Query

```python
# 1. Find similar facts using PostgreSQL vector search
similar_facts = vector_search("user likes pizza")

# 2. Build knowledge graph in Neo4j
for fact in similar_facts:
    create_fact_relationship(
        subject=fact.subject,
        predicate=fact.predicate,
        object=fact.object
    )

# 3. Query relationships in Neo4j
recommendations = get_recommendations(user_id)
```

## Resources

- [Neo4j Documentation](https://neo4j.com/docs/)
- [Cypher Query Language](https://neo4j.com/docs/cypher-manual/current/)
- [Neo4j Python Driver](https://neo4j.com/docs/python-manual/current/)
- [APOC Documentation](https://neo4j.com/labs/apoc/)

## Summary

✅ **Neo4j Added** - Graph database for relationships  
✅ **APOC Plugin** - Advanced procedures enabled  
✅ **Connection Manager** - Easy-to-use Python interface  
✅ **Health Checks** - Automatic monitoring  
✅ **Persistent Storage** - Data survives restarts  
✅ **Browser Access** - Visual query interface at localhost:7474  

Start building your knowledge graph! 🚀
