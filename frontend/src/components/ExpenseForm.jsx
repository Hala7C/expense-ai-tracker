import { useEffect, useState } from "react";
import api from "../api/client";

const todayStr = () => new Date().toISOString().slice(0, 10);

const emptyForm = {
  amount: "",
  merchant: "",
  description: "",
  category: "",
  date_incurred: todayStr(),
};

export default function ExpenseForm({ categories, editingExpense, onSaved, onCancelEdit }) {
  const [form, setForm] = useState(emptyForm);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const isEditing = !!editingExpense;

  // When the parent asks us to edit an expense, populate the form with its values.
  useEffect(() => {
    if (editingExpense) {
      setForm({
        amount: editingExpense.amount,
        merchant: editingExpense.merchant || "",
        description: editingExpense.description || "",
        category: editingExpense.category || "",
        date_incurred: editingExpense.date_incurred,
      });
    } else {
      setForm(emptyForm);
    }
  }, [editingExpense]);

  function handleChange(e) {
    setForm({ ...form, [e.target.name]: e.target.value });
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    const payload = { ...form, category: form.category || null };

    try {
      if (isEditing) {
        const { data } = await api.patch(`/expenses/${editingExpense.id}/`, payload);
        onSaved(data, { wasEdit: true });
      } else {
        const { data } = await api.post("/expenses/", payload);
        onSaved(data, { wasEdit: false });
        setForm(emptyForm);
      }
    } catch (err) {
      const detail = err.response?.data;
      setError(
        detail ? Object.values(detail).flat().join(" ") : "Couldn't save expense."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="expense-form" onSubmit={handleSubmit}>
      <h2>{isEditing ? "Edit expense" : "Add expense"}</h2>
      {error && <p className="error-text">{error}</p>}

      <div className="form-row">
        <label>
          Amount (£)
          <input
            name="amount"
            type="number"
            step="0.01"
            min="0"
            value={form.amount}
            onChange={handleChange}
            required
          />
        </label>
        <label>
          Date
          <input
            name="date_incurred"
            type="date"
            max={todayStr()}
            value={form.date_incurred}
            onChange={handleChange}
            required
          />
        </label>
      </div>

      <div className="form-row">
        <label>
          Merchant
          <input name="merchant" value={form.merchant} onChange={handleChange} />
        </label>
        <label>
          Category
          <select name="category" value={form.category} onChange={handleChange}>
            <option value="">Uncategorized</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
      </div>

      <label>
        Description
        <input name="description" value={form.description} onChange={handleChange} />
      </label>

      <div className="form-actions">
        <button type="submit" disabled={submitting}>
          {submitting ? "Saving..." : isEditing ? "Save changes" : "Add expense"}
        </button>
        {isEditing && (
          <button type="button" className="link-button" onClick={onCancelEdit}>
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
