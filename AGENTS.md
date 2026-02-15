# PROJECT KNOWLEDGE BASE

**Generated:** 2026-02-15
**Project:** nanobot - Ultra-Lightweight AI Agent
**Stack:** Python 3.11+ (agent) + TypeScript (bridge)

## OVERVIEW

Ultra-lightweight personal AI assistant. ~3,500 lines core agent code, 99% smaller than AutoGPT. Supports 9+ chat channels and 12+ LLM providers via LiteLLM.

## STRUCTURE

```
nanobot/
├── agent/          # Core: loop, context, memory, skills, subagent
│   └── tools/      # Tool registry: exec, read_file, web_search, spawn
├── channels/       # 9 integrations: telegram, discord, whatsapp, feishu, mochat, dingtalk, slack, email, qq
├── bus/            # MessageBus: async queue decoupling channels from agent
├── cli/            # Typer commands: onboard, agent, gateway, status, cron
├── config/         # Pydantic schemas + YAML/JSON loader
├── cron/           # Scheduled tasks
├── heartbeat/      # Proactive wake-up (30-min interval)
├── providers/      # LiteLLM wrapper: 12+ providers
├── session/        # Conversation sessions (JSONL storage)
├── skills/         # 7 bundled skills (markdown + shell)
└── utils/          # Helpers

bridge/             # TypeScript Node.js for WhatsApp (Baileys)
tests/              # pytest + pytest-asyncio (~1,100 lines)
workspace/          # Agent workspace templates
learning/           # Debug scripts
```

## WHERE TO LOOK

| Task | Location | Notes |
|------|----------|-------|
| Add LLM provider | `providers/registry.py` | Add ProviderSpec + config field |
| Add chat channel | `channels/` | Subclass Channel, add config |
| Tool execution | `agent/tools/base.py` | Implement Tool ABC |
| Agent loop | `agent/loop.py` | ReAct pattern implementation |
| Session management | `session/manager.py` | JSONL persistence |
| Memory system | `agent/memory.py` | MEMORY.md + HISTORY.md |

## CONVENTIONS

- **Python**: 3.11+, Ruff (E,F,I,N,W), line-length 100
- **Testing**: pytest + pytest-asyncio, `asyncio_mode = "auto"`
- **Build**: hatchling (pyproject.toml), no setup.py
- **CLI**: Typer, commands in `cli/commands.py`
- **Message routing**: MessageBus (async queue pub/sub)

## ANTI-PATTERNS

- **NEVER commit API keys** (SECURITY.md)
- **NEVER run as root** (SECURITY.md)
- **Do NOT use message tool** for normal responses (context.py)
- **Do NOT write reminders to MEMORY.md** - use cron (workspace/AGENTS.md)

## COMMANDS

```bash
# Dev
pip install -e .           # Install in dev mode
pytest                     # Run tests
ruff check .               # Lint

# Run
nanobot onboard            # Initialize config
nanobot agent -m "..."    # Direct chat
nanobot gateway           # Start with channels
```

## NOTES

- Package at root (not `src/`) - unconventional but works
- Bridge embedded in wheel via `force-include` in pyproject.toml
- No CI/CD (manual docker build)
- Workspace/AGENTS.md is for agent behavior, not project docs
