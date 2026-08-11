import api from "../api/client";
import ReceiptUpload from "./ReceiptUpload";

export default function ExpenseList({ expenses, onEdit, onExpenseUpdated, onExpenseDeleted }) {
  async function handleCategorize(id) {
    const { data } = await api.post(`/expenses/${id}/categorize/`);
    onExpenseUpdated(data);
  }

  async function handleDelete(id) {
    await api.delete(`/expenses/${id}/`);
    onExpenseDeleted(id);
  }
  function handleReceiptUploaded(expenseId, receipt) {
    onExpenseUpdated({ ...expenses.find((e) => e.id === expenseId), receipt });
  }
  if (expenses.length === 0) {
    return <p className="empty-state">No expenses yet. Add your first one above.</p>;
  }

  return (
    <table className="expense-table">
      <thead>
        <tr>
          <th>Date</th>
          <th>Merchant</th>
          <th>Amount</th>
          <th>Category</th>
          <th>AI suggestion</th>
          <th>Receipt</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        {expenses.map((exp) => (
          <tr key={exp.id} className={exp.is_anomaly ? "row-anomaly" : ""}>
            <td>{exp.date_incurred}</td>
            <td>{exp.merchant || "—"}</td>
            <td>£{Number(exp.amount).toFixed(2)}</td>
            <td>{exp.category_name || "Uncategorized"}</td>
            <td>
              {exp.ai_suggested_category_name ? (
                <span>
                  {exp.ai_suggested_category_name}
                  {exp.ai_confidence != null && ` (${Math.round(exp.ai_confidence * 100)}%)`}
                  {exp.is_anomaly && <span className="anomaly-tag"> ⚠ unusual</span>}
                </span>
              ) : (
                <button className="link-button" onClick={() => handleCategorize(exp.id)}>
                  Categorize with AI
                </button>
              )}
            </td>
            <td>
              <ReceiptUpload
                expenseId={exp.id}
                existingReceipt={exp.receipt}
                onUploaded={(receipt) => handleReceiptUploaded(exp.id, receipt)}
              />
            </td>
            <td>
              <button className="link-button" onClick={() => onEdit(exp)}>
                Edit
              </button>{" "}
              <button className="link-button danger" onClick={() => handleDelete(exp.id)}>
                Delete
              </button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
