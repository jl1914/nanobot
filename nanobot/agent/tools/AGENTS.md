# agent/tools/ — Tool System

## OVERVIEW

Tool registry and implementations. 9 tools: exec, read_file, write_file, edit_file, list_dir, web_search, web_fetch, message, spawn.

## FILES

| File | Tool |
|------|------|
| `base.py` | Tool ABC |
| `registry.py` | ToolRegistry |
| `shell.py` | exec |
| `filesystem.py` | read_file, write_file, edit_file, list_dir |
| `web.py` | web_search, web_fetch |
| `message.py` | message |
| `spawn.py` | spawn |
| `cron.py` | cron |

## ADDING A TOOL

```python
class MyTool(Tool):
    @property
    def name(self) -> str:
        return "my_tool"
    
    @property
    def description(self) -> str:
        return "Does something"
    
    @property
    def parameters(self) -> dict:
        return {"type": "object", "properties": {...}, "required": [...]}
    
    async def execute(self, **kwargs) -> str:
        # Implementation
        return "result"
```

## SECURITY

- `shell.py`: Blacklist patterns, workspace restriction
- `base.py`: JSON Schema validation
- Parameters validated before execution

## ANTI-PATTERNS

- Never allow arbitrary code execution
- Always validate parameters
- Limit output size (10k chars)
- Set timeouts (60s default)
