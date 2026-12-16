// The one place the client talks to the backend. Every call goes over Graftcode.
//
// "@shelfprice/graft" is a Vite alias (vite.config.js) for the generated Graft package
// installed from Graftcode Vision. Set GRAFT_PACKAGE in .env.local if Vision
// gives it a different name.
import {
  GraftConfig,
  AuthService,
  UserService,
  PermissionService,
  ProductService,
  PricingEngine,
} from "@shelfprice/graft";

GraftConfig.host = import.meta.env.VITE_GRAFT_HOST || "ws://localhost/ws";

// Data classes come back as references to objects living in the Gateway's Python
// runtime (no JS getters), so read the fields we need and build plain objects.
// Field names are the Python (snake_case) names, which the UI already uses.
const FIELDS = {
  product: [
    "product_id", "name", "description", "cost_price", "selling_price", "category",
    "stock_available", "units_sold", "customer_rating", "demand_forecast", "optimized_price",
  ],
  user: ["id", "name", "email", "created_at", "updated_at"],
  permission: ["id", "user_id", "permission_name", "created_at"],
};

const readFields = async (obj, fields) => {
  if (!obj?.instance) return obj; // already plain
  const entries = await Promise.all(
    fields.map(async (f) => [f, (await obj.instance.getInstanceField(f).execute()).getValue()])
  );
  return Object.fromEntries(entries);
};

const plain = (kind) => async (value) => {
  const v = await value;
  return Array.isArray(v)
    ? Promise.all(v.map((o) => readFields(o, FIELDS[kind])))
    : readFields(v, FIELDS[kind]);
};
const asProduct = plain("product");
const asUser = plain("user");
const asPermission = plain("permission");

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
  signup: (name, email, password) => asUser(UserService.createUser(name, email, password)),
  addPermission: (userId, permissionName) =>
    asPermission(PermissionService.addPermission(token(), Number(userId), permissionName)),

  // Products
  listProducts: () => asProduct(ProductService.listProducts(token())),
  getProduct: (id) => asProduct(ProductService.getProduct(token(), id)),
  createProduct: (p) =>
    asProduct(
      ProductService.createProduct(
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
  demandForecast: (productNames) => asProduct(ProductService.demandForecast(token(), productNames)),

  // Pure pricing math (no auth)
  calculateForecast: (unitsSold, sellingPrice, stockAvailable, months = 1) =>
    PricingEngine.calculateForecast(unitsSold, sellingPrice, stockAvailable, months),
  optimizePrice: (demandForecast, currentPrice) => PricingEngine.optimizePrice(demandForecast, currentPrice),
};

export default api;
