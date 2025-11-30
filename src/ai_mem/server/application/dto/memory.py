#! /usr/bin/python
#
# Copyright (C) 2025 Paradox
#
# Release: 2.5.5
# @link olivia.paradox.ai
#

__author__ = "tri.tran"
__date__ = "$Nov 23, 2025$"

from typing import List, Optional
from pydantic import BaseModel, Field


class StructuredFact(BaseModel):
    """
    Structured fact extracted from user input.
    
    This represents a single atomic piece of information with metadata
    for categorization, search, and relationship mapping.
    """
    content: str = Field(..., description="The normalized fact content")
    category: str = Field(..., description="Fact category: bio, preference, event, work, health, miscellaneous")
    tags: List[str] = Field(..., description="2-4 English keywords for search and deduplication")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score from 0.0 to 1.0")
    
    class Config:
        json_schema_extra = {
            "example": {
                "content": "User likes pizza",
                "category": "preference",
                "tags": ["food", "pizza", "italian"],
                "confidence": 0.95
            }
        }


class FactExtractionResponse(BaseModel):
    """Response from LLM fact extraction."""
    facts: List[StructuredFact] = Field(default_factory=list)
    
    class Config:
        json_schema_extra = {
            "example": {
                "facts": [
                    {
                        "content": "User's name is John Doe",
                        "category": "bio",
                        "tags": ["name", "identity"],
                        "confidence": 1.0
                    },
                    {
                        "content": "User likes pizza",
                        "category": "preference",
                        "tags": ["food", "pizza"],
                        "confidence": 0.9
                    }
                ]
            }
        }


class CreateMemoryRequest(BaseModel):
    """Request to create new memories from user input."""
    user_id: str
    text: str
    metadata: dict = {}
    infer: bool = True
