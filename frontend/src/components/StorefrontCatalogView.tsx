import { useMemo, useState } from "react";
import { ArrowRight, SlidersHorizontal } from "lucide-react";
import { ALL_TAGS, type Product, type TagName } from "../types/api";
import { Button } from "./ui/Button";
import { Drawer } from "./ui/Drawer";
import { ProductCard } from "./ui/ProductCard";
import { ProductCardSkeleton } from "./ui/Skeleton";

type SortOption = "featured" | "price_asc" | "price_desc" | "newest";

interface Props {
  mode: "storefront" | "catalog";
  products: Product[];
  loading: boolean;
  onSelectProduct: (product: Product) => void;
  onQuickAdd: (product: Product) => void;
  onNavigateCatalog: () => void;
  onNavigateTrack: () => void;
  onNavigateSeller: () => void;
}

export function StorefrontCatalogView({
  mode,
  products,
  loading,
  onSelectProduct,
  onQuickAdd,
  onNavigateCatalog,
  onNavigateTrack,
  onNavigateSeller,
}: Props) {
  const [selectedTag, setSelectedTag] = useState<TagName | "all">("all");
  const [maxPrice, setMaxPrice] = useState<number>(1000);
  const [inStockOnly, setInStockOnly] = useState(false);
  const [sortBy, setSortBy] = useState<SortOption>("featured");
  const [filterDrawerOpen, setFilterDrawerOpen] = useState(false);
  const [sidebarVisible, setSidebarVisible] = useState(true);

  const filtered = useMemo(() => {
    const list = products.filter((p) => {
      if (selectedTag !== "all" && !p.tags.some((t) => t.name === selectedTag)) {
        return false;
      }
      if (p.price > maxPrice) return false;
      if (inStockOnly && p.stock <= 0) return false;
      return true;
    });

    const sorted = [...list];
    if (sortBy === "price_asc") sorted.sort((a, b) => a.price - b.price);
    if (sortBy === "price_desc") sorted.sort((a, b) => b.price - a.price);
    if (sortBy === "newest") {
      sorted.sort(
        (a, b) =>
          new Date(b.estimated_delivery).getTime() -
          new Date(a.estimated_delivery).getTime()
      );
    }
    return sorted;
  }, [products, selectedTag, maxPrice, inStockOnly, sortBy]);

  const filterControls = (
    <div className="space-y-6">
      <div>
        <h3 className="text-xs font-semibold uppercase tracking-wider text-[#6B7280]">
          Category / Tag
        </h3>
        <div className="mt-3 flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => setSelectedTag("all")}
            className={`rounded-full border px-3 py-1 text-xs font-medium cursor-pointer ${
              selectedTag === "all"
                ? "border-[#2F4F4F] bg-[#2F4F4F] text-white"
                : "border-[#E5E7EB] bg-white text-[#111827] hover:bg-[#FAF9F6]"
            }`}
          >
            All
          </button>
          {ALL_TAGS.map((tag) => (
            <button
              key={tag}
              type="button"
              onClick={() => setSelectedTag(tag)}
              className={`rounded-full border px-3 py-1 text-xs font-medium cursor-pointer ${
                selectedTag === tag
                  ? "border-[#2F4F4F] bg-[#2F4F4F] text-white"
                  : "border-[#E5E7EB] bg-white text-[#111827] hover:bg-[#FAF9F6]"
              }`}
            >
              {tag.replace(/_/g, " ")}
            </button>
          ))}
        </div>
      </div>

      <div>
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#6B7280]">
            Max Price
          </h3>
          <span className="tabular-nums text-xs font-semibold text-[#111827]">
            ${maxPrice}
          </span>
        </div>
        <input
          type="range"
          min={10}
          max={1000}
          step={10}
          value={maxPrice}
          onChange={(e) => setMaxPrice(Number(e.target.value))}
          className="mt-3 w-full accent-[#2F4F4F]"
        />
      </div>

      <label className="flex items-center justify-between rounded-xl border border-[#E5E7EB] bg-white px-3.5 py-2.5 text-sm text-[#111827] cursor-pointer">
        <span>In stock only</span>
        <input
          type="checkbox"
          checked={inStockOnly}
          onChange={(e) => setInStockOnly(e.target.checked)}
          className="h-4 w-4 accent-[#2F4F4F]"
        />
      </label>

      <Button
        variant="secondary"
        size="sm"
        className="w-full"
        onClick={() => {
          setSelectedTag("all");
          setMaxPrice(1000);
          setInStockOnly(false);
        }}
      >
        Reset Filters
      </Button>
    </div>
  );

  const displayedProducts = mode === "storefront" ? filtered.slice(0, 8) : filtered;

  return (
    <div className="space-y-12">
      {mode === "storefront" && (
        <>
          <section className="grid overflow-hidden rounded-xl border border-[#E5E7EB] bg-white lg:grid-cols-12">
            <div className="flex flex-col justify-center p-8 sm:p-12 lg:col-span-7">
              <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[#2F4F4F]">
                Editorial Commerce
              </span>
              <h1 className="mt-3 font-editorial text-5xl leading-[1.05] text-[#111827] sm:text-6xl">
                Objects curated for quiet utility.
              </h1>
              <p className="mt-4 max-w-lg text-base leading-relaxed text-[#6B7280]">
                Direct-from-seller goods with real-time WebSocket milestone
                tracking and verified delivery partner routing.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-4">
                <Button size="lg" onClick={onNavigateCatalog}>
                  Shop Collection <ArrowRight size={16} />
                </Button>
                <button
                  type="button"
                  onClick={onNavigateTrack}
                  className="text-sm font-medium text-[#111827] underline underline-offset-4 hover:text-[#2F4F4F] cursor-pointer"
                >
                  Track an Order
                </button>
              </div>
            </div>

            <div className="flex min-h-[280px] flex-col justify-between border-t border-[#E5E7EB] bg-gradient-to-br from-[#EAE6DF] via-[#F4F1EA] to-[#DCE3DD] p-8 lg:col-span-5 lg:border-l lg:border-t-0">
              <div className="flex justify-between text-xs font-medium uppercase tracking-wider text-[#6B7280]">
                <span>Season Archive</span>
                <span className="tabular-nums">{products.length} Items</span>
              </div>
              <div>
                <div className="font-editorial text-3xl text-[#111827]">
                  Verified Logistics
                </div>
                <p className="mt-1 text-sm text-[#6B7280]">
                  Every order is automatically matched to a local delivery
                  partner by postal code.
                </p>
              </div>
            </div>
          </section>

          <section className="flex items-center gap-2 overflow-x-auto pb-1">
            {ALL_TAGS.slice(0, 6).map((tag) => (
              <button
                key={tag}
                type="button"
                onClick={() => {
                  setSelectedTag(tag);
                  onNavigateCatalog();
                }}
                className="shrink-0 rounded-full border border-[#E5E7EB] bg-white px-4 py-2 text-xs font-medium uppercase tracking-wider text-[#111827] hover:border-[#2F4F4F] hover:text-[#2F4F4F] cursor-pointer"
              >
                {tag.replace(/_/g, " ")}
              </button>
            ))}
          </section>
        </>
      )}

      <section>
        <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-editorial text-3xl text-[#111827]">
              {mode === "storefront" ? "Featured Collection" : "Product Catalog"}
            </h2>
            <p className="mt-1 text-sm text-[#6B7280]">
              {mode === "storefront"
                ? "Curated listings from verified sellers with live delivery tracking."
                : "Filter by tag, price ceiling, or live stock availability."}{" "}
              <span className="tabular-nums text-xs">
                ({displayedProducts.length} of {products.length} items)
              </span>
            </p>
          </div>

          <div className="flex items-center gap-2">
            {mode === "catalog" && (
              <>
                <Button
                  variant="secondary"
                  size="sm"
                  className="lg:hidden"
                  onClick={() => setFilterDrawerOpen(true)}
                >
                  <SlidersHorizontal size={14} /> Filters
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  className="hidden lg:inline-flex"
                  onClick={() => setSidebarVisible((v) => !v)}
                >
                  <SlidersHorizontal size={14} />{" "}
                  {sidebarVisible ? "Hide Filters" : "Show Filters"}
                </Button>
              </>
            )}

            <select
              aria-label="Sort products"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortOption)}
              className="rounded-full border border-[#E5E7EB] bg-white px-4 py-2 text-xs font-medium text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
            >
              <option value="featured">Sort: Featured</option>
              <option value="price_asc">Price: Low to High</option>
              <option value="price_desc">Price: High to Low</option>
              <option value="newest">Newest</option>
            </select>
          </div>
        </div>

        <div className="flex gap-8">
          {mode === "catalog" && sidebarVisible && (
            <aside className="hidden w-64 shrink-0 lg:block">
              <div className="sticky top-24 rounded-xl border border-[#E5E7EB] bg-white p-5">
                {filterControls}
              </div>
            </aside>
          )}

          <div className="flex-1">
            {loading ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {Array.from({ length: 4 }).map((_, i) => (
                  <ProductCardSkeleton key={i} />
                ))}
              </div>
            ) : displayedProducts.length === 0 ? (
              <div className="rounded-xl border border-[#E5E7EB] bg-white p-12 text-center">
                <h3 className="font-editorial text-3xl text-[#111827]">
                  No matching products
                </h3>
                <p className="mt-2 text-sm text-[#6B7280]">
                  {products.length === 0
                    ? "Your store catalog is currently empty. Create your first product in the Seller Portal."
                    : "Try adjusting your price range, tag filter, or stock toggle."}
                </p>
                <div className="mt-6 flex justify-center gap-3">
                  {products.length === 0 ? (
                    <Button onClick={onNavigateSeller}>Go to Seller Portal</Button>
                  ) : (
                    <Button
                      variant="secondary"
                      onClick={() => {
                        setSelectedTag("all");
                        setMaxPrice(1000);
                        setInStockOnly(false);
                      }}
                    >
                      Clear Filters
                    </Button>
                  )}
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {displayedProducts.map((product) => (
                  <ProductCard
                    key={product.id}
                    product={product}
                    onSelect={onSelectProduct}
                    onQuickAdd={onQuickAdd}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      </section>

      <Drawer
        open={filterDrawerOpen}
        onClose={() => setFilterDrawerOpen(false)}
        title="Filters"
        side="left"
      >
        {filterControls}
      </Drawer>
    </div>
  );
}
