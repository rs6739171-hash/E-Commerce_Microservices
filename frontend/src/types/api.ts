export type UserRole = "customer" | "seller" | "partner" | "admin";

export interface Customer {
  id: string;
  name: string;
  email: string;
  zip_code: number | null;
  address: string | null;
}

export interface CustomerCreate {
  name: string;
  email: string;
  password: string;
  zip_code?: number | null;
  address?: string | null;
}

export interface OrderRecord {
  id: string;
  customer: string | null;
  customer_id: string | null;
  product_id: string | null;
  delivery_partner_id: string | null;
  quantity: number;
  shipping_address: string | null;
  destination_zip: number | null;
  status: string | null;
  amount: string | null;
  delivered: boolean;
  refunded: boolean;
  created_at: string | null;
}

export interface CheckoutResponse {
  orders: OrderRecord[];
  subtotal: string;
  shipping: string;
  total: string;
}

export type DeliveryIssueType =
  | "damaged"
  | "failed_attempt"
  | "return_to_origin";

export interface ProductIssueReport {
  issue_type: DeliveryIssueType;
  location?: number;
  description: string;
}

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
  pending_refund_requests: number;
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

export interface SupportMessage {
  id: string;
  thread_id: string | null;
  role: string | null;
  content: string | null;
  created_at: string;
}

export interface RefundRequest {
  id: string;
  thread_id: string;
  order_id: string;
  requested_by_customer_id?: string | null;
  decision: string;
  reason?: string | null;
  manager_note?: string | null;
  amount: string;
  created_at: string;
  decided_at: string | null;
}
