# Twiggy Genie architecture

## Request paths

```mermaid
flowchart TD
    UI[Browser] --> Chat[Local chat API]
    Chat --> Controller[Rule-based controller]
    Controller --> Tools[Commerce dispatcher]
    Client[MCP client] --> Auth[Bearer middleware]
    Auth --> MCP[FastMCP]
    MCP --> Tools
    UI --> REST[Cart and order REST API]
    REST --> Tools
    Tools --> Services[Commerce and confirmation services]
    Services --> DB[(SQLite or PostgreSQL)]
```

The browser sends messages to `POST /api/local/chat`. The controller calls the shared Python dispatcher directly. External MCP clients use Streamable HTTP at `/mcp`. The optional Gemini route is separate from the demonstrated local workflow.

## State and ownership

| State | Storage and lifetime |
|---|---|
| Login token and conversation ID | Browser session storage. The server validates the bearer token before resolving the user. |
| Filters, recommendations and pending actions | Server memory keyed by user and conversation. A per-conversation lock serializes turns in one process. |
| Restaurant and dish data | Seeded database rows. Menu descriptions are excluded from the structured restaurant response. |
| Cart and cart items | One account cart shared across conversations, restricted to one restaurant. |
| Order history and confirmations | Database records scoped to the authenticated user. Orders retain an item snapshot. |

The per-conversation lock does not serialize all account activity across tabs or separate MCP sessions. Restarting the process loses chat memory. The next chat should restate dietary and budget preferences.

## Search and checkout

Search extracts constraints and filters restaurants before checking individual dishes. Ranking favours higher ratings, lower ETA and lower price. ETA uses city-centre distance and preparation time. It does not model traffic or street routing. Category rules depend on the supplied catalogue. Allergen checks depend on declared metadata and cannot account for kitchen cross-contact.

The local checkout handler rechecks conversation filters. The commerce service checks account restrictions and the request budget. The local and external paths share the following confirmation protocol.

```mermaid
flowchart TD
    P[Preview cart] --> A[First approval]
    A --> V[Validate user, token, expiry and cart]
    V --> Q{Above ₹2,000?}
    Q -->|No| O[Create order and clear cart]
    Q -->|Yes| T[Consume first token and issue challenge]
    T --> B[Second approval with new token]
    B --> R[Revalidate and consume token]
    R --> O
```

A changed cart invalidates the preview. Tokens are hashed, expire after five minutes and are conditionally consumed to prevent reuse. A challenge retains the original expiry. The service enforces separate calls. The client is responsible for obtaining each human approval.

## Operational limits

- Tracking advances the simulated lifecycle on status reads. Cancellation is restricted to the first two stages.
- Conversation memory is process-local. Horizontal scaling requires shared state and account-level concurrency controls.
- The rule-based agent handles a limited vocabulary. Quantity, named restaurants and exclusions should be checked against real user phrasing.
- The service regression suite uses an isolated database and a lightweight memory fixture. The API suite checks the application and reports unresolved semantic cases for review. Neither suite substitutes for remote MCP tool execution.
