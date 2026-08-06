export interface User {
  id: number;
  email: string;
  name: string | null;
}

export interface TokenResponse {
  token: string;
  user: User;
}

export interface SignupRequest {
  email: string;
  password: string;
  name?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface Kpis {
  transaction_count: number;
  total_spent: number;
  average: number;
  largest_expense: number;
  top_category: string | null;
}

export interface CategoryTotal {
  category: string;
  total: number;
}

export type Granularity = "day" | "week" | "month";

export interface PeriodTotal {
  period: string;
  total: number;
}

export interface Transaction {
  id: number;
  source_file: string | null;
  merchant: string | null;
  category: string;
  amount: number;
  transaction_date: string | null;
  created_at: string;
}

export interface ExtractedReceipt {
  source_file: string;
  merchant: string;
  category: string;
  amount: number | null;
  transaction_date: string;
  confidence: number;
  needs_review: boolean;
  raw_text: string;
}

export interface SaveTransactionItem {
  source_file?: string | null;
  merchant?: string | null;
  category: string;
  amount: number;
  transaction_date: string;
  raw_text?: string | null;
}

// Matches data/categories.json's labels + the operational fallback
// (DEFAULT_CATEGORY in app/core/extract.py). No endpoint exposes this list
// yet, so it's mirrored here rather than fetched.
export const CATEGORY_OPTIONS = [
  "Groceries",
  "F&B",
  "Transport",
  "Pharmacy",
  "Entertainment",
  "Tobacco",
  "Uncategorised",
] as const;
