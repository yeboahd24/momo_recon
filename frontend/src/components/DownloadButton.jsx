export default function DownloadButton({ loading, onClick }) {
  return (
    <button
      className="btn btn--download"
      onClick={onClick}
      disabled={loading}
    >
      {loading ? "Generating Report..." : "Download Excel Report"}
    </button>
  );
}
