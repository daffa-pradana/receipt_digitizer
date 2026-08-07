import type {
  CategoryTotal,
  ExtractedReceipt,
  Granularity,
  Kpis,
  LoginRequest,
  PeriodTotal,
  SaveTransactionItem,
  SignupRequest,
  TokenResponse,
  Transaction,
} from "./types";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const TOKEN_KEY = "receipt_digitizer_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = (await response.json()) as { detail?: string };
      detail = body.detail ?? detail;
    } catch {
      // response wasn't JSON - keep statusText
    }
    throw new ApiError(response.status, detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export const api = {
  signup: (body: SignupRequest) =>
    request<TokenResponse>("/auth/signup", { method: "POST", body: JSON.stringify(body) }),

  login: (body: LoginRequest) =>
    request<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify(body) }),

  logout: () => request<void>("/auth/logout", { method: "POST" }),

  kpis: () => request<Kpis>("/kpis"),

  spendingByCategory: () => request<CategoryTotal[]>("/spending-by-category"),

  spendingByPeriod: (granularity: Granularity) =>
    request<PeriodTotal[]>(`/spending-by-period?granularity=${granularity}`),

  transactions: () => request<Transaction[]>("/transactions"),

  deleteTransaction: (id: number) => request<void>(`/transactions/${id}`, { method: "DELETE" }),

  processReceipts: (files: File[]) => {
    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));
    return request<ExtractedReceipt[]>("/receipts/process", { method: "POST", body: formData });
  },

  saveTransactions: (items: SaveTransactionItem[]) =>
    request<{ saved: number }>("/transactions", {
      method: "POST",
      body: JSON.stringify({ transactions: items }),
    }),
};
