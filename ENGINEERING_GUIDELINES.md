# Engineering Guidelines

This document outlines the architectural standards, code style, and best practices for the `agent-research` repository. All contributions must adhere to these guidelines to maintain system stability, determinism, and readability.

## 1. Architecture & Core Principles

The system follows a **State-Driven, Memory-Augmented Agent** architecture.

- **Deterministic Routing**: The conversation flow is controlled by a finite state machine (`Coordinator`), _not_ by the LLM. The LLM provides data; the code decides what to do with it.
- **Separation of Concerns**:
  - **Engine (`agent_research/engine`)**: Orchestration only. `Coordinator` decides _what_ to do; `Executor` decides _how_ to call the LLM.
  - **Memory (`agent_research/memory`)**: Pure data structures (Pydantic) and state transition logic.
  - **Skills (`agent_research/skills`)**: Declarative definitions of capabilities (Prompt Template + Output Schema). **No execution logic.**
  - **Tools (`agent_research/tools`)**: Interfaces to external services (e.g., Tavily).
- **Immutability**: The global state (`ResearchState`) is treated as immutable. State transitions must create a `deepcopy` before modification.

## 2. Code Style & Patterns

### Python Standards

- **Version**: Python 3.11+
- **Typing**: Strict type hints are mandatory. Use `from __future__ import annotations`.
- **Data Classes**: Prefer `@dataclass(frozen=True, slots=True)` for configuration and service objects.
- **Pydantic**: Use `pydantic.BaseModel` for all data exchange (LLM inputs/outputs, memory schemas, tool payloads).

### Naming Conventions

- **Classes**: PascalCase (e.g., `ResearchState`, `LLMExecutor`).
- **Functions/Variables**: snake_case (e.g., `update_state`, `max_depth`).
- **Constants**: UPPER_CASE (e.g., `DEFAULT_LOG_FILE`).
- **Private Members**: Prefix with underscore (e.g., `_client`, `_route_by_stage`).

### Project Structure

```text
agent_research/
├── engine/         # Coordinator (logic) and Executor (LLM calls)
├── memory/         # Pydantic models and state_manager
├── skills/         # Declarative SkillDefinitions (Prompt + Schema)
├── prompting/      # Jinja2 environment and templates
├── tools/          # External tool wrappers (Tavily, etc.)
├── llm/            # LLM client wrappers
└── domain.py       # Shared enums and types
```

## 3. Common Abstractions

### Skills (Declarative)

A "Skill" is a tuple of `(Prompt Template, Output Model)`.

- **Do**: Define skills in `skills/definitions.py`.
- **Do**: Use Jinja2 templates in `prompting/jinja/`.
- **Don't**: Write prompt strings directly in Python code.
- **Don't**: Add methods to `SkillDefinition` that perform actions.

### State Management

- **State**: A monolithic Pydantic model `ResearchState` containing sub-models (`Core`, `Semantic`, `Episodic`, `Workflow`, `Working`).
- **Updates**: Centralized in `memory/state_manager.py`.
- **Pattern**: `new_state = deepcopy(old_state)` -> modify `new_state` -> return `new_state`.

### LLM Interaction

- **Client**: `LLMClient` wraps the provider (OpenAI/OpenRouter).
- **Structured Output**: Always use `client.invoke(..., output_model=MyModel)` to guarantee schema compliance.

## 4. Error Handling & Logging

- **Exceptions**: Define custom exceptions in `exceptions.py` (e.g., `LLMCallError`).
- **Logging**: Use the global `AgentLogger` (`logger.py`).
  - `logger.logs()`: High-level events (Skill selection, Tool execution).
  - `logger.debug()`: Internal logic flow.
  - `logger.verbose()`: Full data dumps (LLM outputs).

## 5. Anti-Patterns (Strictly Forbidden)

- ❌ **LLM Routing**: Asking the LLM "What should I do next?". The `Coordinator` must decide this based on state flags.
- ❌ **Mutable State**: Modifying `state` in place without copying.
- ❌ **Logic in Skills**: Adding `.execute()` methods to Skill classes.
- ❌ **Hardcoded Prompts**: Using f-strings for prompts instead of Jinja2 templates.
- ❌ **Mixed Layers**: Importing `engine` classes into `memory` models (circular dependency risk).

## 6. Testing & Dependencies

- **Libraries**: `pydantic` (v2), `jinja2`, `openai`, `tavily-python`.
- **Dependency Injection**: Pass dependencies (like `LLMClient`) into constructors rather than instantiating them inside classes. Use `from_env()` class methods for default instantiation.
