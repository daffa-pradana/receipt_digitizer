import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { api, ApiError } from "../api/client";
import type { ExtractedReceipt, SaveTransactionItem } from "../api/types";
import { CATEGORY_OPTIONS } from "../api/types";
import "./UploadPage.css";

const MAX_FILES = 5;

interface ReviewRow extends ExtractedReceipt {
  previewUrl: string | null;
}

export function UploadPage() {
  const [files, setFiles] = useState<File[]>([]);
  const [rows, setRows] = useState<ReviewRow[] | null>(null);
  const [processing, setProcessing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedMessage, setSavedMessage] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    return () => {
      rows?.forEach((row) => row.previewUrl && URL.revokeObjectURL(row.previewUrl));
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const selected = Array.from(event.target.files ?? []);
    if (selected.length > MAX_FILES) {
      setError(`Please select at most ${MAX_FILES} files (got ${selected.length}).`);
      return;
    }
    setError(null);
    setFiles(selected);
    setRows(null);
    setSavedMessage(null);
  }

  async function handleProcess() {
    if (files.length === 0) return;
    setProcessing(true);
    setError(null);
    setSavedMessage(null);
    try {
      const extracted = await api.processReceipts(files);
      const previewUrls = files.map((file) => URL.createObjectURL(file));
      setRows(extracted.map((row, index) => ({ ...row, previewUrl: previewUrls[index] ?? null })));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not process these receipts.");
    } finally {
      setProcessing(false);
    }
  }

  function updateRow(index: number, patch: Partial<ReviewRow>) {
    setRows((current) => {
      if (!current) return current;
      const next = [...current];
      next[index] = { ...next[index], ...patch };
      return next;
    });
  }

  async function handleSave() {
    if (!rows) return;

    const missingAmount = rows.some((row) => row.amount === null || row.amount === undefined);
    if (missingAmount) {
      setError("Every row needs an amount before saving - fill in any blank cells.");
      return;
    }
    const missingDate = rows.some((row) => !row.transaction_date);
    if (missingDate) {
      setError("Every row needs a transaction date before saving - fill in any blank cells.");
      return;
    }

    setSaving(true);
    setError(null);
    try {
      const items: SaveTransactionItem[] = rows.map((row) => ({
        source_file: row.source_file,
        merchant: row.merchant,
        category: row.category,
        amount: row.amount as number,
        transaction_date: row.transaction_date,
        raw_text: row.raw_text,
      }));
      const result = await api.saveTransactions(items);
      setSavedMessage(`Saved ${result.saved} transaction(s).`);
      rows.forEach((row) => row.previewUrl && URL.revokeObjectURL(row.previewUrl));
      setRows(null);
      setFiles([]);
      if (fileInputRef.current) fileInputRef.current.value = "";
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save these transactions.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <header className="page-header">
        <h1>Upload receipts</h1>
        <p className="muted">Add up to {MAX_FILES} photos. We'll read them and you confirm the details.</p>
      </header>

      <div className="card upload-dropzone">
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          multiple
          onChange={handleFileChange}
          id="receipt-files"
        />
        <label htmlFor="receipt-files" className="btn btn-secondary">
          {"\u{1F4F7}"} Choose photos
        </label>
        <p className="muted upload-hint">
          {files.length > 0 ? `${files.length} file(s) selected` : "JPG or PNG, up to 5 at a time"}
        </p>
        <button className="btn btn-primary" onClick={handleProcess} disabled={files.length === 0 || processing}>
          {processing ? "Reading receipts..." : "Read receipts"}
        </button>
      </div>

      {error && <p className="error-text">{error}</p>}
      {savedMessage && <p className="upload-success">{savedMessage}</p>}

      {rows && rows.length > 0 && (
        <div className="review-list">
          {rows.map((row, index) => (
            <div className="card review-row" key={`${row.source_file}-${index}`}>
              {row.previewUrl && (
                <img className="review-thumb" src={row.previewUrl} alt={`Receipt: ${row.source_file}`} />
              )}
              <div className="review-fields">
                <div className="review-row-header">
                  <span className="muted">{row.source_file}</span>
                  {row.needs_review && <span className="badge badge-warning">⚠️ Needs review</span>}
                </div>

                <div className="field">
                  <label>Merchant</label>
                  <input
                    type="text"
                    value={row.merchant}
                    onChange={(e) => updateRow(index, { merchant: e.target.value })}
                  />
                </div>

                <div className="review-fields-grid">
                  <div className="field">
                    <label>Category</label>
                    <select
                      value={row.category}
                      onChange={(e) => updateRow(index, { category: e.target.value })}
                    >
                      {CATEGORY_OPTIONS.map((category) => (
                        <option key={category} value={category}>
                          {category}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="field">
                    <label>Amount (Rp)</label>
                    <input
                      type="number"
                      min={0}
                      value={row.amount ?? ""}
                      onChange={(e) =>
                        updateRow(index, { amount: e.target.value === "" ? null : Number(e.target.value) })
                      }
                    />
                  </div>

                  <div className="field">
                    <label>Date</label>
                    <input
                      type="date"
                      max={new Date().toISOString().slice(0, 10)}
                      value={row.transaction_date}
                      onChange={(e) => updateRow(index, { transaction_date: e.target.value })}
                    />
                  </div>
                </div>
              </div>
            </div>
          ))}

          <button className="btn btn-primary upload-save-btn" onClick={handleSave} disabled={saving}>
            {saving ? "Saving..." : `Save ${rows.length} transaction(s)`}
          </button>
        </div>
      )}
    </div>
  );
}
