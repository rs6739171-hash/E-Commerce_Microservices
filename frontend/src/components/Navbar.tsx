import { useState } from "react";
import { Menu, Search, ShoppingBag, User } from "lucide-react";
import { Drawer } from "./ui/Drawer";

export type AppView =
  | "storefront"
  | "catalog"
  | "orders"
  | "checkout"
  | "seller"
  | "partner"
  | "admin";

interface NavbarProps {
  activeView: AppView;
  onNavigate: (view: AppView) => void;
  cartCount: number;
  adminPendingRefunds?: number;
  onOpenCart: () => void;
  onOpenSearch: () => void;
}

const NAV_LINKS: { id: AppView; label: string }[] = [
  { id: "storefront", label: "Storefront" },
  { id: "catalog", label: "Catalog" },
  { id: "orders", label: "Orders & Track" },
  { id: "seller", label: "Seller" },
  { id: "partner", label: "Partner" },
  { id: "admin", label: "Admin" },
];

export function Navbar({
  activeView,
  onNavigate,
  cartCount,
  adminPendingRefunds = 0,
  onOpenCart,
  onOpenSearch,
}: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-[#E5E7EB] bg-[#FAF9F6]/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-full p-2 text-[#111827] hover:bg-black/5 lg:hidden cursor-pointer"
            >
              <Menu size={20} />
            </button>
            <button
              type="button"
              onClick={() => onNavigate("storefront")}
              className="font-editorial text-2xl font-normal tracking-tight text-[#111827] cursor-pointer"
            >
              Shoply
            </button>
          </div>

          <nav
            aria-label="Primary navigation"
            className="hidden items-center gap-1 lg:flex"
          >
            {NAV_LINKS.map((link) => {
              const active = activeView === link.id;
              return (
                <button
                  key={link.id}
                  type="button"
                  onClick={() => onNavigate(link.id)}
                  className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-sm transition-colors cursor-pointer ${
                    active
                      ? "bg-[#2F4F4F] text-white font-medium"
                      : "text-[#6B7280] hover:text-[#111827] hover:bg-black/5"
                  }`}
                >
                  <span>{link.label}</span>
                  {link.id === "admin" && adminPendingRefunds > 0 && (
                    <span
                      title={`${adminPendingRefunds} pending refund approval(s)`}
                      className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-amber-500 px-1.5 text-[10px] font-bold text-white tabular-nums"
                    >
                      {adminPendingRefunds}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onOpenSearch}
              className="inline-flex items-center gap-2 rounded-full border border-[#E5E7EB] bg-white px-3 py-1.5 text-xs text-[#6B7280] hover:border-[#2F4F4F]/40 hover:text-[#111827] cursor-pointer"
            >
              <Search size={14} />
              <span className="hidden sm:inline">Search</span>
              <kbd className="hidden rounded border border-[#E5E7EB] bg-[#FAF9F6] px-1.5 py-0.5 text-[10px] font-medium text-[#6B7280] md:inline">
                ⌘K
              </kbd>
            </button>

            <button
              type="button"
              onClick={() => onNavigate("orders")}
              aria-label="Account and Orders"
              className="rounded-full border border-[#E5E7EB] bg-white p-2 text-[#111827] hover:border-[#2F4F4F]/40 cursor-pointer"
            >
              <User size={16} />
            </button>

            <button
              type="button"
              onClick={onOpenCart}
              aria-label="Open shopping bag"
              className="relative inline-flex items-center gap-2 rounded-full bg-[#2F4F4F] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-[#1F3636] cursor-pointer"
            >
              <ShoppingBag size={15} />
              <span className="tabular-nums">{cartCount}</span>
            </button>
          </div>
        </div>
      </header>

      <Drawer
        open={mobileOpen}
        onClose={() => setMobileOpen(false)}
        title="Shoply"
        side="left"
      >
        <div className="flex flex-col gap-1">
          {NAV_LINKS.map((link) => (
            <button
              key={link.id}
              type="button"
              onClick={() => {
                onNavigate(link.id);
                setMobileOpen(false);
              }}
              className={`rounded-xl px-4 py-3 text-left text-sm font-medium cursor-pointer ${
                activeView === link.id
                  ? "bg-[#2F4F4F] text-white"
                  : "text-[#111827] hover:bg-[#FAF9F6]"
              }`}
            >
              {link.label}
            </button>
          ))}
        </div>
      </Drawer>
    </>
  );
}
