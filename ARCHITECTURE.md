# Architecture

Browser UI → FastAPI chat endpoint → Gemini function calling → shared typed tool dispatcher → commerce/confirmation services → SQLAlchemy database.

External MCP client → bearer-authenticated /mcp → official MCP SDK → same dispatcher and services. REST endpoints also use the same services. Identity comes from a signed JWT, never a model-provided user ID. Every cart/order lookup is scoped to that identity.

Restaurant descriptions are omitted from tool output. Menu data is untrusted. Diet, allergen and budget checks run in code on cart mutation and again at preview and placement. Prices come from the database. Confirmation tokens are random, stored hashed, expire after five minutes, bind to a cart fingerprint and user, and are consumed with a conditional update. Genie does not expose place_order to the LLM; the application handles explicit confirmation. External MCP clients must obtain consent themselves.

Order status is simulated from elapsed time: PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED. Cancellation is allowed before PREPARING. Status is advanced on tracking requests. ETA uses haversine distance from a city centre at an assumed 20 km/h plus preparation time. Address geocoding and background push are future improvements.

SQLite is intended for local development; use PostgreSQL with migrations and stronger concurrency controls for production. In-memory agent state is single-process. Eval token issuance is intentionally enabled only in an isolated evaluation deployment.
