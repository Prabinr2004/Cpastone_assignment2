# LLMUD Codebase Guide for AI Agents

## Project Overview

**LLMUD** (Large Language Multi-User Dungeon) is an MCP (Model Context Protocol) server providing tools for running text-based RPG adventures. It combines a FastMCP backend with two client interfaces (TypeScript CLI and Python web UI) to create an interactive game experience where an LLM acts as the Dungeon Master.

## Architecture

### Three-Tier System

1. **MCP Server** (`rpg-dm-tools/`) — FastMCP HTTP server exposing 11 game tools
2. **Chat Clients** — Two separate implementations connecting to the server:
   - TypeScript CLI (`chat-client/`) — Direct terminal interface using LangChain ReAct
   - Python Web UI (`web_client/`) — FastHTML web interface with `langgraph`-based game agent
3. **Game State** — Persistent file-based storage in `~/.llmud/sessions/`

### Data Flow

```
User Input → Client Agent → MCP HTTP Request → FastMCP Server
                                                        ↓
                                              Tool execution (stateful)
                                                        ↓
                                              Read/write game_data/ and sessions/
                                                        ↓
MCP Tool Result ← Client Agent Processes ← JSON Response
```

### Key Architectural Decisions

- **Stateless MCP Layer**: The server is stateless; all session state lives in JSON files under `~/.llmud/sessions/{session_id}/`
- **Dual Clients**: Different UI paradigms share the same backend tools, demonstrating MCP interoperability
- **Read-Only Lore**: World data (`game_data/world/`) is immutable; characters and sessions are mutable
- **Communication Modes**: Clients handle IC (In-Character) vs OOC (Out-of-Character) message prefixes; the DM prompt responds accordingly

## Core Components

### MCP Server Tools (11 total in `rpg_server.py`)

| Tool | Purpose | State Type |
|------|---------|-----------|
| `roll_dice` | Parse dice notation, simulate rolls | Stateless |
| `lookup_*` (4 tools) | Read world lore from `game_data/world/` | Read-only |
| `create_session`, `get_session_state` | Initialize and check game state | Stateful |
| `read_character`, `update_character` | Character sheet management | Stateful |
| `get_current_map`, `move_character` | Map navigation with SVG output | Stateful |

### State Management (`utils/state.py`)

- **Session paths**: `~/.llmud/sessions/{session_id}/characters/{char_name}.json`
- **Mutable files**: character sheets, position, session metadata
- **Immutable files**: `game_data/world/{creatures,geography,npcs,scenarios}.json` and `game_data/maps/{map_name}.json`
- **Helper functions**: `read_json()`, `write_json()`, `get_session_path()`, `ensure_session_exists()`

### Client Implementations

**TypeScript Client** (`chat-client/src/`):
- Uses `@langchain/langgraph` with `createReactAgent` for agentic loop
- Auto-detects `ANTHROPIC_API_KEY` vs `OPENAI_API_KEY` (defaults to Anthropic)
- Converts MCP tool JSON schemas to Zod schemas for LangChain validation
- Debug mode (`--debug` flag) prints LLM thinking and tool calls with colored output

**Python Client** (`web_client/`):
- Uses `langgraph` with `GameAgent` class (stateful conversation history)
- FastHTML for web UI (server-rendered components)
- Async/await pattern for MCP connection (`McpConnection` class)
- Lazy initialization of MCP connection on first request

## Development Workflow

### Prerequisites

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh  # Install UV package manager
```

### Running Locally

```bash
# Terminal 1: Start MCP server (port 8000)
uv run rpg-dm-tools --port 8000

# Terminal 2: Start TypeScript CLI client
cd chat-client && npm install
export ANTHROPIC_API_KEY=sk-... # or OPENAI_API_KEY
npm run dev

# OR Terminal 2: Start Python web UI (port 5001)
export ANTHROPIC_API_KEY=sk-... # or OPENAI_API_KEY
uv run rpg-web-client  # configured via web_client/app.py
```

### Testing

```bash
# Run test suite
uv run python rpg-dm-tools/test_server.py
```

### Key Commands

- **Server only** (no package installation): `uv run python rpg-dm-tools/rpg_server.py --port 8000`
- **CLI debug mode**: `npm run dev:debug` (shows LLM reasoning + tool calls)
- **Sync dependencies**: `uv sync` (creates venv, installs all deps)

## Common Patterns & Conventions

### Adding a New Tool

1. Create function in `rpg-dm-tools/tools/{module}.py`
2. Import in `rpg_server.py`
3. Decorate with `@mcp.tool()` and add docstring
4. Docstring must include usage context (when to call it) and return structure
5. Automatically exposed via MCP introspection

### Working with Session State

```python
from utils.state import (
    ensure_session_exists,
    get_session_path,
    read_json,
    write_json,
)

# Check session exists
if not ensure_session_exists(session_id):
    return {"success": False, "error": "..."}

# Read character
char_path = get_session_path(session_id) / "characters" / f"{char_name}.json"
character = read_json(char_path)

# Update character
character["stats"]["hp"] -= 5
write_json(char_path, character)
```

### Error Handling Pattern

Tools return dicts with explicit `success` field and helpful `hint`:

```python
return {
    "success": False,
    "error": "Character not found",
    "hint": "Create a new session or check the character name"
}
```

### IC vs OOC Message Handling

The TypeScript client parses:
- `[IC]` prefix → In-Character roleplay
- `[OOC]` prefix → Out-of-Character mechanics discussion

The LLM prompt (`SYSTEM_PROMPT` in `agent.ts`) explicitly handles both modes and adjusts tone accordingly.

## Important Files

| File | Purpose |
|------|---------|
| [rpg-dm-tools/rpg_server.py](rpg-dm-tools/rpg_server.py) | Main MCP server entry point; defines all 11 tools |
| [rpg-dm-tools/tools/session.py](rpg-dm-tools/tools/session.py) | Session lifecycle (create, state management) |
| [rpg-dm-tools/utils/state.py](rpg-dm-tools/utils/state.py) | File I/O abstractions; session/character paths |
| [chat-client/src/agent.ts](chat-client/src/agent.ts) | LangChain ReAct agent + DM system prompt |
| [web_client/app.py](web_client/app.py) | FastHTML web UI entry point; connection setup |
| [rpg-dm-tools/game_data/world/](rpg-dm-tools/game_data/world/) | Immutable lore (NPCs, geography, creatures, scenarios) |

## Testing & Debugging

- **Syntax check**: `mcp_pylance_mcp_s_pylanceFileSyntaxErrors` for Python; tsc for TypeScript
- **Manual tool testing**: Call MCP server directly with curl: `curl -X POST http://localhost:8000/mcp -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","method":"tools/call","params":{"name":"roll_dice","arguments":{"notation":"2d6+3"}}}'`
- **Session debugging**: Inspect `~/.llmud/sessions/{session_id}/` JSON files directly
- **Client logging**: Use `npm run dev:debug` to see LLM reasoning and tool selections

## Dependency Management

- **Core**: FastMCP 2.0+, MCP SDK 1.0+
- **Web client extras**: FastHTML, LangChain (0.3+), LangGraph (0.2+)
- **Package manager**: UV (faster than pip, handles virtual envs)

When adding dependencies, update `pyproject.toml` `[project.optional-dependencies]` for optional features.
