# Folio - LangChain Chatbot

Folio is the first technical evaluation project: a LangChain-based chatbot built with FastAPI and Cloudflare Workers AI. It demonstrates a prompt pipeline with bounded conversational memory, request validation, and a browser chat interface that keeps the last six turns of a conversation in context.

The default model provider is Cloudflare Workers AI. No local model or database is used.

## Live demo

[Open Folio on Vercel](https://langchain-based-chatbot-any-llm.vercel.app/)

## What the project demonstrates

- A LangChain `ChatPromptTemplate` with a system message, history placeholder, and human turn
- A prompt chain built with LCEL (`prompt | RunnableLambda(...)`)
- Bounded six-turn memory sent with each request and trimmed again on the server
- Cloudflare Workers AI inference through its OpenAI-compatible chat completions endpoint
- FastAPI endpoints with Pydantic request validation and clear error mapping
- A responsive browser UI with light and dark modes, suggestions, and a character counter
- Tab-scoped transcript persistence through `sessionStorage`

## Graph architecture

```mermaid
flowchart LR
    START --> ingest
    ingest --> validate
    validate -->|valid request| trim[Keep last 6 turns]
    validate -->|invalid| reject[HTTP 422]
    trim --> prompt[LangChain prompt]
    prompt --> generate[Cloudflare Workers AI]
    generate -->|success| respond
    generate -->|provider error| error[HTTP 429 / 502 / 503]
    respond --> END
```

The graph has six nodes:

1. **Ingest** receives `POST /api/chat` with the new question and up to six earlier turns.
2. **Validate** applies the Pydantic limits for question length, turn count, and answer length. Invalid requests stop at HTTP 422.
3. **Trim** keeps the last six turns and expands each turn into a LangChain `human` and `ai` message pair.
4. **Prompt** fills the `ChatPromptTemplate` with the system instruction, the history placeholder, and the new human question.
5. **Generate** runs the `prompt | RunnableLambda(generate)` chain against Cloudflare Workers AI. Provider failures map to readable HTTP 429, 502, or 503 errors.
6. **Respond** returns the trimmed answer as JSON. The browser appends the turn and saves the transcript to `sessionStorage`.

### Modules

The project is split into two folders: `backend/` (Python) and `frontend/` (UI). The Python code is split into small modules under `backend/folio/`:

| Module | Responsibility |
| --- | --- |
| `settings.py` | Loads `.env`, model name, memory window, and length limits |
| `models.py` | Pydantic models and constraints for requests and turns |
| `cloudflare_client.py` | Calls Cloudflare Workers AI and translates failures into HTTP errors |
| `chat_chain.py` | Builds the LangChain prompt chain and runs replies with bounded history |
| `routes.py` | FastAPI routes, request validation, and static file serving |
| `__init__.py` | Marks the package |

`backend/main.py` is the entry point. It supports both `uvicorn main:app` from `backend/` and `uvicorn backend.main:app` from the project root. The frontend files live in `frontend/` and are served by FastAPI with `index.html` as the default page.

## Memory model and state

Folio is intentionally stateless on the server. The browser keeps the conversation transcript and sends the latest six turns with each question:

```json
{
  "question": "What is my project called?",
  "turns": [
    {"question": "Remember that my project is called Juniper.", "answer": "Got it ..."}
  ]
}
```

`backend/folio/models.py` validates the payload:

| Field | Type | Rules |
| --- | --- | --- |
| `question` | `str` | Required, trimmed, 1-4000 characters |
| `answer` | `str` | 1-16000 characters |
| `turns` | `list[Turn]` | Optional, at most 6 completed turns |

`backend/folio/chat_chain.py` expands the last `WINDOW` turns into LangChain `human`/`ai` message pairs, appends the new question, and invokes the chain. The browser keeps the transcript in `sessionStorage` under `folio.study.turns.v1`, so a refresh in the same tab restores the chat while a new tab starts fresh. **Reset chat** and **+** clear the transcript.

## API

### `GET /api/config`

Returns the configured model name and memory window.

```json
{"model":"@cf/ibm-granite/granite-4.0-h-micro","window":6}
```

### `POST /api/chat`

Sends one question and up to six earlier turns.

```json
{
  "question": "Explain a LangChain prompt template.",
  "turns": [
    {"question": "What is LangChain?", "answer": "LangChain is a framework..."}
  ]
}
```

Returns:

```json
{"answer":"A prompt template defines reusable messages..."}
```

Validation failures return HTTP 422. Provider failures return HTTP 429, 502, or 503 with a readable `detail` message. FastAPI also exposes interactive API documentation at `/docs` while the server is running.

## Design decisions

- **Bounded memory:** The last six turns are enough for follow-up questions while keeping prompts small and predictable. Older turns are intentionally dropped.
- **Stateless server:** There is no database or session store. The browser owns the transcript and sends the recent history, which keeps the backend simple and easy to deploy on Vercel.
- **Explicit prompt boundary:** `chat_chain.py` owns the system message and message ordering; `cloudflare_client.py` owns transport, authentication, and provider errors.
- **Validation first:** Pydantic rejects malformed requests before any provider call is made, avoiding wasted tokens and unclear errors.
- **Browser-only persistence:** `sessionStorage` keeps each tab independent and clears when the tab closes; `localStorage` stores only the theme preference.
- **UI behavior:** Suggestions prefill the composer, the character counter tracks the 4,000-character limit, Enter sends, Shift + Enter adds a new line, and the layout adapts to small screens.
- **Deployment:** `vercel.json` builds `backend/main.py` with `@vercel/python` and routes all paths to it. Cloudflare credentials are configured as Vercel environment variables, not committed files.

## Project structure

```text
L1-01/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── __init__.py
│   └── folio/
│       ├── __init__.py
│       ├── settings.py
│       ├── models.py
│       ├── cloudflare_client.py
│       ├── chat_chain.py
│       └── routes.py
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── chat.js
├── README.md
├── vercel.json
├── .gitignore
└── .vercelignore
```

### Backend

| File | Responsibility |
| --- | --- |
| `backend/main.py` | Application entry point; supports both `main:app` and `backend.main:app` |
| `backend/requirements.txt` | Pinned Python dependencies |
| `backend/.env.example` | Environment variable template |
| `backend/__init__.py` | Marks the backend package |
| `backend/folio/__init__.py` | Marks the Folio package |
| `backend/folio/settings.py` | Loads `.env`, model name, window size, and limits |
| `backend/folio/models.py` | Pydantic request and turn models with validation |
| `backend/folio/cloudflare_client.py` | Workers AI request, reply extraction, and error mapping |
| `backend/folio/chat_chain.py` | LangChain prompt template, chain, and bounded history |
| `backend/folio/routes.py` | FastAPI routes and static frontend serving |

### Frontend

| File | Responsibility |
| --- | --- |
| `frontend/index.html` | Chat page structure, workspace rail, welcome state, and composer |
| `frontend/styles.css` | Responsive layout and light/dark theme styles |
| `frontend/chat.js` | Chat flow, theme toggle, suggestions, and `sessionStorage` transcript |

### Project root

| File | Purpose |
| --- | --- |
| `README.md` | Project documentation |
| `vercel.json` | `@vercel/python` build and catch-all route to `backend/main.py` |
| `.gitignore` | Keeps `.env`, virtual environments, caches, and Vercel files out of Git |
| `.vercelignore` | Keeps local-only files out of Vercel deployments |
