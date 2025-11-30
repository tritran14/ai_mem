# Clean Architecture - Dependency Injection

This document explains how the ai-mem project follows clean architecture principles using dependency injection.

## Architecture Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    Interface Adapters                        │
│                  (REST API, CLI, etc.)                       │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   Application Layer                          │
│                    (Use Cases)                               │
│                                                              │
│  MemoryUseCase(llm, vector_store, knowledge_graph)          │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                 Infrastructure Layer                         │
│              (External Services)                             │
│                                                              │
│  • OllamaService (LLM)                                      │
│  • PgVectorStore (Vector Database)                          │
│  • KnowledgeGraphService (Neo4j)                            │
└─────────────────────────────────────────────────────────────┘
```

## Dependency Injection Container

### Container Definition

```python
# src/ai_mem/server/infrastructure/container.py

class Container(containers.DeclarativeContainer):
    """
    Dependency Injection Container following Clean Architecture principles.
    """
    
    # Configuration
    config = providers.Singleton(AppConfig.from_env)
    
    # Infrastructure Layer - External Services
    llm_service = providers.Singleton(
        OllamaService,
        model=config.provided.llm.model,
        host=config.provided.llm.host,
    )
    
    vector_store = providers.Singleton(
        PgVectorStore,
        dbname=config.provided.database.database,
        collection_name=config.provided.vector_store.collection_name,
        minconn=config.provided.database.min_connections,
        maxconn=config.provided.database.max_connections,
        connection_string=config.provided.database.connection_string,
    )
    
    knowledge_graph = providers.Singleton(
        KnowledgeGraphService,
    )
    
    # Application Layer - Use Cases
    memory_use_case = providers.Factory(
        MemoryUseCase,
        llm_service=llm_service,
        vector_store=vector_store,
        knowledge_graph=knowledge_graph,
    )
```

### Key Principles

1. **Singleton Services**: Infrastructure services are singletons (one instance shared)
2. **Factory Use Cases**: Use cases are factories (new instance per request)
3. **Explicit Dependencies**: All dependencies are declared in the container
4. **No Hidden Dependencies**: Use cases don't create their own dependencies

## Use Case Implementation

### ✅ Correct (Clean Architecture)

```python
class MemoryUseCase:
    def __init__(
        self,
        llm_service: LlmInterface,
        vector_store: BaseVectorStore,
        knowledge_graph: KnowledgeGraphService,  # Injected!
    ):
        """All dependencies are injected via constructor."""
        self.llm_service = llm_service
        self.vector_store = vector_store
        self.knowledge_graph = knowledge_graph
```

**Benefits:**
- ✅ Testable (can inject mocks)
- ✅ Explicit dependencies
- ✅ Single Responsibility
- ✅ Follows Dependency Inversion Principle

### ❌ Incorrect (Violates Clean Architecture)

```python
class MemoryUseCase:
    def __init__(
        self,
        llm_service: LlmInterface,
        vector_store: BaseVectorStore,
    ):
        self.llm_service = llm_service
        self.vector_store = vector_store
        self.knowledge_graph = KnowledgeGraphService()  # ❌ Created internally!
```

**Problems:**
- ❌ Hard to test (can't inject mocks)
- ❌ Hidden dependency
- ❌ Tight coupling
- ❌ Violates Dependency Inversion Principle

## Dependency Flow

### 1. Container Initialization

```python
# src/main.py

from ai_mem.server.infrastructure.container import Container

# Create container
container = Container()

# Wire modules for automatic injection
container.wire(modules=["ai_mem.server.interface_adapter.rest.router"])
```

### 2. Automatic Injection in Routes

```python
# src/ai_mem/server/interface_adapter/rest/router.py

from dependency_injector.wiring import inject, Provide
from ai_mem.server.infrastructure.container import Container

@router.post("/")
@inject
async def create_memory(
    request: CreateMemoryRequest,
    memory_use_case: MemoryUseCase = Depends(Provide[Container.memory_use_case]),
):
    """
    memory_use_case is automatically injected with all its dependencies:
    - llm_service
    - vector_store
    - knowledge_graph
    """
    result = memory_use_case.add(request)
    return result
```

### 3. Dependency Resolution

```
Container.memory_use_case
    ↓
