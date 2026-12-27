# Twiggy Genie

[Open the live demo](https://twiggy-genie-ohol.onrender.com/ui/) · [API documentation](https://twiggy-genie-ohol.onrender.com/docs) · [Architecture](ARCHITECTURE.md)

Twiggy Genie simulates food ordering across a seeded catalogue of 120 restaurants and 3,000 dishes. A browser chat and authenticated MCP tools share the same commerce services. The default chat uses deterministic Python rules and runs without a Gemini key. Orders, delivery and payment amounts are simulated.

## Try it in the browser

Register a fresh demo account with Mumbai as the city, vegetarian diet, peanut exclusion and a ₹5,000 budget. Use fictional details. The following conversation tests budget changes and checkout.

| Send | What to check |
|---|---|
| Spicy vegetarian food under 300 within 30 minutes, no peanuts | Review the matching dishes and estimated delivery times. |
| Make it under 200 | The budget becomes ₹199 and earlier filters remain active. |
| Add the first one | Check the cart subtotal against the selected dish. |
| Make it two | If the dish costs ₹170, the ₹340 update is rejected and the cart stays unchanged. |
| Checkout | Review the cart. No order should exist yet. |
| Yes | Place the simulated order and record its ID. |
| Where is my order? | Read the latest simulated status. |

Availability depends on the seed data and account profile. Reset clears conversational state. The account cart survives reset.

## Remote MCP walkthrough

1. Register a separate demo account as above. Use [Swagger](https://twiggy-genie-ohol.onrender.com/docs) to call `POST /api/login` with that account's email and password. Copy the returned token privately.
2. Run `npx @modelcontextprotocol/inspector` locally. Choose Streamable HTTP and enter `https://twiggy-genie-ohol.onrender.com/mcp`. Supply the HTTP header `Authorization: Bearer <token>`. If the client has a dedicated bearer-token field, enter only the token.
3. Connect and list tools. Run `view_cart` with `{}`. Use an empty test cart.
4. Run `search_restaurants` with `{"veg_only":true,"max_price":299,"max_eta":30,"min_spice":4}`. Use a returned ID in `get_menu`, for example `{"restaurant_id":"R050"}`. Verify the current dish ID, allergens and price before adding.
5. For a high-value test, if D1250 is still ₹170 and eligible, call `add_to_cart` with `{"dish_id":"D1250","quantity":12,"request_budget":5000}`. Check the ₹2,040 total with `view_cart`.
6. Call `preview_order` with `{"request_budget":5000}`. Review the total. After approval, call `place_order` with `{"confirmation_id":"FIRST_ID","confirm_over_2000":false}`, substituting the preview ID.
7. Expect `SECOND_CONFIRMATION_REQUIRED`. Check that the cart remains intact. After separate approval, call `place_order` with `{"confirmation_id":"SECOND_ID","confirm_over_2000":true}` using the new ID. Verify a single order and empty cart.
8. Call `track_order` with the returned integer `order_id`. For a cancellation test, call `cancel_order` while the order is still PLACED or ACCEPTED. Hide tokens and confirmation IDs in recordings.

The other cart tools are `update_cart` (set absolute quantity, zero removes) and `clear_cart` (remove all items).

## Run locally

From the repository root in PowerShell, using Python 3.12 and a fresh checkout with the bundled seed files, run the following commands. Keep the generated secret private.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_hex(32))"
$env:DATABASE_URL = "sqlite:///./twiggy.db"
$env:ENABLE_EVAL_TOKENS = "false"
python -m app.seed
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [local chat](http://127.0.0.1:8000/ui/) or [local Swagger](http://127.0.0.1:8000/docs). A new JWT secret invalidates previously issued tokens.

## Reproduce the checks

Run from the repository root after seeding local SQLite. Each command uses the backend virtual environment.

```powershell
.\backend\.venv\Scripts\python.exe evals\verify19.py
.\backend\.venv\Scripts\python.exe evals\check_local.py
.\backend\.venv\Scripts\python.exe check_public.py https://twiggy-genie-ohol.onrender.com
```

| Scope | Observed result | Interpretation |
|---|---|---|
| Seeded service checks | 40 distinct prompts, 24 recommendation results, 16 expected no-match results | All 40 implemented assertions passed. The high-value confirmation test passed separately. |
| Local API evaluation | 40 rows, 13 distinct prompts, 17 passes, 23 pending review, 0 explicit failures | 42.5% of rows automatically verified. The separate eight-turn scenario passed. |
| Public smoke check | Health, UI, registration and two chat turns passed. Unauthenticated MCP returned 401 and evaluation token creation returned 403. Authenticated discovery listed 10 tools. | Discovery verified. Remote interactive checkout requires a separate Inspector run. |

The two evaluation suites measure different behaviours. A correct empty result means the seeded catalogue had no eligible match under the tested criteria. The service checks reuse some project logic and cannot establish general conversational accuracy. The public check creates a demo account and places no order.

## Deployment

The Render Blueprint uses Docker and PostgreSQL. The cloud entry point seeds an empty database, disables evaluation-token creation and runs a single worker. Keep the database URL, JWT secret and optional provider keys outside Git. See [ARCHITECTURE.md](ARCHITECTURE.md) for limits and state management.
