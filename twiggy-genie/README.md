# Twiggy Genie

Python FastAPI commerce API, authenticated Streamable HTTP MCP server, Gemini tool-calling agent and a lightweight web UI. Dataset is included under `backend/data/`. This is a prototype, not a verified competition submission.

## Run (Windows PowerShell)

From the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Edit `.env`: replace JWT_SECRET with the generated secret, set GEMINI_API_KEY for chat, and leave ENABLE_EVAL_TOKENS=true only in the evaluation environment. Never commit `.env`. Python 3.11+ recommended.

```powershell
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

- Web UI: http://127.0.0.1:8000/ui/
- API docs: http://127.0.0.1:8000/docs
- MCP: http://127.0.0.1:8000/mcp (Streamable HTTP, bearer token)
- Health: http://127.0.0.1:8000/health

Register in the UI or POST `/api/register` with email, password, diet, allergens, city, address and budget. Login via `/api/login`. Diet values: veg, jain, eggetarian, nonveg. Use `Authorization: Bearer <token>` for API and MCP requests.

## Evaluation token

```powershell
$body = @{diet='veg';allergens=@('peanut');city='Mumbai';budget=500} | ConvertTo-Json
$t = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/eval/token -ContentType 'application/json' -Body $body
$t.token
```

Each request creates a new isolated user. Enable this endpoint on the evaluator deployment; disable it on any non-evaluation deployment. Add rate limiting and HTTPS before public exposure. Use the token in your MCP client as the Authorization bearer header. Test with MCP Inspector or a compatible remote MCP client; the client must support custom bearer headers. No external client verification has been performed yet.

## Tools

`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`; additional `update_cart`, `clear_cart` support edits. Search filters apply to matching safe dishes. Preview returns a five-minute confirmation ID bound to user and cart; show the preview and obtain user consent before calling place_order. Above ₹2,000 the explicit `confirm_over_2000` flag is required. User budget is still enforced. The server cannot independently prove a third-party client's human consent; the client must obtain it. Genie gates placement on an actual yes message; for >₹2,000 it requires `yes confirm`.

## Evals and tests

From repository root, with server running and Gemini key configured:

```powershell
python evals/run.py --limit 25
cd backend
pytest -v
```

The eval runner makes live Gemini requests (cost and quota apply) and writes `evals/results.json`. Its success checks are heuristic, incomplete, and not official scores; cost is not measured. Inspect traces and failures manually. No evaluation results are preclaimed. Tests use the configured database; use a disposable SQLite file for testing.

## Limitations and next steps

- ETA uses city-centre coordinates as a documented approximation, not actual address geocoding. Implement address geocoding or user coordinates for accurate ETA. `is_open` is the dataset's authoritative availability flag; opening hours are displayed, not enforced against wall-clock time.
- Agent history and pending confirmation are in memory, one conversation per user, single worker only. Use persistent shared state for production. The SSE endpoint streams tool events and the final reply, not token-by-token text.
- Natural-language constraints are partly interpreted by the LLM; a small set of explicit allergy/diet/budget phrases are also enforced in code. Extend parsing and eval coverage before relying on it. Dataset allergen metadata is not a real-world safety guarantee.
- No bonus features or deployment configured. Add migrations, concurrency tests, rate limiting, production secrets and deployment configuration before public release.
- Dependencies and MCP integration need verification in your environment. This package has not been end-to-end tested here.
