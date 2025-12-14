# Agent Research Workflow

This repository implements the recursive research state machine designed in `design/research_flow.mermaid`. It follows the layered architecture described in `.github/instructions` and keeps the execution deterministic via the coordinator.

## Setup

1. Install dependencies:

   ```bash
   pip install -e .
   ```

2. Copy `.env.example` to `.env` and fill in your API keys:
   ```bash
   cp .env.example .env
   ```
   Required keys: `TAVILY_API_KEY` for Tavily search and `OPENROUTER_API_KEY` (or the
   fallback `OPENAI_API_KEY`) for the LLM client.

## Components

- `agent_research/memory`: Pydantic models plus a state manager that handles immutable updates.
- `agent_research/engine`: Coordinator logic plus the `LLMExecutor` that wraps the LLM client.
- `agent_research/llm`: The OpenRouter-backed `LLMClient` plus configuration helpers.
- `agent_research/skills`: Declarative skill definitions with Jinja prompt templates under `agent_research/prompting/jinja`. Includes the `prepare_search` skill that chooses Tavily parameters without deciding which tool to run.
- `agent_research/tools`: Stubs for external web search integrations.

## Usage Outline

The simplest way to run the system is through the high-level `ResearchAgent` facade:

```python
from agent_research import ResearchAgent

agent = ResearchAgent.from_env(max_depth=3, max_steps=12)
result = agent.run("Impacts of quantum networking")

print(result.completed)
print(result.steps_executed)
print(result.root_summary)
```

`ResearchAgentResult` exposes whether the workflow completed, how many steps executed, and the synthesized summary for the root topic (if available). All environment configuration is handled by `ResearchAgent.from_env`, so `.env` just needs valid `OPENROUTER_API_KEY` (or `OPENAI_API_KEY`) and `TAVILY_API_KEY` values.

### Advanced manual orchestration

If you need fine-grained control (e.g., for custom tooling), you can still work directly with the coordinator, executor, and state manager:

1. Create an initial state with `create_initial_state`.
2. Ask `ResearchCoordinator` for the next action.
3. Execute the requested skill/tool and feed structured outputs through `update_state_from_skill` or `ingest_search_results`.
4. Repeat until the coordinator reports completion. When it requests `prepare_search`, run the Tavily client with the emitted `TavilySearchRequest` before entering the tool stage.

### LLM Execution

Instantiate the executor with the new `LLMClient` when you are ready to make real LLM calls:

```python
from agent_research.engine import LLMExecutor

executor = LLMExecutor.from_env()
result = executor.execute(skill_name, context)
```

The executor automatically renders the corresponding prompt template, calls OpenRouter's
OpenAI-compatible API, and validates the structured JSON response using the skill's
Pydantic output model.

### Running the Full Demo

`examples/demo.py` now delegates to `ResearchAgent`, so it exercises the same end-to-end loop (planning → parameterization → Tavily search → analysis → reporting) but with minimal setup code. It saves both the raw JSON state (`research_result.json`) and a client-ready Markdown report (`research_report.md`). Ensure the following before running it:

1. `.env` contains `OPENROUTER_API_KEY` (or `OPENAI_API_KEY`) and `TAVILY_API_KEY`.
2. Install dependencies via `pip install -e .`.
3. Execute the script:
   ```bash
   python examples/demo.py
   ```

Optional environment variables:

- `DEMO_TOPIC`: Topic to investigate (default "Impacts of quantum networking").
- `DEMO_MAX_DEPTH`: Maximum recursion depth (default `2`).
- `DEMO_MAX_STEPS`: Safety cap on coordinator iterations (default `12`).
- `DEMO_MAX_CHILD_TASKS`: Maximum child tasks spawned per node (default `3`).
- `DEMO_MAX_TOTAL_TASKS`: Global cap on total tasks per run (default `20`).
- `TAVILY_BASE_URL`: Override Tavily endpoint if needed.
