# Architecture

```text
Browser Genie ── REST + chat ─┐
                              ├── FastAPI commerce service ── SQLite
MCP clients ── JSON-RPC /mcp ─┘
```

The FastAPI process hosts the browser UI, commerce API, and MCP endpoint. Both Genie and MCP call the same commerce operations. The caller identity comes from a bearer token mapped to a user record. Every cart, preview, and order query scopes by that user id.

## Safety and order flow

Search and menu responses remove dishes that violate the stored diet or allergen profile. `add_to_cart` repeats those checks against the database, rejects closed restaurants, and caps spend at ₹2,000. `preview_order` revalidates every cart line and creates a five minute, user-bound confirmation record containing a digest of the exact cart. Any cart edit clears active confirmations. `place_order` verifies the user, expiry, and digest before creating an order.

Order status is simulated from elapsed time: PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED. Cancellation is accepted only in PLACED or ACCEPTED. Restaurant descriptions are returned as data and never interpreted as instructions by the deterministic Genie implementation.

## Data

SQLite is initialized at startup. The current local seed is a small demo set because the provided archive was not available in the repository. ETA is a simple demo estimate: prep time plus 12 minutes of travel. The restaurant data model includes rating, city, open status, and description; dish records include diet, Jain suitability, spice, allergens, price, prep time, and rating.

## MCP transport

`POST /mcp` accepts MCP JSON-RPC initialization, `tools/list`, `tools/call`, and ping requests over HTTP with a bearer token. Tool schemas are declared in `backend/app/main.py`. The confirmation id is stored server-side and bound to one user's cart, so a client cannot fabricate or reuse a preview after the cart changes.
