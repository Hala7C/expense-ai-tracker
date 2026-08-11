import { useEffect, useState } from "react";
import {
  PieChart, Pie, Cell, Tooltip, Legend,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, ResponsiveContainer,
} from "recharts";
import api from "../api/client";

const COLORS = ["#2f5d50", "#5c8a7c", "#8fb3a6", "#c2d6cf", "#a5540b", "#d18e4f", "#6b6b66"];

const MONTH_NAMES = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

export default function ReportsPanel({ refreshKey }) {
  const [summary, setSummary] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.get("/reports/summary/"),
      api.get("/reports/history/?months=6"),
    ])
      .then(([summaryRes, historyRes]) => {
        setSummary(summaryRes.data);
        setHistory(historyRes.data);
      })
      .finally(() => setLoading(false));
  }, [refreshKey]); // refetch whenever the parent tells us expenses changed

  if (loading) return <p>Loading reports...</p>;
  if (!summary) return null;

  const pieData = (summary.breakdown_by_category || [])
    .filter((c) => c.total > 0)
    .map((c) => ({ name: c.category__name || "Uncategorized", value: Number(c.total) }));

  const barData = history.map((h) => ({
    label: `${MONTH_NAMES[h.month - 1]} ${String(h.year).slice(2)}`,
    total: Number(h.total_spent),
  }));

  return (
    <div className="reports-panel">
      <div className="reports-summary-card">
        <span className="reports-label">This month</span>
        <span className="reports-total">£{Number(summary.total_spent).toFixed(2)}</span>
      </div>

      <div className="reports-charts">
        <div className="chart-card">
          <h3>By category (this month)</h3>
          {pieData.length === 0 ? (
            <p className="empty-state">No spending recorded yet.</p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={pieData} dataKey="value" nameKey="name" outerRadius={80}>
                  {pieData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v) => `£${v.toFixed(2)}`} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="chart-card">
          <h3>Last 6 months</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={barData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e0db" />
              <XAxis dataKey="label" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip formatter={(v) => `£${v.toFixed(2)}`} />
              <Bar dataKey="total" fill="#2f5d50" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