MemoryUseCase(
    llm_service=Container.llm_service,      → OllamaService(model, host)
    vector_store=Container.vector_store,    → PgVectorStore(dbname, ...)
    knowledge_graph=Container.knowledge_graph → KnowledgeGraphService()
)
```

## Testing with Dependency Injection

### Unit Test Example

```python
import pytest
from unittest.mock import Mock
from ai_mem.server.application.use_case.memory import MemoryUseCase

def test_memory_use_case():
    # Create mocks
    mock_llm = Mock()
    mock_vector_store = Mock()
    mock_knowledge_graph = Mock()
    
    # Configure mocks
    mock_llm.embed.return_value = [0.1, 0.2, 0.3]
    mock_knowledge_graph.connect.return_value = True
    
    # Inject mocks
    use_case = MemoryUseCase(
        llm_service=mock_llm,
        vector_store=mock_vector_store,
        knowledge_graph=mock_knowledge_graph,
    )
    
    # Test
    request = CreateMemoryRequest(user_id="test", text="test message")
    result = use_case.add(request)
    
    # Verify
    assert mock_llm.embed.called
    assert mock_knowledge_graph.store_fact.called
```

### Integration Test with Container

```python
from ai_mem.server.infrastructure.container import Container

def test_with_real_services():
    # Create container with real services
    container = Container()
    
    # Get use case with all dependencies injected
    memory_use_case = container.memory_use_case()
    
    # Test with real services
    request = CreateMemoryRequest(user_id="test", text="I love pizza")
    result = memory_use_case.add(request)
    
    assert result["success"]
```

## Benefits of This Approach

### 1. Testability
```python
# Easy to test with mocks
use_case = MemoryUseCase(mock_llm, mock_vector, mock_graph)
```

### 2. Flexibility
```python
# Easy to swap implementations
container.knowledge_graph.override(providers.Singleton(MockKnowledgeGraph))
```

### 3. Configuration Management
```python
# All configuration in one place
config = AppConfig.from_env()
```

### 4. Lifecycle Management
```python
# Container manages service lifecycles
# Singletons are created once and reused
# Factories create new instances per request
```

### 5. Explicit Dependencies
```python
# Clear what each use case needs
def __init__(self, llm, vector_store, knowledge_graph):
    # All dependencies visible in constructor
```

## Adding New Services

### Step 1: Create Service

```python
# src/ai_mem/server/infrastructure/service/new_service.py

class NewService:
    def __init__(self, config_param: str):
        self.config_param = config_param
    
    def do_something(self):
        pass
```

### Step 2: Add to Container

```python
# src/ai_mem/server/infrastructure/container.py

class Container(containers.DeclarativeContainer):
    # ... existing services ...
    
    new_service = providers.Singleton(
        NewService,
        config_param=config.provided.new_service.param,
    )
```

### Step 3: Inject into Use Case

```python
# src/ai_mem/server/application/use_case/some_use_case.py

class SomeUseCase:
    def __init__(
        self,
        llm_service: LlmInterface,
        new_service: NewService,  # Injected!
    ):
        self.llm_service = llm_service
        self.new_service = new_service
```

### Step 4: Update Container Provider

```python
# src/ai_mem/server/infrastructure/container.py

some_use_case = providers.Factory(
    SomeUseCase,
    llm_service=llm_service,
    new_service=new_service,  # Inject here
)
```

## Best Practices

### ✅ DO

1. **Inject all dependencies** via constructor
2. **Use interfaces** for dependencies (e.g., `LlmInterface`)
3. **Keep use cases pure** - no infrastructure code
4. **Define services in container** - single source of truth
5. **Use Singleton for stateful services** (DB connections, etc.)
6. **Use Factory for stateless use cases**

### ❌ DON'T

1. **Don't create dependencies** inside use cases
2. **Don't use global state** or singletons outside container
3. **Don't import concrete implementations** in use cases
4. **Don't mix layers** - use cases shouldn't know about REST/CLI
5. **Don't hardcode configuration** - use config providers

## Summary

✅ **Clean Architecture** - Clear separation of concerns  
✅ **Dependency Injection** - All dependencies injected via container  
✅ **Testability** - Easy to mock and test  
✅ **Flexibility** - Easy to swap implementations  
✅ **Maintainability** - Clear dependency graph  
✅ **Single Responsibility** - Each class has one job  

The knowledge graph service is now properly integrated following clean architecture principles! 🏗️
