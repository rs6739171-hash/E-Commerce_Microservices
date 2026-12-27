import { useEffect, useState } from "react";
import { ExternalLink, PackageSearch, Tag as TagIcon } from "lucide-react";
import { API_BASE_URL, WS_BASE_URL, api } from "../api/client";
import { ALL_TAGS, type Product, type ProductEvent, type ProductStatus, type TagName } from "../types/api";

interface Props {
  onNotify: (type: "success" | "error", msg: string) => void;
}

export function TrackExplorer({ onNotify }: Props) {
  const [productId, setProductId] = useState("");
  const [product, setProduct] = useState<Product | null>(null);
  const [loadingProduct, setLoadingProduct] = useState(false);

  const [selectedTag, setSelectedTag] = useState<TagName>("express");
  const [taggedProducts, setTaggedProducts] = useState<Product[]>([]);
  const [loadingTag, setLoadingTag] = useState(false);
  const [wsLive, setWsLive] = useState(false);

  useEffect(() => {
    if (!product?.id) {
      setWsLive(false);
      return;
    }
    const ws = new WebSocket(`${WS_BASE_URL}/ws/products/${encodeURIComponent(product.id)}`);
    ws.onopen = () => setWsLive(true);
    ws.onclose = () => setWsLive(false);
    ws.onmessage = (msg) => {
      try {
        const data = JSON.parse(msg.data) as {
          type?: string;
          status?: ProductStatus;
          event?: ProductEvent;
        };
        if (data.type === "product_event" && data.event && data.status) {
          const newEvent = data.event;
          const newStatus = data.status;
          setProduct((prev) =>
            prev
              ? {
                  ...prev,
                  status: newStatus,
                  timeline: prev.timeline.some((e) => e.id === newEvent.id)
                    ? prev.timeline
                    : [...prev.timeline, newEvent],
                }
              : prev
          );
          onNotify("success", `Live update: ${newStatus.replace(/_/g, " ")}`);
        }
      } catch {
        // ignore non-JSON frames
      }
    };
    return () => ws.close();
  }, [product?.id, onNotify]);

  async function handleLookup(e: React.FormEvent) {
    e.preventDefault();
    const id = productId.trim();
    if (!id) return;
    setLoadingProduct(true);
    try {
      const data = await api.getProduct(id);
      setProduct(data);
    } catch (err) {
      setProduct(null);
      onNotify("error", err instanceof Error ? err.message : "Product not found");
    } finally {
      setLoadingProduct(false);
    }
  }

  async function handleBrowseTag(tag: TagName) {
    setSelectedTag(tag);
    setLoadingTag(true);
    try {
      const items = await api.getProductsByTag(tag);
      setTaggedProducts(items);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to load tag");
    } finally {
      setLoadingTag(false);
    }
  }

  return (
    <div className="grid-2">
      <section className="card">
        <div className="card-header">
          <h2 className="card-title">
            <PackageSearch size={18} /> Track Shipment
          </h2>
          {product && (
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              {wsLive && <span className="pill delivered">Live WS</span>}
              <a
                className="btn btn-secondary btn-sm"
                href={`${API_BASE_URL}/track?id=${encodeURIComponent(product.id)}`}
                target="_blank"
                rel="noreferrer"
              >
                HTML View <ExternalLink size={14} />
              </a>
            </div>
          )}
        </div>

        <form onSubmit={handleLookup} className="form-stack">
          <label>
            Product UUID
            <input
              placeholder="Paste product UUID..."
              value={productId}
              onChange={(e) => setProductId(e.target.value)}
              required
            />
          </label>
          <button className="btn btn-primary" disabled={loadingProduct}>
            {loadingProduct ? "Looking up..." : "Track Order"}
          </button>
        </form>

        {product && (
          <div style={{ marginTop: 20 }}>
            <div className="card-header" style={{ marginBottom: 8 }}>
              <strong>{product.name}</strong>
              <span className={`pill ${product.status}`}>{product.status}</span>
            </div>
            <p className="muted" style={{ margin: "4px 0 12px" }}>
              ${product.price.toFixed(2)} • Zip {product.destination} • Seller:{" "}
              {product.seller.name}
            </p>
            {product.tags.length > 0 && (
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 12 }}>
                {product.tags.map((t) => (
                  <span key={t.name} className="tag-chip">
                    {t.name}
                  </span>
                ))}
              </div>
            )}
            <div className="timeline">
              {product.timeline.map((ev) => (
                <div key={ev.id} className="timeline-item">
                  <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>
                    {ev.status.replace(/_/g, " ").toUpperCase()} — Zip {ev.location}
                  </div>
                  <div className="muted">
                    {ev.description || "Status updated"} •{" "}
                    {new Date(ev.created_at).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      <section className="card">
        <div className="card-header">
          <h2 className="card-title">
            <TagIcon size={18} /> Browse by Tag
          </h2>
          <span className="muted">{taggedProducts.length} found</span>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 16 }}>
          {ALL_TAGS.map((tag) => (
            <button
              key={tag}
              type="button"
              className={`btn btn-sm ${
                selectedTag === tag ? "btn-primary" : "btn-secondary"
              }`}
              onClick={() => handleBrowseTag(tag)}
            >
              {tag.replace(/_/g, " ")}
            </button>
          ))}
        </div>

        {loadingTag ? (
          <p className="muted">Loading products...</p>
        ) : taggedProducts.length === 0 ? (
          <p className="muted">
            Select a tag above to list matching products from the backend.
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Status</th>
                  <th>Price</th>
                  <th>Inspect</th>
                </tr>
              </thead>
              <tbody>
                {taggedProducts.map((p) => (
                  <tr key={p.id}>
                    <td>{p.name}</td>
                    <td>
                      <span className={`pill ${p.status}`}>{p.status}</span>
                    </td>
                    <td>${p.price.toFixed(2)}</td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => {
                          setProductId(p.id);
                          setProduct(p);
                        }}
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
