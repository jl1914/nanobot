# agent/ — Core Agent Logic

## OVERVIEW

Agent core: loop, context, memory, skills, subagent. The brain of nanobot.

## FILES

| File | Purpose |
|------|---------|
| `loop.py` | ReAct agent loop (main processing) |
| `context.py` | Prompt/context builder |
| `memory.py` | Two-layer memory (MEMORY.md + HISTORY.md) |
| `skills.py` | Skill loader |
| `subagent.py` | Background task manager |

## WHERE TO LOOK

| Task | File |
|------|------|
| Modify agent loop | `loop.py` |
| Change prompt structure | `context.py` |
| Add memory strategy | `memory.py` |
| Add new skill type | `skills.py` |
| Background tasks | `subagent.py` |

## KEY PATTERNS

### Agent Loop Flow
```
User Message → Build Context → LLM Call → Execute Tools → Loop → Response
```

### Tool Execution
- Tools registered in `loop.py:_register_default_tools()`
- Execute via `ToolRegistry.execute(name, params)`

## ANTI-PATTERNS

- **Do NOT use message tool** for normal responses (context.py line 106)
- **Do NOT spawn** in loops (subagent.py limits)
