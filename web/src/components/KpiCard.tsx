import "./KpiCard.css";

interface KpiCardProps {
  label: string;
  value: string;
  icon: string;
}

export function KpiCard({ label, value, icon }: KpiCardProps) {
  return (
    <div className="card kpi-card">
      <span className="kpi-icon" aria-hidden="true">
        {icon}
      </span>
      <div className="kpi-value">{value}</div>
      <div className="muted kpi-label">{label}</div>
    </div>
  );
}
