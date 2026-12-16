# ShelfPrice over Graftcode

The whole backend is now a set of plain Python service classes (`app/services/`).
They are served two ways from the same code: FastAPI (REST) and Graftcode Gateway.

### Architecture

```mermaid
flowchart LR
    subgraph Callers
        UI["React client<br/>src/api/graft.js"]
        SVC["Other services<br/>Node / Java / .NET / PHP / Ruby / Python"]
        AI["AI agents<br/>MCP tools"]
        REST["REST clients<br/>Swagger :8000/docs"]
    end

    subgraph Client_side["Generated Graft package"]
        PKG["@graft/... npm package<br/>typed AuthService, ProductService, ..."]
    end

    subgraph Gateway_container["Docker: graft/Dockerfile"]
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

### A call end to end (React → forecast)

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

### How the pieces fit

1. **`app/services/`** holds all business logic as plain classes with static methods.
   Arguments and return values are primitives or the dataclasses in `dto.py`.
2. **`app/routes/`** (FastAPI) and **`graft/shelfprice_services.py`** (Graftcode) both just delegate
   to those classes, so REST and Graft behave the same.
3. **Graftcode Gateway** (`gg --modules ./shelfprice-services/`) reads the entry module and serves
   every public method over WebSocket and MCP. It also generates typed packages for each language.
4. **The React client** installs the generated npm package. It reaches it through the
   `@shelfprice/graft` Vite alias, and every call goes through `src/api/graft.js`.
5. **Auth.** The JWT from `AuthService.login` is passed as the first argument to protected methods.

| Graft class | Methods | Auth |
|---|---|---|
| `AuthService` | `login(email, password) -> token`, `is_token_valid(token)` | none |
| `UserService` | `create_user(name, email, password)` | none |
| `PermissionService` | `add_permission(token, user_id, permission_name)` | JWT of a user who holds `ADMIN` (checked in the DB) |
| `ProductService` | `list_products`, `get_product`, `create_product`, `update_product`, `delete_product`, `demand_forecast` | JWT as first arg `token` |
| `PricingEngine` | `calculate_forecast`, `optimize_price` | none (pure math) |

## 1. Run the Gateway

From `ShelfPrice-fastAPI/` (needs `.env` with `DATABASE_URL` and `JWT_SECRET_KEY`; if
Postgres is on your machine, use `host.docker.internal` instead of `localhost` in the URL):

```bash
docker build -f graft/Dockerfile -t shelfprice-graft .
docker run -d -p 80:80 --env-file .env --name shelfprice_graft shelfprice-graft
```

Open **http://localhost/GV** (Graftcode Vision) to see every method, try them, and
copy each language's install command.

## 2. Connect the React client

```bash
cd ShelfPrice-client
# paste the npm install command from Vision → npm tab, e.g.
npm install --registry https://grft.dev/<id>__free @graft/<package-name>
cp .env.example .env.local   # set GRAFT_PACKAGE to <package-name> if it differs
npm run dev
```

All backend calls go through `src/api/graft.js`; the pages no longer use HTTP.
`@shelfprice/graft` is a Vite alias, so the package name lives only in `.env.local`.

> The free local Gateway may change its registry id on restart. A free Project Key
> (portal.graftcode.com, then `-e GC_PROJECT_KEY=...`) gives a stable URL.

## 3. FastAPI still works

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Same behaviour as before. Routes now just call the services; `ServiceError`s map to 401/404/422.

## Things to know

- **Security.** Graftcode does no auth or TLS of its own; each service method checks the
  JWT passed to it. Granting permissions (`add_permission`, `POST /permissions/`) requires
  the caller to hold `ADMIN` *right now* in the database, so a stale token can't keep
  admin rights after they're revoked. Use `wss://` behind TLS before exposing port 80.
- **First admin.** Nobody can grant `ADMIN` until an admin exists. Sign up, then run:

  ```bash
  python -m app.scripts.grant_admin you@example.com              # local
  docker exec shelfprice_graft python -m app.scripts.grant_admin you@example.com
  ```

  Log in again afterwards so the client's token carries `ADMIN`, which unlocks the Permissions page.
- **Types.** Methods only take and return primitives and the data classes declared in
  `shelfprice_services.py`. They mirror `app/services/dto.py`, but are declared here so that
  they're generated into the same Graft package. Graftcode rejects SQLAlchemy, Decimal and
  datetime types (HTTP 422 on package generation).
- **Verified against Graftcode Gateway 1.5.2.** See "Reproducible smoke test" in the root
  README, plus `docker-compose.yml` and `ShelfPrice-client/e2e/`.
