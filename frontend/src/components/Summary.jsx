function StatCard({ label, value, sub, color }) {
  return (
    <div className={`stat-card stat-card--${color}`}>
      <div className="stat-card__value">{value}</div>
      <div className="stat-card__label">{label}</div>
      {sub && <div className="stat-card__sub">{sub}</div>}
    </div>
  );
}

function fmt(amount) {
  return `GHS ${amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export default function Summary({ data }) {
  const period =
    data.period.start && data.period.end
      ? `${data.period.start} to ${data.period.end}`
      : "N/A";

  return (
    <div className="summary">
      <h2>Reconciliation Summary</h2>
      <p className="summary__period">Period: {period}</p>

      <div className="stat-grid">
        <StatCard
          label="Match Rate"
          value={`${data.match_rate_percent.toFixed(1)}%`}
          color="blue"
        />
        <StatCard
          label="Matched"
          value={data.matched_count}
          sub={fmt(data.matched_amount)}
          color="green"
        />
        <StatCard
          label="Unmatched MoMo"
          value={data.unmatched_momo_count}
          sub={fmt(data.unmatched_momo_amount)}
          color="red"
        />
        <StatCard
          label="Unmatched Sales"
          value={data.unmatched_sales_count}
          sub={fmt(data.unmatched_sales_amount)}
          color="red"
        />
        <StatCard
          label="Needs Review"
          value={data.needs_review_count}
          sub={fmt(data.needs_review_amount)}
          color="yellow"
        />
        <StatCard
          label="Total MoMo Incoming"
          value={fmt(data.total_momo_incoming)}
          color="neutral"
        />
        <StatCard
          label="Total Sales"
          value={fmt(data.total_sales)}
          color="neutral"
        />
      </div>
    </div>
  );
}
