# ShelfPrice: product pricing on Graftcode

ShelfPrice is a product management and pricing app: products, demand forecasting and price
optimisation, with login and admin permissions. It has a **React** client and a
**Python (FastAPI + SQLAlchemy)** backend.

This repo is mainly about **how we integrated [Graftcode](https://graftcode.com/)**, so the
client calls backend methods directly instead of going through hand-written REST endpoints.

| Folder | What it is |
|---|---|
| [`ShelfPrice-fastAPI/`](ShelfPrice-fastAPI/) | Python backend: shared service layer, FastAPI wrappers, Graftcode entry module and Gateway Dockerfile |
| [`ShelfPrice-client/`](ShelfPrice-client/) | React + Vite client that calls the backend only through the generated Graft package |

---

## What is Graftcode?

Graftcode is a cross-runtime communication layer. You write ordinary public methods
(the **receiver**), run them behind the **Graftcode Gateway** (`gg`), and any other
language installs a generated, strongly-typed package (a **Graft**) and calls those
methods as if they were local. No routes, controllers, DTO mapping or OpenAPI clients.
The Gateway also exposes every method as an **MCP tool** for AI agents, and serves a web UI,
**Graftcode Vision** (`/GV`), for browsing and testing methods and copying install commands.

## What it changed in ShelfPrice

| | Before | After |
|---|---|---|
| Business logic | Inside FastAPI route functions | Plain classes in `ShelfPrice-fastAPI/app/services/` |
| How React calls the backend | `axios` / `fetch` to hard-coded `http://127.0.0.1:8000/...` URLs | Typed method calls such as `ProductService.demandForecast(token, names)` through one file, `src/api/graft.js` |
| Contract between client and server | Pydantic schemas + hand-written JSON | Generated Graft package (typed, versioned) |
| Other consumers | Only HTTP clients | Any Graftcode-supported runtime (Node, Java, .NET, PHP, Ruby, Python) + AI agents over MCP |
| REST API | Primary | Still available, as thin wrappers over the same services |
| Permission grants | Open endpoint, anyone could grant `ADMIN` | Caller must hold `ADMIN` (checked in the DB) |

---

## Architecture

```mermaid
flowchart LR
    subgraph Callers
        UI["React client<br/>ShelfPrice-client/src/api/graft.js"]
        SVC["Other services<br/>Node / Java / .NET / PHP / Ruby / Python"]
        AI["AI agents<br/>MCP tools"]
        REST["REST clients<br/>Swagger :8000/docs"]
    end

    subgraph Client_side["Generated Graft package"]
        PKG["@graft/... npm package<br/>typed AuthService, ProductService, ..."]
    end

    subgraph Gateway_container["Docker: ShelfPrice-fastAPI/graft/Dockerfile"]
        GG["Graftcode Gateway (gg)<br/>ws :80, Vision at /GV"]
        ENTRY["graft/shelfprice_services.py<br/>entry module, thin delegates"]
    end

    subgraph FastAPI_app["FastAPI: uvicorn app.main:app"]
        ROUTES["app/routes/*<br/>thin REST wrappers"]
    end

    subgraph Core["app/services: single source of business logic"]
        AUTH["AuthService<br/>login, require_user"]
        USER["UserService"]
        PERM["PermissionService<br/>ADMIN required"]
        PROD["ProductService<br/>CRUD + demand_forecast"]
        PRICE["PricingEngine<br/>pure math"]
    end

    DB[("PostgreSQL<br/>users, permissions, products")]

    UI --> PKG
    SVC --> PKG
    PKG -- "Hypertube over WebSocket" --> GG
    AI -- MCP --> GG
    GG --> ENTRY
    REST -- HTTP --> ROUTES
    ENTRY --> Core
    ROUTES --> Core
    PROD --> PRICE
    PERM --> AUTH
    PROD --> AUTH
    Core --> DB
```

### One request, end to end (React → demand forecast)

```mermaid
sequenceDiagram
    autonumber
    participant UI as React page
    participant API as src/api/graft.js
    participant PKG as Graft npm package
    participant GG as Graftcode Gateway
    participant E as shelfprice_services.ProductService
    participant S as app.services.ProductService
    participant A as require_user (JWT)
    participant DB as PostgreSQL

    UI->>API: api.demandForecast(["Widget"])
    API->>PKG: ProductService.demandForecast(token, names)
    PKG->>GG: method call over ws://host/ws
    GG->>E: demand_forecast(token, names)
    E->>S: delegate
    S->>A: validate token
    alt invalid or expired
        A-->>UI: AuthError (401) rejected promise
    end
    S->>DB: SELECT products WHERE name IN (...)
    S->>S: PricingEngine.calculate_forecast / optimize_price
    S-->>GG: List[ProductData]
    GG-->>PKG: typed result
    PKG-->>API: objects (camelCase)
    API-->>UI: toSnake(...) → product_id, optimized_price, ...
```

### How the Graft package gets to the client

```mermaid
flowchart LR
    A["app/services/*.py"] --> B["graft/shelfprice_services.py"]
    B --> C["gg --modules ./shelfprice-services/<br/>analyses public classes"]
    C --> D["Graftcode Vision /GV<br/>generated packages per language"]
    D -- "npm install --registry grft.dev/..." --> E["ShelfPrice-client/node_modules/@graft/..."]
    E -- "Vite alias @shelfprice/graft" --> F["src/api/graft.js"]
```

---

## How we integrated it, step by step

### 1. Pulled business logic out of FastAPI (`ShelfPrice-fastAPI/app/services/`)

Graftcode exposes **plain public methods**. It can't use FastAPI's `Depends`, request
objects or Pydantic and SQLAlchemy types. So all logic moved into framework-free classes
with static methods:

| File | Responsibility |
|---|---|
| `auth_service.py` | `AuthService.login` (returns a JWT), `require_user(token)` used by every protected method |
| `user_service.py` | `UserService.create_user` |
| `permission_service.py` | `PermissionService.add_permission`; caller must hold `ADMIN` in the DB |
| `product_service.py` | `ProductService` CRUD + `demand_forecast` |
| `pricing.py` | `PricingEngine.calculate_forecast` / `optimize_price` (pure math) |
| `dto.py` | `ProductData`, `UserData`, `PermissionData`: dataclasses with **primitive fields only** (floats instead of `Decimal`, ISO strings instead of `datetime`), because Graftcode rejects framework types at package generation |
| `errors.py` | `ServiceError` → `AuthError` 401, `ForbiddenError` 403, `NotFoundError` 404, `ValidationError` 422 |

Each method opens its own DB session (`with SessionLocal() as db:`), so it runs the
same whether FastAPI or the Gateway calls it.

### 2. Kept FastAPI as a thin wrapper (`ShelfPrice-fastAPI/app/routes/`)

Routes just call the services. `app/main.py` registers one exception handler that turns
`ServiceError` into the right HTTP status. The REST API and Swagger behave as before.

### 3. Added a Graftcode entry module (`ShelfPrice-fastAPI/graft/`)

- **`shelfprice_services.py`** declares `AuthService`, `UserService`, `PermissionService`,
  `ProductService` and `PricingEngine` with typed signatures, each delegating to
  `app/services`. Declaring them here, rather than re-exporting, makes sure the Gateway's
  analyser sees them as members of this module.
- **`pyproject.toml`** names the module `shelfprice-services`. This becomes the Graft package name.
- **`Dockerfile`** installs `requirements.txt` and the Gateway (`gg`), copies `app/` and the entry
  module, then runs `gg --modules ./shelfprice-services/` on port 80.

### 4. Put auth into the method signatures

Graftcode has no auth layer, so the JWT is a normal argument. Every protected method
takes `token` first and calls `require_user(token)`. Granting permissions also re-checks
`ADMIN` **in the database**, so revoking admin takes effect immediately. A CLI,
`python -m app.scripts.grant_admin <email>`, creates the first admin, and it's not exposed
over REST or Graft.

### 5. Switched the React client to the Graft (`ShelfPrice-client/`)

- **`src/api/graft.js`** is the only file that talks to the backend. It sets
  `GraftConfig.host` from `VITE_GRAFT_HOST`, reads the token from `localStorage`, and wraps
  every Graft call. `toSnake()` converts camelCase properties from the generated JS
  package back to the `snake_case` the UI already uses.
- **`vite.config.js`** aliases `@shelfprice/graft` to the generated package name (`GRAFT_PACKAGE`
  env), so the name lives in one place.
- The login, signup, permissions, product list, add-product and forecast screens all call
  `api.*`. `axios` and every hard-coded URL were removed.

### Graft API surface

| Class | Methods | Auth |
|---|---|---|
| `AuthService` | `login(email, password) → token`, `is_token_valid(token)` | none |
| `UserService` | `create_user(name, email, password)` | none (sign-up) |
| `PermissionService` | `add_permission(token, user_id, permission_name)` | `ADMIN` |
| `ProductService` | `list_products`, `get_product`, `create_product`, `update_product`, `delete_product`, `demand_forecast` | JWT |
| `PricingEngine` | `calculate_forecast`, `optimize_price` | none (pure math) |

JS callers use camelCase (`demandForecast`), Python callers use snake_case, .NET callers use PascalCase.

---

## Running it

**Quickest:** run `docker compose up -d --build` from the repo root. It starts Postgres and the
Gateway on port 8080. Then follow the smoke test below.

**1. Backend services behind the Gateway (manual).** From `ShelfPrice-fastAPI/`, with a `.env` containing
`DATABASE_URL` and `JWT_SECRET_KEY`. If Postgres runs on your machine, use `host.docker.internal`
in the URL.

```bash
docker build -f graft/Dockerfile -t shelfprice-graft .
docker run -d -p 80:80 --env-file .env --name shelfprice_graft shelfprice-graft
```

Open **http://localhost/GV** to browse the methods and copy the npm install command.

**2. First admin.** After signing up a user:

```bash
docker exec shelfprice_graft python -m app.scripts.grant_admin you@example.com
```

**3. Client.** From `ShelfPrice-client/`:

```bash
npm install --registry https://grft.dev/<id>__free @graft/<package-name>   # exact command from Vision
cp .env.example .env.local      # set GRAFT_PACKAGE and VITE_GRAFT_HOST
npm install && npm run dev
```

**Optional: REST API.** From `ShelfPrice-fastAPI/`, run `pip install -r requirements.txt && uvicorn app.main:app --reload`.

> The free local Gateway may change its registry id on restart. A free Project Key from
> portal.graftcode.com (`-e GC_PROJECT_KEY=...`) gives a stable URL.

---

## Reproducible smoke test: catalogue lookup over a running Gateway

This proves the full path from the React UI to Postgres over Graftcode (Gateway 1.5.2):
sign in, open the catalogue, and `ProductService.listProducts()` returns a known
seeded product through the Gateway. FastAPI isn't running during the test.

```bash
# 1. Postgres + Gateway (Vision on http://localhost:8080/GV, WebSocket ws://localhost:8080/ws)
docker compose up -d --build
docker compose exec gateway python -m app.scripts.seed_demo     # local test account + known products

# 2. Client + generated Graft (the registry id changes on every Gateway restart; copy it from the logs)
cd ShelfPrice-client
npm ci
npm install --no-save --registry "$(docker compose logs gateway | grep -aoE 'https://grft.dev/[0-9a-f-]+__free' | tail -1)" @graft/pypi-shelfprice-services@1.0.0
printf 'VITE_GRAFT_HOST=ws://localhost:8080/ws\nGRAFT_PACKAGE=@graft/pypi-shelfprice-services\n' > .env.local

# 3. Run the test (uses local Google Chrome; PW_CHANNEL=chromium to use Playwright's build)
npm run test:e2e                         # assertions only
RECORD=1 npx playwright test             # same run, with on-screen captions + video in e2e/.results/
```

The test ([`ShelfPrice-client/e2e/graftcode-catalogue.spec.js`](ShelfPrice-client/e2e/graftcode-catalogue.spec.js)) asserts that:

- the Gateway's `/status` endpoint is OK;
- login goes through `AuthService.login` over the Gateway WebSocket;
- the catalogue shows **"Graftcode Demo Widget" at $49.99**;
- `list_products` was sent over `ws://localhost:8080/ws`;
- **no REST/HTTP API calls** were made.

It never logs the JWT or WebSocket payloads. It only checks frames for method names, and the
on-screen panel shows counts.

Expected output:

```
PASS: websocket=ws://localhost:8080/ws methods=login,list_products frames=71/71 restCalls=0
  1 passed
```

### What running it against a real Gateway turned up

Three fixes were needed. All are in this repo:

1. **Postgres driver.** SQLAlchemy 2.1 defaults `postgresql://` to `psycopg` (v3), so
   `requirements.txt` installs `psycopg[binary]`. Before the fix, importing the module failed
   inside the Gateway's analyser, which then reported *"Your service has not exposed any types"*.
2. **Returned data classes must be declared in the entry module.** If `ProductData` comes from
   `app.services.dto`, the generated npm package imports it from `@graft/pypi-app`, which the
   Gateway doesn't publish. They're now declared in `graft/shelfprice_services.py`. They're standalone
   rather than subclasses, because a same-name subclass generates `class X extends X` in JS.
3. **Returned objects are remote references.** The JS Graft returns proxies to the Python
   objects, so `src/api/graft.js` reads each field with
   `instance.getInstanceField(name).execute()` and builds plain objects for the UI.

---

## Status and caveats

- **Tested:**
  - against a running Graftcode Gateway with the smoke test above;
  - service layer and REST wrappers: an end-to-end test against SQLite covering auth, CRUD,
    forecasting, and the permission lockdown, including self-escalation attempts.
- **Per-field round trips.** Reading a returned object costs one call per field. That's
  fine for the catalogue, but a bulk method would be cheaper for large lists.
- **Security:** Graftcode doesn't provide TLS or auth. Use `wss://` behind TLS before
  exposing port 80 beyond localhost.
- **Pricing model:** with elasticity −1.2, `optimize_price` always picks the lowest price in
  its ±20% search range. This behaviour predates the Graftcode work.

More detail: [`ShelfPrice-fastAPI/graft/README.md`](ShelfPrice-fastAPI/graft/README.md) · [`ShelfPrice-client/README.md`](ShelfPrice-client/README.md)
