export type UserRole = "seller" | "partner" | "admin";

export type ProductStatus =
  | "placed"
  | "in_transit"
  | "out_for_delivery"
  | "delivered"
  | "returned";

export type TagName =
  | "express"
  | "standard"
  | "fragile"
  | "heavy"
  | "international"
  | "domestic"
  | "temperature_controlled"
  | "gift"
  | "return"
  | "documents";

export const ALL_TAGS: TagName[] = [
  "express",
  "standard",
  "fragile",
  "heavy",
  "international",
  "domestic",
  "temperature_controlled",
  "gift",
  "return",
  "documents",
];

export const ALL_STATUSES: ProductStatus[] = [
  "placed",
  "in_transit",
  "out_for_delivery",
  "delivered",
  "returned",
];

export interface Seller {
  name: string;
  email: string;
  zip_code: number | null;
  address: string | null;
}

export interface SellerCreate extends Seller {
  password: string;
}

export interface DeliveryPartner {
  id: string;
  name: string;
  email: string;
  serviceable_zipcode: number[];
  max_handling_capacity: number;
}

export interface DeliveryPartnerCreate {
  name: string;
  email: string;
  serviceable_zipcode: number[];
  max_handling_capacity: number;
  password: string;
}

export interface DeliveryPartnerUpdate {
  serviceable_zipcode?: number[];
  max_handling_capacity?: number;
}

export interface ProductEvent {
  id: string;
  created_at: string;
  location: number;
  status: ProductStatus;
  description: string | null;
}

export interface Tag {
  name: TagName;
  instructions: string;
}

export interface Product {
  id: string;
  name: string;
  price: number;
  stock: number;
  destination: number;
  client_contact_email: string;
  client_contact_phone: string | null;
  seller: Seller;
  status: ProductStatus;
  estimated_delivery: string;
  timeline: ProductEvent[];
  tags: Tag[];
}

export interface ProductCreate {
  name: string;
  price: number;
  stock: number;
  destination: number;
  client_contact_email: string;
  client_contact_phone?: string | null;
}

export interface ProductUpdate {
  status?: ProductStatus;
  location?: number;
  description?: string;
  estimated_delivery?: string;
}

export interface Review {
  id: string;
  product_id: string;
  rating: number;
  comments: string | null;
  created_at: string;
}

export interface AdminDashboard {
  admin_name: string;
  admin_email: string;
  total_products: number;
  total_sellers: number;
  total_delivery_partners: number;
  total_reviews: number;
}

export interface TokenResponse {
  access_token: string;
  type: string;
}

export interface AssistantChatResponse {
  thread_id: string;
  answer: string;
  refund_status: string;
  refund_request_id: string | null;
  waiting_message: string | null;
}

export interface RefundRequest {
  id: string;
  thread_id: string;
  order_id: string;
  decision: string;
  amount: string;
  created_at: string;
  decided_at: string | null;
}
