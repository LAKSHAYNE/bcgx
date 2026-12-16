# ShelfPrice client

The client talks to the backend only through **Graftcode**. Every call goes through
`src/api/graft.js`, which uses the generated Graft package; there are no REST calls.

```mermaid
flowchart LR
    Pages["pages / components"] --> API["src/api/graft.js"]
    API --> PKG["@shelfprice/graft (Vite alias)<br/>= generated @graft/... package"]
    PKG -- "WebSocket (VITE_GRAFT_HOST)" --> GG["Graftcode Gateway<br/>ShelfPrice-fastAPI/graft"]
    GG --> SVC["app/services (Python)"]
```

## Setup

1. Start the Gateway (see `ShelfPrice-fastAPI/graft/README.md`).
2. Open http://localhost/GV, copy the **npm** install command and run it here.
3. `cp .env.example .env.local`. Set `GRAFT_PACKAGE` to the package name shown in Vision,
   and `VITE_GRAFT_HOST` to the Gateway's ws/wss URL.
4. `npm install && npm run dev`

---

# React + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Babel](https://babeljs.io/) for Fast Refresh
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/) for Fast Refresh

## Expanding the ESLint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and [`typescript-eslint`](https://typescript-eslint.io) in your project.
