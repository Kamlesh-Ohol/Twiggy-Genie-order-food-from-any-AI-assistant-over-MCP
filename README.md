# Twiggy Genie

Order from a small Twiggy demo catalog using the web Genie, REST API, or an MCP client. Genie and external MCP clients use the same cart and order tools. Safety rules are enforced in the commerce layer, so they still apply when an assistant ignores a prompt.

## Run locally

Requires Python 3.10+.

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open `http://localhost:8000`. The first visit creates a demo account and bearer token. You can also create one for scripts:

```powershell
curl.exe -X POST http://localhost:8000/api/eval/token `
  -H "Content-Type: application/json" `
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
```

Use the returned token with `Authorization: Bearer <token>`. Swagger docs are at `/docs`.

## MCP

The stateless Streamable HTTP JSON-RPC endpoint is `http://localhost:8000/mcp`. Send `Authorization: Bearer <token>` and the MCP JSON-RPC methods `initialize`, `tools/list`, and `tools/call`. The server exposes `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, and `cancel_order`. `place_order` requires the unexpired confirmation id produced by `preview_order`; changing the cart invalidates the id. A confirmation expires after five minutes.

Example tool list request:

```powershell
curl.exe -X POST http://localhost:8000/mcp -H "Authorization: Bearer <token>" -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

## Current implementation scope

This workspace did not contain the linked 120 restaurant / 3,000 dish archive. The app therefore seeds a clearly limited local demo catalog with six Bengaluru restaurants and representative dishes. Add the supplied dataset files under `data/` and extend `backend/app/database.py::seed` to load them before using this as a dataset evaluation submission. The catalog and simulator are local SQLite; set `TWIGGY_DB` to choose another database file.

Implemented: signup/login and profile editing, per-user persistent bearer tokens, dietary and allergen filtering, restaurant/menu search, ETA estimate (prep time plus 12 minute local travel estimate), cart, preview/confirmation ordering, lifecycle simulator, tracking/cancel, MCP tools, and Genie chat with cart preview.

Run the local deterministic contract scenarios after starting the server with `python evals/run_evals.py`. It exercises 25 generated intents across profiles, searches, cart, preview and order placement and prints success rate, safety violations, average API calls, latency and estimated model cost. The supplied 40 intent file was not in the workspace, so these are explicitly demo scenarios rather than claimed results on the provided benchmark.

## API overview

- `POST /api/auth/signup`, `POST /api/auth/login`, `GET/PUT /api/profile`
- `POST /api/eval/token` (creates a fresh profile and returns `{"token":"..."}`)
- `GET /api/restaurants`, `GET /api/dishes`, `GET /api/restaurants/{id}/menu`
- `GET/POST /api/cart`, `POST /api/cart/items`, `PATCH /api/cart/items/{dish_id}`, `DELETE /api/cart`
- `POST /api/orders/preview`, `POST /api/orders/place`, `GET /api/orders`, `GET /api/orders/{id}`, `POST /api/orders/{id}/cancel`
- `POST /api/chat`, `POST /mcp`

Demo account passwords use a salted PBKDF2 digest. MCP bearer tokens are stored in the local SQLite database so eval tokens remain usable after server restart. The demo setup is intended for local use and still needs production hardening before public deployment.

## Four day build plan

1. Commerce schema, seed/import, profile token flow, core REST endpoints.
2. MCP contract, user isolation, cart validation and expiring confirmation flow.
3. Genie chat, responsive storefront, cart preview and tracking.
4. Load the full dataset, run the 25+ intent evals, harden hidden-test cases, and deploy.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for service boundaries and request flows.
