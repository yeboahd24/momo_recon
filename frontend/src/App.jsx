import { useState } from "react";
import FileUpload from "./components/FileUpload";
import ManualEntry from "./components/ManualEntry";
import Summary from "./components/Summary";
import DownloadButton from "./components/DownloadButton";

const API = import.meta.env.VITE_API_URL || "/api/v1";

function buildFormData(momoFormat, momoFile, salesFile, manualJson) {
  const fd = new FormData();
  fd.append("momo_format", momoFormat);
  fd.append("sales_file", salesFile);
  if (momoFormat === "manual") {
    fd.append("momo_manual", manualJson);
  } else {
    fd.append("momo_file", momoFile);
  }
  return fd;
}

export default function App() {
  const [momoFormat, setMomoFormat] = useState("csv");
  const [momoFile, setMomoFile] = useState(null);
  const [salesFile, setSalesFile] = useState(null);
  const [manualJson, setManualJson] = useState("");

  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState(null);

  const canSubmit =
    salesFile &&
    (momoFormat === "manual" ? manualJson.trim() : momoFile);

  async function handlePreview() {
    setError(null);
    setLoading(true);
    setSummary(null);
    try {
      const fd = buildFormData(momoFormat, momoFile, salesFile, manualJson);
      const res = await fetch(`${API}/preview`, { method: "POST", body: fd });
      if (!res.ok) {
        const body = await res.json().catch(() => null);
        throw new Error(body?.detail || `Server error (${res.status})`);
      }
      const data = await res.json();
      setSummary(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleDownload() {
    setError(null);
    setDownloading(true);
    try {
      const fd = buildFormData(momoFormat, momoFile, salesFile, manualJson);
      const res = await fetch(`${API}/reconcile`, { method: "POST", body: fd });
      if (!res.ok) {
        const body = await res.json().catch(() => null);
        throw new Error(body?.detail || `Server error (${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "reconciliation_report.xlsx";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    } finally {
      setDownloading(false);
    }
  }

  function handleReset() {
    setMomoFile(null);
    setSalesFile(null);
    setManualJson("");
    setSummary(null);
    setError(null);
  }

  return (
    <div className="app">
      <header className="header">
        <h1>MoMo Reconciliation Tool</h1>
        <p>Upload MoMo transaction data and sales records to reconcile them.</p>
      </header>

      <main className="main">
        <section className="card">
          <FileUpload
            momoFormat={momoFormat}
            onMomoFormatChange={(fmt) => {
              setMomoFormat(fmt);
              setMomoFile(null);
              setManualJson("");
              setSummary(null);
            }}
            momoFile={momoFile}
            onMomoFile={setMomoFile}
            salesFile={salesFile}
            onSalesFile={setSalesFile}
          />

          {momoFormat === "manual" && (
            <ManualEntry value={manualJson} onChange={setManualJson} />
          )}

          {error && <div className="error">{error}</div>}

          <div className="actions">
            <button
              className="btn btn--primary"
              onClick={handlePreview}
              disabled={!canSubmit || loading}
            >
              {loading ? "Processing..." : "Preview"}
            </button>
            <button className="btn btn--secondary" onClick={handleReset}>
              Reset
            </button>
          </div>
        </section>

        {summary && (
          <section className="card">
            <Summary data={summary} />
            <DownloadButton loading={downloading} onClick={handleDownload} />
          </section>
        )}
      </main>
    </div>
  );
}
