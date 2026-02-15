# nanobot/ — Main Package

## OVERVIEW

Core Python package (~28 files). Contains all agent logic, channels, providers.

## WHERE TO LOOK

| Component | File | Purpose |
|-----------|------|---------|
| Entry point | `__main__.py` | `python -m nanobot` |
| CLI | `cli/commands.py` | Typer app |
| Agent core | `agent/loop.py` | ReAct loop |
| Channels | `channels/` | 9 chat integrations |
| Providers | `providers/` | 12+ LLM providers |
| Config | `config/schema.py` | Pydantic models |

## KEY FILES

| File | Role |
|------|------|
| `__init__.py` | Package init, version |
| `__main__.py` | CLI entry point |
| `cli/commands.py` | All CLI commands |
| `config/loader.py` | Config file loading |

## CONVENTIONS

- Ruff linting: `E, F, I, N, W`
- Line length: 100
- Async-first: `asyncio` throughout

## ANTI-PATTERNS

- No direct API key handling (use config)
- Don't block event loop in tools
