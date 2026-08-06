import { useMemo, useState } from "react";
import { api } from "../api/client";
import type { Transaction } from "../api/types";
import { CATEGORY_OPTIONS } from "../api/types";
import { useAsync } from "../lib/useAsync";
import { formatDate, formatRupiah } from "../lib/format";
import "./TransactionsPage.css";

type SortKey = "transaction_date" | "merchant" | "category" | "amount";

export function TransactionsPage() {
  const { data, loading, error } = useAsync(() => api.transactions(), []);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState<string>("All");
  const [sortKey, setSortKey] = useState<SortKey>("transaction_date");
  const [sortDesc, setSortDesc] = useState(true);
  const [expandedId, setExpandedId] = useState<number | null>(null);

  const transactions = data ?? [];

  const filtered = useMemo(() => {
    const searchLower = search.trim().toLowerCase();
    let rows = transactions.filter((row) => {
      const matchesSearch = !searchLower || (row.merchant ?? "").toLowerCase().includes(searchLower);
      const matchesCategory = categoryFilter === "All" || row.category === categoryFilter;
      return matchesSearch && matchesCategory;
    });

    rows = [...rows].sort((a, b) => {
      const direction = sortDesc ? -1 : 1;
      if (sortKey === "amount") {
        return (a.amount - b.amount) * direction;
      }
      const aValue = (a[sortKey] ?? "").toString();
      const bValue = (b[sortKey] ?? "").toString();
      return aValue.localeCompare(bValue) * direction;
    });

    return rows;
  }, [transactions, search, categoryFilter, sortKey, sortDesc]);

  function toggleSort(key: SortKey) {
    if (key === sortKey) {
      setSortDesc((desc) => !desc);
    } else {
      setSortKey(key);
      setSortDesc(true);
    }
  }

  return (
    <div>
      <header className="page-header">
        <h1>Transactions</h1>
        <p className="muted">Every saved expense, all in one place.</p>
      </header>

      <div className="transactions-toolbar">
        <input
          type="search"
          placeholder="Search by merchant..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="transactions-search"
        />
        <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
          <option value="All">All categories</option>
          {CATEGORY_OPTIONS.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </select>
      </div>

      {loading && <p className="muted">Loading...</p>}
      {error && <p className="error-text">{error}</p>}

      {!loading && !error && filtered.length === 0 && (
        <div className="card">
          <p className="muted">No transactions match your filters yet.</p>
        </div>
      )}

      {filtered.length > 0 && (
        <div className="card transactions-card">
          <table className="transactions-table">
            <thead>
              <tr>
                <SortableHeader label="Date" active={sortKey === "transaction_date"} desc={sortDesc} onClick={() => toggleSort("transaction_date")} />
                <SortableHeader label="Merchant" active={sortKey === "merchant"} desc={sortDesc} onClick={() => toggleSort("merchant")} />
                <SortableHeader label="Category" active={sortKey === "category"} desc={sortDesc} onClick={() => toggleSort("category")} />
                <SortableHeader label="Amount" active={sortKey === "amount"} desc={sortDesc} onClick={() => toggleSort("amount")} />
              </tr>
            </thead>
            <tbody>
              {filtered.map((row) => (
                <TransactionRow
                  key={row.id}
                  row={row}
                  expanded={expandedId === row.id}
                  onToggle={() => setExpandedId((current) => (current === row.id ? null : row.id))}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function SortableHeader({
  label,
  active,
  desc,
  onClick,
}: {
  label: string;
  active: boolean;
  desc: boolean;
  onClick: () => void;
}) {
  return (
    <th>
      <button type="button" className="sort-header" onClick={onClick}>
        {label} {active ? (desc ? "↓" : "↑") : ""}
      </button>
    </th>
  );
}

function TransactionRow({
  row,
  expanded,
  onToggle,
}: {
  row: Transaction;
  expanded: boolean;
  onToggle: () => void;
}) {
  return (
    <>
      <tr className="transactions-row" onClick={onToggle} data-mobile-label={row.merchant ?? "Uncategorised"}>
        <td data-label="Date">{row.transaction_date ? formatDate(row.transaction_date) : "—"}</td>
        <td data-label="Merchant">{row.merchant || "—"}</td>
        <td data-label="Category">
          <span className="badge">{row.category}</span>
        </td>
        <td data-label="Amount" className="transactions-amount">
          {formatRupiah(row.amount)}
        </td>
      </tr>
      {expanded && (
        <tr className="transactions-detail-row">
          <td colSpan={4}>
            <div className="transactions-detail">
              <div>
                <strong>Source file:</strong> {row.source_file ?? "—"}
              </div>
              <div>
                <strong>Saved:</strong> {formatDate(row.created_at)}
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}
