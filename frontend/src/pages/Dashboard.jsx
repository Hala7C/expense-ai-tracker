import { useEffect, useState } from "react";
import api from "../api/client";
import ExpenseForm from "../components/ExpenseForm";
import ExpenseList from "../components/ExpenseList";
import ReportsPanel from "../components/ReportsPanel";
import { useAuth } from "../context/AuthContext";

export default function Dashboard() {
  const [expenses, setExpenses] = useState([]);
  const [categories, setCategories] = useState([]);
  const [editingExpense, setEditingExpense] = useState(null);
  const [loading, setLoading] = useState(true);
  const [reportsRefreshKey, setReportsRefreshKey] = useState(0);
  const { logout } = useAuth();

  useEffect(() => {
    Promise.all([fetchExpenses(), fetchCategories()]).finally(() => setLoading(false));
  }, []);

  async function fetchExpenses() {
    const { data } = await api.get("/expenses/");
    setExpenses(data.results ?? data);
  }

  async function fetchCategories() {
    const { data } = await api.get("/categories/");
    setCategories(data.results ?? data);
  }

  // Any change that could affect totals (create/edit/delete an expense)
  // bumps this key, which tells ReportsPanel to refetch. Simpler than
  // trying to patch report numbers client-side and risking drift from
  // the backend's cached MonthlyReport.
  function refreshReports() {
    setReportsRefreshKey((k) => k + 1);
  }

  function handleSaved(expense, { wasEdit }) {
    if (wasEdit) {
      setExpenses(expenses.map((e) => (e.id === expense.id ? expense : e)));
      setEditingExpense(null);
    } else {
      setExpenses([expense, ...expenses]);
    }
    refreshReports();
  }

  function handleExpenseUpdated(updated) {
    setExpenses(expenses.map((e) => (e.id === updated.id ? updated : e)));
  }

  function handleExpenseDeleted(id) {
    setExpenses(expenses.filter((e) => e.id !== id));
    if (editingExpense?.id === id) setEditingExpense(null);
    refreshReports();
  }

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Expenses</h1>
        <button className="link-button" onClick={logout}>
          Log out
        </button>
      </header>

      <ReportsPanel refreshKey={reportsRefreshKey} />

      <ExpenseForm
        categories={categories}
        editingExpense={editingExpense}
        onSaved={handleSaved}
        onCancelEdit={() => setEditingExpense(null)}
      />

      {loading ? (
        <p>Loading expenses...</p>
      ) : (
        <ExpenseList
          expenses={expenses}
          onEdit={setEditingExpense}
          onExpenseUpdated={handleExpenseUpdated}
          onExpenseDeleted={handleExpenseDeleted}
        />
      )}
    </div>
  );
}
