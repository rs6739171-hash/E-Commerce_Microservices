import type { Product } from "./api";

export interface CartItem {
  product: Product;
  quantity: number;
}

export type OrderStatus =
  | "Pending"
  | "Paid"
  | "Shipped"
  | "Delivered"
  | "Cancelled";

export interface LocalOrder {
  id: string;
  createdAt: string;
  status: OrderStatus;
  customerName: string;
  customerEmail: string;
  shippingAddress: string;
  zipCode: string;
  items: CartItem[];
  subtotal: number;
  shipping: number;
  total: number;
}
