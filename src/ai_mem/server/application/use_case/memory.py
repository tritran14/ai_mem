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

from ai_mem.server.application.dto.memory import CreateMemoryRequest, StructuredFact
from ai_mem.server.application.interface.llm import LlmInterface
from ai_mem.server.application.interface.vector_store import BaseVectorStore
from ai_mem.server.domain.const.prompt import FACT_RETRIEVAL_PROMPT
from ai_mem.server.infrastructure.empty_facts_logger import get_empty_facts_logger
from ai_mem.server.infrastructure.utils.llm_response_parser import (
    parse_facts_from_response,
    parse_structured_facts
)
from ai_mem.server.infrastructure.service.knowledge_graph import KnowledgeGraphService

logger = logging.getLogger(__name__)


class MemoryUseCase:
    def __init__(
        self,
        llm_service: LlmInterface,
        vector_store: BaseVectorStore,
        knowledge_graph: KnowledgeGraphService,
    ):
        """
        Initialize MemoryUseCase with injected dependencies.
        
        Args:
            llm_service: LLM service for embeddings and text generation
            vector_store: Vector store for memory persistence
            knowledge_graph: Knowledge graph service for relationship storage
        """
        self.llm_service = llm_service
        self.vector_store = vector_store
        self.knowledge_graph = knowledge_graph
        
        # Try to connect to knowledge graph
        self._kg_available = self.knowledge_graph.connect()
        if self._kg_available:
            logger.info("Knowledge graph connected - facts will be stored in Neo4j")
        else:
            logger.info("Knowledge graph not available - facts will only be stored in PostgreSQL")

    def add(self, request: CreateMemoryRequest):
        """
        Add new memories from user message.
        
        Extracts structured facts from the message, generates embeddings,
        and stores them in both PostgreSQL (vector search) and Neo4j (knowledge graph).
        
        Args:
            request: Memory creation request with user message
            
        Returns:
            dict: Summary of created memories with structured fact details
        """
        message = request.text
        user_id = request.user_id
        
        # Extract structured facts from message
        structured_facts = self._get_structured_facts(message)
        
        if not structured_facts:
            logger.warning(f"No facts extracted from message: {message}")
            return {
                "success": False,
                "message": "No facts extracted",
                "facts_count": 0,
            }
        
        logger.info(f"Processing {len(structured_facts)} structured facts for user {user_id}")
        
        # Store each fact in both databases
        created_memories = []
        failed_memories = []
        graph_stored_count = 0
        
        for i, fact_dict in enumerate(structured_facts, 1):
            try:
                # Convert dict to StructuredFact
                fact = StructuredFact(**fact_dict)
                
                logger.debug(
                    f"Processing fact {i}/{len(structured_facts)}: "
                    f"{fact.content} (category: {fact.category}, confidence: {fact.confidence})"
                )
                
                # Generate embedding for the fact content
                embedding = self.llm_service.embed(fact.content)
                
                # Prepare metadata with structured fact information
                metadata = {
                    "user_id": user_id,
                    "original_message": message,
                    "fact": fact.content,
                    "category": fact.category,
                    "tags": fact.tags,
                    "confidence": fact.confidence,
                    **request.metadata,  # Include any additional metadata
                }
                
                # Create memory in vector store (PostgreSQL)
                memory_id = self._create_memory(
                    data=fact.content,
                    embedding=embedding,
                    metadata=metadata,
                )
                
                # Store in knowledge graph (Neo4j) if available
                graph_stored = False
                if self._kg_available:
                    graph_stored = self.knowledge_graph.store_fact(
                        user_id=user_id,
                        fact=fact,
                        fact_id=memory_id,
                        original_message=message
                    )
                    if graph_stored:
                        graph_stored_count += 1
                
                created_memories.append({
                    "id": memory_id,
                    "content": fact.content,
                    "category": fact.category,
                    "tags": fact.tags,
                    "confidence": fact.confidence,
                    "stored_in_graph": graph_stored,
                })
                
                logger.debug(
                    f"✓ Stored fact {i}/{len(structured_facts)}: {memory_id} "
                    f"(graph: {'yes' if graph_stored else 'no'})"
                )
                
            except Exception as e:
                logger.error(f"Failed to store fact {i}/{len(structured_facts)}: {fact_dict.get('content', 'unknown')}")
                logger.exception(f"Error: {e}")
                failed_memories.append({
                    "fact": fact_dict.get("content", "unknown"),
                    "error": str(e),
                })
        
        # Log summary
        logger.info(
            f"Memory creation complete: "
            f"{len(created_memories)} succeeded, "
            f"{len(failed_memories)} failed, "
            f"{graph_stored_count} stored in knowledge graph"
        )
        
        return {
            "success": len(created_memories) > 0,
            "message": f"Created {len(created_memories)} memories",
            "facts_count": len(structured_facts),
            "created_count": len(created_memories),
            "failed_count": len(failed_memories),
            "graph_stored_count": graph_stored_count,
            "memories": created_memories,
            "failures": failed_memories if failed_memories else None,
        }

    def _create_memory(
        self,
        data: str,
        embedding: list,
        metadata: dict = None,
    ) -> str:
        """
        Create a memory in the vector store.
        
        Args:
            data: The fact/memory text
            embedding: Vector embedding of the fact
            metadata: Additional metadata (user_id, category, tags, etc.)
            
        Returns:
            str: Memory ID
        """
        import uuid
        from datetime import datetime
        
        # Generate unique memory ID
        memory_id = str(uuid.uuid4())
        
        # Add timestamp to metadata
        if metadata is None:
            metadata = {}
        
        metadata["created_at"] = datetime.utcnow().isoformat()
        metadata["data"] = data  # Store the actual fact text
        
        # Store in vector database
        self.vector_store.insert(
            vector=embedding[0] if isinstance(embedding, list) and len(embedding) > 0 else embedding,
            vector_id=memory_id,
            payload=metadata,
        )
        
        logger.debug(f"Created memory {memory_id}: {data[:50]}...")
        
        return memory_id

    def _get_structured_facts(self, message: str) -> list[dict]:
        """
        Extract structured facts from message using LLM.
        
        Args:
            message: Input message to extract facts from
            
        Returns:
            List of structured fact dictionaries with content, category, tags, confidence
        """
        system_prompt, user_prompt = self._get_fact_retrieval_prompt(message)
        
        try:
            response = self.llm_service.generate_response(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            
            # Parse structured facts from response
            structured_facts = parse_structured_facts(response)
            
            if structured_facts:
                logger.info(f"✓ Extracted {len(structured_facts)} structured facts from message")
                
                # Log fact details
                for i, fact in enumerate(structured_facts, 1):
                    logger.debug(
                        f"  Fact {i}: {fact['content'][:50]}... "
                        f"(category: {fact['category']}, "
                        f"tags: {', '.join(fact['tags'])}, "
                        f"confidence: {fact['confidence']})"
                    )
            else:
                # Log to dedicated empty facts file for analysis
                empty_facts_logger = get_empty_facts_logger()
                empty_facts_logger.log_empty_facts(message, response)
                logger.warning(f"No facts extracted - logged to empty_facts.log")
            
            return structured_facts
            
        except Exception as e:
            logger.error(f"Error extracting facts: {e}")
            logger.exception("Full traceback:")
            return []

    def _get_facts(self, message: str) -> list[str]:
        """
        Extract facts from message using LLM (legacy method for backward compatibility).
        
        Args:
            message: Input message to extract facts from
            
        Returns:
            List of extracted facts, or empty list if none found
        """
        system_prompt, user_prompt = self._get_fact_retrieval_prompt(message)
        
        try:
            response = self.llm_service.generate_response(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            
            # Parse facts from response
            facts = parse_facts_from_response(response)
            
            if facts:
                logger.info(f"✓ Extracted {len(facts)} facts from message")
            else:
                # Log to dedicated empty facts file for analysis
                empty_facts_logger = get_empty_facts_logger()
                empty_facts_logger.log_empty_facts(message, response)
                logger.warning(f"No facts extracted - logged to empty_facts.log")
            
            return facts
            
        except Exception as e:
            logger.error(f"Error extracting facts: {e}")
            logger.exception("Full traceback:")
            return []

    @classmethod
    def _get_fact_retrieval_prompt(cls, input_message):
        return FACT_RETRIEVAL_PROMPT, f"Input:\n{input_message}"
    
    def __del__(self):
        """Cleanup: Close knowledge graph connection."""
        if hasattr(self, 'knowledge_graph') and self._kg_available:
            self.knowledge_graph.close()

