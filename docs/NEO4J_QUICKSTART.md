# Neo4j Quick Start

## ✅ Neo4j is Now Running!

Neo4j graph database has been successfully added to your ai-mem project.

## 🚀 Quick Access

### Neo4j Browser (Web UI)
Open your browser: **http://localhost:7474**

**Login:**
- Connect URL: `bolt://localhost:7687`
- Username: `neo4j`
- Password: `ai_mem_pass`

### Ports
- **7474**: HTTP (Neo4j Browser)
- **7687**: Bolt Protocol (Driver connections)

## 📝 Test Your Connection

### In Neo4j Browser

Run this query:
```cypher
RETURN "Hello from Neo4j!" AS message
```

### In Python

```python
from ai_mem.server.infrastructure.neo4j_connection import Neo4jConnection

# Test connection
with Neo4j Connection() as neo4j:
    result = neo4j.execute_query("RETURN 'Connected!' AS status")
    print(result[0]['status'])  # Should print: Connected!
```

## 🎯 Quick Examples

### Create a User Node

```cypher
CREATE (u:User {
  id: "user_123",
  name: "John Doe",
  email: "john@example.com"
})
RETURN u
```

### Create a Preference Relationship

```cypher
MATCH (u:User {id: "user_123"})
MERGE (f:Food {name: "Pizza"})
CREATE (u)-[:LIKES {confidence: 0.95}]->(f)
RETURN u, f
```

### Query User Preferences

```cypher
MATCH (u:User {id: "user_123"})-[r:LIKES]->(f:Food)
RETURN u.name AS user, f.name AS food, r.confidence AS confidence
```

## 📊 What's Included

✅ **Neo4j 5.15 Community Edition**  
✅ **APOC Plugin** - Advanced procedures  
✅ **Persistent Storage** - Data survives restarts  
✅ **Health Checks** - Automatic monitoring  
✅ **Python Driver** - `neo4j` package installed  
✅ **Connection Manager** - Ready-to-use Python class  

## 🔧 Docker Commands

```bash
# Check Neo4j status
docker compose ps neo4j

# View logs
docker compose logs -f neo4j

# Restart Neo4j
docker compose restart neo4j

# Stop Neo4j
docker compose stop neo4j

# Start Neo4j
docker compose start neo4j
```

## 📚 Documentation

- **Full Guide**: `docs/NEO4J_SETUP.md`
- **Connection Module**: `src/ai_mem/server/infrastructure/neo4j_connection.py`

## 🎨 Use Cases

### 1. Knowledge Graph
Store facts as interconnected nodes and relationships.

### 2. User Preferences
Map user likes/dislikes as a graph for better recommendations.

### 3. Entity Relationships
Track how different entities (people, places, things) relate to each other.

### 4. Pattern Matching
Find complex patterns in your data using Cypher queries.

## 🚦 Next Steps

1. **Open Neo4j Browser**: http://localhost:7474
2. **Run test queries** to verify everything works
3. **Read the full guide**: `docs/NEO4J_SETUP.md`
4. **Start building your graph!**

---

**Happy Graphing! 🎉**
