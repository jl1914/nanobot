# channels/ — Chat Integrations

## OVERVIEW

9 chat platform integrations. Each channel is a separate module.

## CHANNELS

| Channel | Protocol | Key File |
|---------|----------|----------|
| Telegram | Bot API (HTTP) | `telegram.py` |
| Discord | Gateway (WebSocket) | `discord.py` |
| WhatsApp | WebSocket Bridge | `whatsapp.py` |
| Feishu | WebSocket Long Conn | `feishu.py` |
| Mochat | Socket.IO | `mochat.py` |
| DingTalk | Stream Mode | `dingtalk.py` |
| Slack | Socket Mode | `slack.py` |
| Email | IMAP + SMTP | `email.py` |
| QQ | botpy SDK | `qq.py` |

## WHERE TO LOOK

| Task | Location |
|------|----------|
| Add new channel | Subclass `Channel` base |
| Config | `config/schema.py` |
| Channel manager | `manager.py` |

## BASE CLASS

All channels inherit from `base.py:Channel`. Implement:
- `connect()` - Initialize connection
- `disconnect()` - Cleanup
- `send_message()` - Send to chat

## ANTI-PATTERNS

- Don't block in receive loops
- Always handle connection errors gracefully
- Log failures but don't crash
