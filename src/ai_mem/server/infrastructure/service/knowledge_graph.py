#! /usr/bin/python
#
# Copyright (C) 2025 Paradox
#
# Release: 2.5.5
# @link olivia.paradox.ai
#

__author__ = "tri.tran"
__date__ = "$Nov 23, 2025$"

import logging
from typing import List, Dict, Optional
from datetime import datetime

from ai_mem.server.application.dto.memory import StructuredFact
from ai_mem.server.infrastructure.neo4j_connection import Neo4jConnection

logger = logging.getLogger(__name__)


class KnowledgeGraphService:
    """
    Service for managing knowledge graph in Neo4j.
    
    Stores structured facts as nodes and relationships, enabling
    graph-based queries and pattern matching.
    """
    
    def __init__(self, neo4j_connection: Optional[Neo4jConnection] = None):
        """
        Initialize Knowledge Graph Service.
        
        Args:
            neo4j_connection: Neo4j connection instance (optional)
        """
        self.neo4j = neo4j_connection or Neo4jConnection()
        self._connected = False
    
    def connect(self) -> bool:
        """
        Connect to Neo4j database.
        
        Returns:
            True if connected successfully, False otherwise
        """
        self._connected = self.neo4j.connect()
        if self._connected:
            self._initialize_constraints()
        return self._connected
    
    def close(self):
        """Close Neo4j connection."""
        self.neo4j.close()
        self._connected = False
    
    def is_connected(self) -> bool:
        """Check if connected to Neo4j."""
        return self._connected
    
    def _initialize_constraints(self):
        """Create indexes and constraints for better performance."""
        if not self.is_connected():
            return
        
        try:
            # Create indexes for User nodes
            self.neo4j.execute_write(
                "CREATE INDEX user_id_index IF NOT EXISTS FOR (u:User) ON (u.id)"
            )
            
            # Create indexes for Fact nodes
            self.neo4j.execute_write(
                "CREATE INDEX fact_id_index IF NOT EXISTS FOR (f:Fact) ON (f.id)"
            )
            self.neo4j.execute_write(
                "CREATE INDEX fact_category_index IF NOT EXISTS FOR (f:Fact) ON (f.category)"
            )
            
            # Create indexes for Entity nodes
            self.neo4j.execute_write(
                "CREATE INDEX entity_name_index IF NOT EXISTS FOR (e:Entity) ON (e.name)"
            )
            
            logger.info("Neo4j indexes initialized successfully")
        except Exception as e:
            logger.warning(f"Failed to create Neo4j indexes: {e}")
    
    def store_fact(
        self,
        user_id: str,
        fact: StructuredFact,
        fact_id: str,
        original_message: Optional[str] = None
    ) -> bool:
        """
        Store a structured fact in the knowledge graph.
        
        Creates:
        - User node (if not exists)
        - Fact node with all metadata
        - Entity nodes from tags
        - Relationships between User, Fact, and Entities
        
        Args:
            user_id: User identifier
            fact: Structured fact to store
            fact_id: Unique fact identifier
            original_message: Original user message (optional)
        
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            logger.debug("Neo4j not connected, skipping graph storage")
            return False
        
        try:
            query = """
            // Create or merge User node
            MERGE (u:User {id: $user_id})
            ON CREATE SET u.created_at = datetime()
            
            // Create Fact node
            CREATE (f:Fact {
                id: $fact_id,
                content: $content,
                category: $category,
                confidence: $confidence,
                created_at: datetime(),
                original_message: $original_message
            })
            
            // Create relationship from User to Fact
            CREATE (u)-[:HAS_FACT {created_at: datetime()}]->(f)
            
            // Create Entity nodes from tags and link to Fact
            WITH f
            UNWIND $tags AS tag
            MERGE (e:Entity {name: tag, type: $category})
            ON CREATE SET e.created_at = datetime()
            CREATE (f)-[:RELATES_TO {confidence: $confidence}]->(e)
            
            RETURN f.id AS fact_id
            """
            
            result = self.neo4j.execute_query(query, {
                "user_id": user_id,
                "fact_id": fact_id,
                "content": fact.content,
                "category": fact.category,
                "tags": fact.tags,
                "confidence": fact.confidence,
                "original_message": original_message or ""
            })
            
            if result:
                logger.debug(f"Stored fact in graph: {fact_id}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Failed to store fact in Neo4j: {e}")
            return False
    
    def get_user_facts(
        self,
        user_id: str,
        category: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict]:
        """
        Get facts for a user, optionally filtered by category.
        
        Args:
            user_id: User identifier
            category: Optional category filter
            limit: Maximum number of facts to return
        
        Returns:
            List of fact dictionaries
        """
        if not self.is_connected():
            return []
        
        if category:
            query = """
            MATCH (u:User {id: $user_id})-[:HAS_FACT]->(f:Fact {category: $category})
            RETURN f.id AS id, f.content AS content, f.category AS category,
                   f.confidence AS confidence, f.created_at AS created_at
            ORDER BY f.created_at DESC
            LIMIT $limit
            """
            params = {"user_id": user_id, "category": category, "limit": limit}
        else:
            query = """
            MATCH (u:User {id: $user_id})-[:HAS_FACT]->(f:Fact)
            RETURN f.id AS id, f.content AS content, f.category AS category,
                   f.confidence AS confidence, f.created_at AS created_at
            ORDER BY f.created_at DESC
            LIMIT $limit
            """
            params = {"user_id": user_id, "limit": limit}
        
        return self.neo4j.execute_query(query, params)
    
    def find_related_entities(
        self,
        user_id: str,
        entity_name: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        Find facts related to a specific entity.
        
        Args:
            user_id: User identifier
            entity_name: Entity name to search for
            limit: Maximum number of results
        
        Returns:
            List of related facts
        """
        if not self.is_connected():
            return []
        
        query = """
        MATCH (u:User {id: $user_id})-[:HAS_FACT]->(f:Fact)-[:RELATES_TO]->(e:Entity)
        WHERE toLower(e.name) CONTAINS toLower($entity_name)
        RETURN f.id AS id, f.content AS content, f.category AS category,
               f.confidence AS confidence, e.name AS entity
        ORDER BY f.confidence DESC
        LIMIT $limit
        """
        
        return self.neo4j.execute_query(query, {
            "user_id": user_id,
            "entity_name": entity_name,
            "limit": limit
        })
    
    def get_category_summary(self, user_id: str) -> List[Dict]:
        """
        Get summary of facts by category for a user.
        
        Args:
            user_id: User identifier
        
        Returns:
            List of category summaries with counts
        """
        if not self.is_connected():
            return []
        
        query = """
        MATCH (u:User {id: $user_id})-[:HAS_FACT]->(f:Fact)
        RETURN f.category AS category, count(f) AS count
        ORDER BY count DESC
        """
        
        return self.neo4j.execute_query(query, {"user_id": user_id})
    
    def find_similar_users(
        self,
        user_id: str,
        min_common_entities: int = 3,
        limit: int = 5
    ) -> List[Dict]:
        """
        Find users with similar interests based on shared entities.
        
        Args:
            user_id: User identifier
            min_common_entities: Minimum number of shared entities
            limit: Maximum number of users to return
        
        Returns:
            List of similar users with similarity scores
        """
        if not self.is_connected():
            return []
        
        query = """
        MATCH (u1:User {id: $user_id})-[:HAS_FACT]->(:Fact)-[:RELATES_TO]->(e:Entity)
        <-[:RELATES_TO]-(:Fact)<-[:HAS_FACT]-(u2:User)
        WHERE u1 <> u2
        WITH u2, count(DISTINCT e) AS common_entities
        WHERE common_entities >= $min_common
        RETURN u2.id AS user_id, common_entities
        ORDER BY common_entities DESC
        LIMIT $limit
        """
        
        return self.neo4j.execute_query(query, {
            "user_id": user_id,
            "min_common": min_common_entities,
            "limit": limit
        })
    
    def get_entity_network(
        self,
        user_id: str,
        category: Optional[str] = None
    ) -> Dict:
        """
        Get the entity network for visualization.
        
        Args:
            user_id: User identifier
            category: Optional category filter
        
        Returns:
            Dictionary with nodes and relationships
        """
        if not self.is_connected():
            return {"nodes": [], "relationships": []}
        
        if category:
            query = """
            MATCH (u:User {id: $user_id})-[:HAS_FACT]->(f:Fact {category: $category})-[r:RELATES_TO]->(e:Entity)
            RETURN collect(DISTINCT {id: f.id, label: f.content, type: 'fact'}) AS facts,
                   collect(DISTINCT {id: e.name, label: e.name, type: 'entity'}) AS entities,
                   collect({source: f.id, target: e.name, confidence: r.confidence}) AS relationships
            """
            params = {"user_id": user_id, "category": category}
        else:
            query = """
            MATCH (u:User {id: $user_id})-[:HAS_FACT]->(f:Fact)-[r:RELATES_TO]->(e:Entity)
            RETURN collect(DISTINCT {id: f.id, label: f.content, type: 'fact'}) AS facts,
                   collect(DISTINCT {id: e.name, label: e.name, type: 'entity'}) AS entities,
                   collect({source: f.id, target: e.name, confidence: r.confidence}) AS relationships
            """
            params = {"user_id": user_id}
        
        result = self.neo4j.execute_query(query, params)
        
        if result:
            return {
                "nodes": result[0].get("facts", []) + result[0].get("entities", []),
                "relationships": result[0].get("relationships", [])
            }
        
        return {"nodes": [], "relationships": []}
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
