import { api } from "../api/client";
import { CategoryPieChart } from "../components/CategoryPieChart";
import { KpiCard } from "../components/KpiCard";
import { SpendingTrendChart } from "../components/SpendingTrendChart";
import { useAsync } from "../lib/useAsync";
import { formatRupiah } from "../lib/format";
import "./DashboardPage.css";

export function DashboardPage() {
  const kpis = useAsync(() => api.kpis(), []);
  const categoryTotals = useAsync(() => api.spendingByCategory(), []);
  const trend = useAsync(() => api.spendingByPeriod("day"), []);

  return (
    <div className="dashboard-page">
      <header className="page-header">
        <h1>Dashboard</h1>
        <p className="muted">A quick look at where your money's going.</p>
      </header>

      {kpis.error && <p className="error-text">{kpis.error}</p>}
      <div className="kpi-grid">
        <KpiCard label="Total spent" value={kpis.data ? formatRupiah(kpis.data.total_spent) : "—"} icon="\u{1F4B0}" />
        <KpiCard
          label="Transactions"
          value={kpis.data ? String(kpis.data.transaction_count) : "—"}
          icon="\u{1F9FE}"
        />
        <KpiCard label="Top category" value={kpis.data?.top_category ?? "—"} icon="\u{1F3F7}\u{FE0F}" />
        <KpiCard
          label="Largest expense"
          value={kpis.data ? formatRupiah(kpis.data.largest_expense) : "—"}
          icon="\u{1F4C8}"
        />
        <KpiCard
          label="Average per transaction"
          value={kpis.data ? formatRupiah(kpis.data.average) : "—"}
          icon="\u{1F4CA}"
        />
      </div>

      <div className="dashboard-charts">
        <section className="card">
          <h2 className="section-title">Spending over time</h2>
          {trend.error ? <p className="error-text">{trend.error}</p> : <SpendingTrendChart data={trend.data ?? []} />}
        </section>

        <section className="card">
          <h2 className="section-title">By category</h2>
          {categoryTotals.error ? (
            <p className="error-text">{categoryTotals.error}</p>
          ) : (
            <CategoryPieChart data={categoryTotals.data ?? []} />
          )}
        </section>
      </div>
    </div>
  );
}
