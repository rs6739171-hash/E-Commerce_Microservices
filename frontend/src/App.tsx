import { useCallback, useEffect, useState } from "react";
import { MessageCircle } from "lucide-react";
import { Toaster, toast } from "sonner";
import { api } from "./api/client";
import { AdminPortal } from "./components/AdminPortal";
import { CartDrawer } from "./components/CartDrawer";
import { CheckoutView } from "./components/CheckoutView";
import { CommandSearchModal } from "./components/CommandSearchModal";
import { Footer } from "./components/Footer";
import { Navbar, type AppView } from "./components/Navbar";
import { OrdersAndTrackView } from "./components/OrdersAndTrackView";
import { PartnerPortal } from "./components/PartnerPortal";
import { ProductDetailModal } from "./components/ProductDetailModal";
import { SellerPortal } from "./components/SellerPortal";
import { StorefrontCatalogView } from "./components/StorefrontCatalogView";
import { SupportChatDrawer } from "./components/SupportChatDrawer";
import type { OrderRecord, Product, UserRole } from "./types/api";
import type { CartItem } from "./types/store";

export function App() {
  const [view, setView] = useState<AppView>("storefront");
  const [products, setProducts] = useState<Product[]>([]);
  const [loadingCatalog, setLoadingCatalog] = useState(true);

  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [cartOpen, setCartOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [supportOpen, setSupportOpen] = useState(false);

  const [cart, setCart] = useState<CartItem[]>(() => {
    try {
      const raw = localStorage.getItem("shoply_cart");
      return raw ? (JSON.parse(raw) as CartItem[]) : [];
    } catch {
      return [];
    }
  });

  const [orders, setOrders] = useState<OrderRecord[]>([]);
  const [loadingOrders, setLoadingOrders] = useState(false);
  const [adminPendingRefunds, setAdminPendingRefunds] = useState(0);

  const [customerToken, setCustomerToken] = useState<string | null>(() =>
    localStorage.getItem("shoply_customer_token")
  );
  const [sellerToken, setSellerToken] = useState<string | null>(() =>
    localStorage.getItem("shoply_seller_token")
  );
  const [partnerToken, setPartnerToken] = useState<string | null>(() =>
    localStorage.getItem("shoply_partner_token")
  );
  const [adminToken, setAdminToken] = useState<string | null>(() =>
    localStorage.getItem("shoply_admin_token")
  );

  useEffect(() => {
    localStorage.setItem("shoply_cart", JSON.stringify(cart));
  }, [cart]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const loadCatalog = useCallback(async () => {
    setLoadingCatalog(true);
    try {
      const data = await api.listProducts({ limit: 100, sort: "newest" });
      setProducts(data);
    } catch {
      setProducts([]);
    } finally {
      setLoadingCatalog(false);
    }
  }, []);

  const loadCustomerOrders = useCallback(async (token: string) => {
    setLoadingOrders(true);
    try {
      const rows = await api.customerOrders(token);
      setOrders(rows);
    } catch {
      setOrders([]);
    } finally {
      setLoadingOrders(false);
    }
  }, []);

  useEffect(() => {
    void loadCatalog();
  }, [loadCatalog]);

  useEffect(() => {
    if (!customerToken) {
      setOrders([]);
      return;
    }
    void loadCustomerOrders(customerToken);
  }, [customerToken, loadCustomerOrders]);

  useEffect(() => {
    if (!adminToken) {
      setAdminPendingRefunds(0);
      return;
    }
    api
      .adminDashboard(adminToken)
      .then((dash) => setAdminPendingRefunds(dash.pending_refund_requests ?? 0))
      .catch(() => setAdminPendingRefunds(0));
  }, [adminToken]);

  const notify = useCallback((type: "success" | "error", msg: string) => {
    if (type === "success") toast.success(msg);
    else toast.error(msg);
  }, []);

  const handleAddToCart = useCallback((product: Product, quantity = 1) => {
    setCart((prev) => {
      const existing = prev.find((i) => i.product.id === product.id);
      if (existing) {
        return prev.map((i) =>
          i.product.id === product.id
            ? { ...i, quantity: Math.min(product.stock, i.quantity + quantity) }
            : i
        );
      }
      return [...prev, { product, quantity }];
    });
    toast.success(`Added ${product.name} to bag`);
  }, []);

  const handleUpdateQty = useCallback((productId: string, delta: number) => {
    setCart((prev) =>
      prev
        .map((item) =>
          item.product.id === productId
            ? { ...item, quantity: item.quantity + delta }
            : item
        )
        .filter((item) => item.quantity > 0)
    );
  }, []);

  const handleRemoveFromCart = useCallback((productId: string) => {
    setCart((prev) => {
      const target = prev.find((i) => i.product.id === productId);
      if (target) toast.success(`Removed ${target.product.name}`);
      return prev.filter((i) => i.product.id !== productId);
    });
  }, []);

  const updateCustomerToken = useCallback((t: string | null) => {
    setCustomerToken(t);
    if (t) localStorage.setItem("shoply_customer_token", t);
    else localStorage.removeItem("shoply_customer_token");
  }, []);

  const updateSellerToken = useCallback((t: string | null) => {
    setSellerToken(t);
    if (t) localStorage.setItem("shoply_seller_token", t);
    else localStorage.removeItem("shoply_seller_token");
  }, []);

  const updatePartnerToken = useCallback((t: string | null) => {
    setPartnerToken(t);
    if (t) localStorage.setItem("shoply_partner_token", t);
    else localStorage.removeItem("shoply_partner_token");
  }, []);

  const updateAdminToken = useCallback((t: string | null) => {
    setAdminToken(t);
    if (t) localStorage.setItem("shoply_admin_token", t);
    else localStorage.removeItem("shoply_admin_token");
  }, []);

  // Derive the active chat identity from the current portal or logged-in Customer session
  let chatAuthToken: string | null = null;
  let chatAuthRole: UserRole | null = null;
  if (view === "partner" && partnerToken) {
    chatAuthToken = partnerToken;
    chatAuthRole = "partner";
  } else if (view === "seller" && sellerToken) {
    chatAuthToken = sellerToken;
    chatAuthRole = "seller";
  } else if (view === "admin" && adminToken) {
    chatAuthToken = adminToken;
    chatAuthRole = "admin";
  } else if (customerToken) {
    chatAuthToken = customerToken;
    chatAuthRole = "customer";
  } else if (adminToken) {
    chatAuthToken = adminToken;
    chatAuthRole = "admin";
  } else if (sellerToken) {
    chatAuthToken = sellerToken;
    chatAuthRole = "seller";
  } else if (partnerToken) {
    chatAuthToken = partnerToken;
    chatAuthRole = "partner";
  }

  const cartCount = cart.reduce((sum, i) => sum + i.quantity, 0);

  return (
    <div className="flex min-h-screen flex-col bg-[#FAF9F6] text-[#111827]">
      <Toaster position="bottom-right" richColors />

      <Navbar
        activeView={view}
        onNavigate={setView}
        cartCount={cartCount}
        adminPendingRefunds={adminPendingRefunds}
        onOpenCart={() => setCartOpen(true)}
        onOpenSearch={() => setSearchOpen(true)}
      />

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 lg:px-8 lg:py-12">
        {(view === "storefront" || view === "catalog") && (
          <StorefrontCatalogView
            mode={view}
            products={products}
            loading={loadingCatalog}
            onSelectProduct={setSelectedProduct}
            onQuickAdd={(p) => handleAddToCart(p, 1)}
            onNavigateCatalog={() => setView("catalog")}
            onNavigateTrack={() => setView("orders")}
            onNavigateSeller={() => setView("seller")}
          />
        )}

        {view === "checkout" && (
          <CheckoutView
            items={cart}
            customerToken={customerToken}
            onCustomerTokenChange={updateCustomerToken}
            onNotify={notify}
            onCompleteOrder={(created) => {
              setOrders((prev) => [...created, ...prev]);
              setCart([]);
              void loadCatalog();
              setView("orders");
            }}
            onBackToCatalog={() => setView("catalog")}
          />
        )}

        {view === "orders" && (
          <OrdersAndTrackView
            customerToken={customerToken}
            onCustomerTokenChange={updateCustomerToken}
            orders={orders}
            loadingOrders={loadingOrders}
            onNotify={notify}
            onBrowseCatalog={() => setView("catalog")}
          />
        )}

        {view === "seller" && (
          <SellerPortal
            token={sellerToken}
            onTokenChange={updateSellerToken}
            onNotify={notify}
            onCatalogChanged={() => void loadCatalog()}
          />
        )}

        {view === "partner" && (
          <PartnerPortal
            token={partnerToken}
            onTokenChange={updatePartnerToken}
            onNotify={notify}
          />
        )}

        {view === "admin" && (
          <AdminPortal
            token={adminToken}
            onTokenChange={updateAdminToken}
            onNotify={notify}
            onPendingCountChange={setAdminPendingRefunds}
          />
        )}
      </main>

      <CommandSearchModal
        open={searchOpen}
        onClose={() => setSearchOpen(false)}
        products={products}
        onSelectProduct={setSelectedProduct}
      />

      <ProductDetailModal
        product={selectedProduct}
        onClose={() => setSelectedProduct(null)}
        onAddToCart={handleAddToCart}
      />

      <CartDrawer
        open={cartOpen}
        onClose={() => setCartOpen(false)}
        items={cart}
        onUpdateQty={handleUpdateQty}
        onRemove={handleRemoveFromCart}
        onCheckout={() => setView("checkout")}
        onBrowse={() => setView("catalog")}
      />

      <Footer onNavigate={setView} />

      <button
        type="button"
        onClick={() => setSupportOpen(true)}
        className="fixed bottom-6 right-6 z-40 inline-flex items-center gap-2 rounded-full bg-[#2F4F4F] px-4 py-3 text-sm font-medium text-white border border-[#1F3636] hover:bg-[#1F3636] cursor-pointer"
      >
        <MessageCircle size={16} /> Ask Support
      </button>

      <SupportChatDrawer
        open={supportOpen}
        onClose={() => setSupportOpen(false)}
        authToken={chatAuthToken}
        authRole={chatAuthRole}
        onRequestCustomerLogin={() => setView("orders")}
      />
    </div>
  );
}

export default App;
