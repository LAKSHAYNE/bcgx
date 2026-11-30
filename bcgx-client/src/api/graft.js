// The one place the client talks to the backend. Every call goes over Graftcode.
//
// "@bcgx/graft" is a Vite alias (vite.config.js) for the generated Graft package
// installed from Graftcode Vision. Set GRAFT_PACKAGE in .env.local if Vision
// gives it a different name.
import {
  GraftConfig,
  AuthService,
  UserService,
  PermissionService,
  ProductService,
  PricingEngine,
} from "@bcgx/graft";

GraftConfig.host = import.meta.env.VITE_GRAFT_HOST || "ws://localhost/ws";

// Generated JS Grafts may camelCase property names; the UI uses the backend's snake_case.
const toSnake = (value) => {
  if (Array.isArray(value)) return value.map(toSnake);
  if (value && typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value).map(([k, v]) => [k.replace(/[A-Z]/g, (c) => "_" + c.toLowerCase()), toSnake(v)])
    );
  }
  return value;
};

const token = () => {
  const t = localStorage.getItem("token");
  if (!t) throw new Error("No authentication token found");
  return t;
};

const num = (v) => (v === "" || v === null || v === undefined ? null : Number(v));

export const api = {
  // Auth / users / permissions
  login: (email, password) => AuthService.login(email, password),
  isTokenValid: (t) => AuthService.isTokenValid(t),
  signup: async (name, email, password) => toSnake(await UserService.createUser(name, email, password)),
  addPermission: async (userId, permissionName) =>
    toSnake(await PermissionService.addPermission(token(), Number(userId), permissionName)),

  // Products
  listProducts: async () => toSnake(await ProductService.listProducts(token())),
  getProduct: async (id) => toSnake(await ProductService.getProduct(token(), id)),
  createProduct: async (p) =>
    toSnake(
      await ProductService.createProduct(
        token(),
        p.name,
        num(p.cost_price) ?? 0,
        num(p.selling_price) ?? 0,
        p.description || null,
        p.category || null,
        num(p.stock_available) ?? 0,
        num(p.units_sold) ?? 0,
        num(p.customer_rating),
        num(p.demand_forecast),
        num(p.optimized_price)
      )
    ),
  deleteProduct: (id) => ProductService.deleteProduct(token(), id),
  demandForecast: async (productNames) => toSnake(await ProductService.demandForecast(token(), productNames)),

  // Pure pricing math (no auth)
  calculateForecast: (unitsSold, sellingPrice, stockAvailable, months = 1) =>
    PricingEngine.calculateForecast(unitsSold, sellingPrice, stockAvailable, months),
  optimizePrice: (demandForecast, currentPrice) => PricingEngine.optimizePrice(demandForecast, currentPrice),
};

export default api;
