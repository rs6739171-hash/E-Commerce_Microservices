import type {
  AdminDashboard,
  AssistantChatResponse,
  DeliveryPartner,
  DeliveryPartnerCreate,
  DeliveryPartnerUpdate,
  Product,
  ProductCreate,
  ProductEvent,
  ProductUpdate,
  RefundRequest,
  Review,
  Seller,
  SellerCreate,
  TagName,
  TokenResponse,
} from "../types/api";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const WS_BASE_URL = API_BASE_URL.startsWith("http")
  ? API_BASE_URL.replace(/^http/, "ws")
  : `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}`;

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit & { token?: string | null } = {}
): Promise<T> {
  const { token, headers, ...rest } = options;
  const mergedHeaders = new Headers(headers);
  if (token) {
    mergedHeaders.set("Authorization", `Bearer ${token}`);
  }
  if (
    rest.body &&
    !(rest.body instanceof URLSearchParams) &&
    !mergedHeaders.has("Content-Type")
  ) {
    mergedHeaders.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    headers: mergedHeaders,
  });

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const detail =
      typeof data === "object" && data !== null && "detail" in data
        ? String((data as { detail: unknown }).detail)
        : `Request failed (${response.status})`;
    throw new ApiError(response.status, detail);
  }
  return data as T;
}

function oauthForm(email: string, password: string): URLSearchParams {
  const params = new URLSearchParams();
  params.set("username", email);
  params.set("password", password);
  return params;
}

export const api = {
  // Public product & tracking
  getProduct: (id: string) => request<Product>(`/${encodeURIComponent(id)}`),
  getProductTimeline: (id: string) =>
    request<ProductEvent[]>(`/products/${encodeURIComponent(id)}/timeline`),
  getProductsByTag: (tagName: TagName) =>
    request<Product[]>(`/products/tag?tag_name=${encodeURIComponent(tagName)}`),
  addTag: (id: string, tagName: TagName) =>
    request<Product>(
      `/products/tag?id=${encodeURIComponent(id)}&tag_name=${encodeURIComponent(tagName)}`,
      { method: "POST" }
    ),
  removeTag: (id: string, tagName: TagName) =>
    request<Product>(
      `/products/tag?id=${encodeURIComponent(id)}&tag_name=${encodeURIComponent(tagName)}`,
      { method: "DELETE" }
    ),

  // Seller
  sellerSignup: (payload: SellerCreate) =>
    request<Seller>("/seller/signup", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  sellerLogin: (email: string, password: string) =>
    request<TokenResponse>("/seller/login", {
      method: "POST",
      body: oauthForm(email, password),
    }),
  sellerGoogleLogin: (credential: string) =>
    request<TokenResponse>("/seller/google-login", {
      method: "POST",
      body: JSON.stringify({ credential }),
    }),
  sellerForgotPassword: (email: string) =>
    request<{ detail: string }>(
      `/seller/forgot_password?email=${encodeURIComponent(email)}`
    ),
  sellerDashboard: (token: string) =>
    request<Seller>("/seller/dashboard", { token }),
  sellerLogout: (token: string) =>
    request<null>("/seller/logout", { token }),
  createProduct: (token: string, payload: ProductCreate) =>
    request<Product>("/products", {
      method: "POST",
      token,
      body: JSON.stringify(payload),
    }),
  deleteProduct: (token: string, id: string) =>
    request<{ details: string }>(
      `/products/?id=${encodeURIComponent(id)}`,
      { method: "DELETE", token }
    ),

  // Delivery Partner
  partnerSignup: (payload: DeliveryPartnerCreate) =>
    request<DeliveryPartner>("/partner/signup", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  partnerLogin: (email: string, password: string) =>
    request<TokenResponse>("/partner/login", {
      method: "POST",
      body: oauthForm(email, password),
    }),
  partnerGoogleLogin: (credential: string) =>
    request<TokenResponse>("/partner/google-login", {
      method: "POST",
      body: JSON.stringify({ credential }),
    }),
  partnerForgotPassword: (email: string) =>
    request<{ detail: string }>(
      `/partner/forgot_password?email=${encodeURIComponent(email)}`
    ),
  partnerDashboard: (token: string) =>
    request<DeliveryPartner>("/partner/dashboard", { token }),
  partnerUpdateProfile: (token: string, payload: DeliveryPartnerUpdate) =>
    request<DeliveryPartner>("/partner/profile", {
      method: "PATCH",
      token,
      body: JSON.stringify(payload),
    }),
  partnerLogout: (token: string) =>
    request<{ detail: string }>("/partner/logout", { token }),
  updateProductStatus: (token: string, id: string, payload: ProductUpdate) =>
    request<Product>(`/products?id=${encodeURIComponent(id)}`, {
      method: "PATCH",
      token,
      body: JSON.stringify(payload),
    }),

  // Admin
  adminLogin: (email: string, password: string) =>
    request<TokenResponse>("/admin/login", {
      method: "POST",
      body: oauthForm(email, password),
    }),
  adminGoogleLogin: (credential: string) =>
    request<TokenResponse>("/admin/google-login", {
      method: "POST",
      body: JSON.stringify({ credential }),
    }),
  adminLogout: (token: string) =>
    request<{ detail: string }>("/admin/logout", { token }),
  adminDashboard: (token: string) =>
    request<AdminDashboard>("/admin/dashboard", { token }),
  adminProducts: (token: string) =>
    request<Product[]>("/admin/products", { token }),
  adminSellers: (token: string) =>
    request<Seller[]>("/admin/sellers", { token }),
  adminPartners: (token: string) =>
    request<DeliveryPartner[]>("/admin/partners", { token }),
  adminReviews: (token: string) =>
    request<Review[]>("/admin/reviews", { token }),
  adminRefundRequests: (token: string) =>
    request<RefundRequest[]>("/admin/refund-requests", { token }),
  adminDecideRefund: (
    token: string,
    refundRequestId: string,
    approved: boolean,
    managerNote = ""
  ) =>
    request<{ decision: string; order_id: string }>(
      `/admin/refund-requests/${encodeURIComponent(refundRequestId)}/decide`,
      {
        method: "POST",
        token,
        body: JSON.stringify({ approved, manager_note: managerNote }),
      }
    ),

  // AI Customer Support Assistant
  assistantChat: (
    message: string,
    threadId?: string | null,
    customerId = "storefront-user"
  ) =>
    request<AssistantChatResponse>("/assistant/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        thread_id: threadId ?? null,
        customer_id: customerId,
      }),
    }),
};
