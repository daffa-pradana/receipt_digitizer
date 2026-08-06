export function formatRupiah(amount: number): string {
  return `Rp ${Math.round(amount).toLocaleString("id-ID")}`;
}

export function formatDate(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleDateString("id-ID", { day: "2-digit", month: "short", year: "numeric" });
}

export function formatShortDate(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleDateString("id-ID", { day: "2-digit", month: "short" });
}

export const CATEGORY_COLORS: Record<string, string> = {
  Groceries: "#e8734a",
  "F&B": "#f2b84b",
  Transport: "#4c9a6a",
  Pharmacy: "#5b8dd6",
  Entertainment: "#a06cd5",
  Tobacco: "#8a7d72",
  Uncategorised: "#c9c0b6",
};

export function categoryColor(category: string): string {
  return CATEGORY_COLORS[category] ?? "#c9c0b6";
}
