#! /usr/bin/python
#
# Copyright (C) 2025 Paradox
#
# Release: 2.5.5
# @link olivia.paradox.ai
#

__author__ = "tri.tran"
__date__ = "$Nov 23, 2025$"

import os
import logging
from typing import Optional
from neo4j import GraphDatabase, Driver, Session
from neo4j.exceptions import ServiceUnavailable, AuthError

logger = logging.getLogger(__name__)


class Neo4jConnection:
    """
    Neo4j database connection manager.
    
    Handles connection lifecycle, session management, and query execution
    for the Neo4j graph database.
    """
    
    def __init__(
        self,
        uri: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        database: Optional[str] = None
    ):
        """
        Initialize Neo4j connection.
        
        Args:
            uri: Neo4j connection URI (default: from NEO4J_URI env var)
            user: Neo4j username (default: from NEO4J_USER env var)
            password: Neo4j password (default: from NEO4J_PASSWORD env var)
            database: Neo4j database name (default: from NEO4J_DATABASE env var)
        """
        self.uri = uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = user or os.getenv("NEO4J_USER", "neo4j")
        self.password = password or os.getenv("NEO4J_PASSWORD", "ai_mem_pass")
        self.database = database or os.getenv("NEO4J_DATABASE", "neo4j")
        
        self._driver: Optional[Driver] = None
        self._connected = False
    
    def connect(self) -> bool:
        """
        Establish connection to Neo4j database.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            self._driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password)
            )
            
            # Verify connectivity
            self._driver.verify_connectivity()
            self._connected = True
            
            logger.info(f"Successfully connected to Neo4j at {self.uri}")
            return True
            
        except ServiceUnavailable as e:
            logger.warning(f"Neo4j server is not available at {self.uri}: {e}")
            self._connected = False
            return False
            
        except AuthError as e:
            logger.error(f"Neo4j authentication failed: {e}")
            self._connected = False
            return False
            
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            self._connected = False
            return False
    
    def close(self):
        """Close the Neo4j driver connection."""
        if self._driver:
            self._driver.close()
            self._connected = False
            logger.info("Neo4j connection closed")
    
    def is_connected(self) -> bool:
        """Check if connected to Neo4j."""
        return self._connected and self._driver is not None
    
    def get_session(self) -> Optional[Session]:
        """
        Get a Neo4j session.
        
        Returns:
            Neo4j session if connected, None otherwise
        """
        if not self.is_connected():
            logger.warning("Not connected to Neo4j. Call connect() first.")
            return None
        
        return self._driver.session(database=self.database)
    
    def execute_query(self, query: str, parameters: Optional[dict] = None) -> list:
        """
        Execute a Cypher query and return results.
        
        Args:
            query: Cypher query string
            parameters: Query parameters (default: None)
        
        Returns:
            List of result records
        """
        if not self.is_connected():
            logger.warning("Not connected to Neo4j. Returning empty results.")
            return []
        
        parameters = parameters or {}
        
        try:
            with self.get_session() as session:
                result = session.run(query, parameters)
                return [record.data() for record in result]
                
        except Exception as e:
            logger.error(f"Error executing Neo4j query: {e}")
            logger.debug(f"Query: {query}, Parameters: {parameters}")
            return []
    
    def execute_write(self, query: str, parameters: Optional[dict] = None) -> bool:
        """
        Execute a write transaction (CREATE, UPDATE, DELETE).
        
        Args:
            query: Cypher query string
            parameters: Query parameters (default: None)
        
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            logger.warning("Not connected to Neo4j. Write operation skipped.")
            return False
        
        parameters = parameters or {}
        
        try:
            with self.get_session() as session:
                session.run(query, parameters)
                return True
                
        except Exception as e:
            logger.error(f"Error executing Neo4j write operation: {e}")
            logger.debug(f"Query: {query}, Parameters: {parameters}")
            return False
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def get_neo4j_connection() -> Neo4jConnection:
    """
    Factory function to create a Neo4j connection.
    
    Returns:
        Neo4jConnection instance
    """
    return Neo4jConnection()
