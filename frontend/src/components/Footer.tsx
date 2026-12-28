import { ExternalLink } from "lucide-react";
import { API_BASE_URL } from "../api/client";
import type { AppView } from "./Navbar";

interface FooterProps {
  onNavigate: (view: AppView) => void;
}

export function Footer({ onNavigate }: FooterProps) {
  return (
    <footer className="mt-16 border-t border-[#E5E7EB] bg-white/70">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 md:grid-cols-12">
          <div className="md:col-span-5">
            <div className="font-editorial text-2xl text-[#111827]">
              Shoply
            </div>
            <p className="mt-2 max-w-sm text-sm leading-relaxed text-[#6B7280]">
              Editorial commerce and real-time logistics platform connecting
              verified sellers, local delivery partners, and live WebSocket
              shipment tracking.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 md:col-span-7">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#111827]">
                Commerce
              </h3>
              <ul className="mt-3 space-y-2 text-sm text-[#6B7280]">
                <li>
                  <button
                    type="button"
                    onClick={() => onNavigate("storefront")}
                    className="hover:text-[#2F4F4F] cursor-pointer"
                  >
                    Storefront
                  </button>
                </li>
                <li>
                  <button
                    type="button"
                    onClick={() => onNavigate("catalog")}
                    className="hover:text-[#2F4F4F] cursor-pointer"
                  >
                    Catalog
                  </button>
                </li>
                <li>
                  <button
                    type="button"
                    onClick={() => onNavigate("orders")}
                    className="hover:text-[#2F4F4F] cursor-pointer"
                  >
                    Orders & Tracking
                  </button>
                </li>
              </ul>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#111827]">
                Portals
              </h3>
              <ul className="mt-3 space-y-2 text-sm text-[#6B7280]">
                <li>
                  <button
                    type="button"
                    onClick={() => onNavigate("seller")}
                    className="hover:text-[#2F4F4F] cursor-pointer"
                  >
                    Seller Dashboard
                  </button>
                </li>
                <li>
                  <button
                    type="button"
                    onClick={() => onNavigate("partner")}
                    className="hover:text-[#2F4F4F] cursor-pointer"
                  >
                    Delivery Partner
                  </button>
                </li>
                <li>
                  <button
                    type="button"
                    onClick={() => onNavigate("admin")}
                    className="hover:text-[#2F4F4F] cursor-pointer"
                  >
                    Store Admin
                  </button>
                </li>
              </ul>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#111827]">
                Platform
              </h3>
              <ul className="mt-3 space-y-2 text-sm text-[#6B7280]">
                <li>
                  <a
                    href={`${API_BASE_URL}/docs`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 hover:text-[#2F4F4F]"
                  >
                    Swagger API Docs <ExternalLink size={12} />
                  </a>
                </li>
                <li>
                  <a
                    href={`${API_BASE_URL}/redoc`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 hover:text-[#2F4F4F]"
                  >
                    ReDoc Reference <ExternalLink size={12} />
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-wrap items-center justify-between gap-4 border-t border-[#E5E7EB] pt-6 text-xs text-[#6B7280]">
          <span>© {new Date().getFullYear()} Shoply E-Commerce Microservices.</span>
          <span>FastAPI • PostgreSQL • Redis • Celery • WebSockets</span>
        </div>
      </div>
    </footer>
  );
}
