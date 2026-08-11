import { useState } from "react";
import api from "../api/client";

export default function ReceiptUpload({ expenseId, existingReceipt, onUploaded }) {
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);

  async function handleFileChange(e) {
    const file = e.target.files[0];
    if (!file) return;

    if (file.size > 5 * 1024 * 1024) {
      setError("File is too large (max 5MB).");
      return;
    }

    const formData = new FormData();
    formData.append("expense", expenseId);
    formData.append("file", file);

    setUploading(true);
    setError(null);
    try {
      const { data } = await api.post("/receipts/", formData);
      onUploaded(data);
    } catch (err) {
      setError("Upload failed. Try a smaller file or a different format.");
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="receipt-upload">
      {existingReceipt ? (
        <a href={existingReceipt.file} target="_blank" rel="noreferrer" className="link-button">
          View receipt
        </a>
      ) : (
        <span className="empty-state" style={{ padding: 0 }}>No receipt</span>
      )}
      <label className="link-button receipt-upload-label">
        {uploading ? "Uploading..." : existingReceipt ? "Replace" : "Attach receipt"}
        <input
          type="file"
          accept="image/*,application/pdf"
          onChange={handleFileChange}
          disabled={uploading}
          style={{ display: "none" }}
        />
      </label>
      {error && <p className="error-text">{error}</p>}
    </div>
  );
}
