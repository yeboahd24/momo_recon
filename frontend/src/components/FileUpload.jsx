import { useCallback } from "react";

const FORMATS = [
  { value: "csv", label: "MoMo CSV Statement" },
  { value: "sms_xml", label: "SMS Backup (XML)" },
  { value: "manual", label: "Manual Entry (JSON)" },
];

function DropZone({ label, file, onFile, accept }) {
  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    e.currentTarget.classList.add("drop-zone--over");
  }, []);

  const handleDragLeave = useCallback((e) => {
    e.currentTarget.classList.remove("drop-zone--over");
  }, []);

  const handleDrop = useCallback(
    (e) => {
      e.preventDefault();
      e.currentTarget.classList.remove("drop-zone--over");
      const dropped = e.dataTransfer.files[0];
      if (dropped) onFile(dropped);
    },
    [onFile]
  );

  const handleClick = useCallback(() => {
    const input = document.createElement("input");
    input.type = "file";
    if (accept) input.accept = accept;
    input.onchange = (e) => {
      const selected = e.target.files[0];
      if (selected) onFile(selected);
    };
    input.click();
  }, [accept, onFile]);

  return (
    <div
      className="drop-zone"
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={handleClick}
    >
      {file ? (
        <div className="drop-zone__file">
          <span className="drop-zone__icon">&#128196;</span>
          <span className="drop-zone__name">{file.name}</span>
          <span className="drop-zone__size">
            ({(file.size / 1024).toFixed(1)} KB)
          </span>
        </div>
      ) : (
        <div className="drop-zone__prompt">
          <span className="drop-zone__icon">&#128449;</span>
          <span>Drop {label} here or click to browse</span>
        </div>
      )}
    </div>
  );
}

export default function FileUpload({
  momoFormat,
  onMomoFormatChange,
  momoFile,
  onMomoFile,
  salesFile,
  onSalesFile,
}) {
  return (
    <div className="file-upload">
      <div className="form-group">
        <label htmlFor="momo-format">MoMo Data Format</label>
        <select
          id="momo-format"
          value={momoFormat}
          onChange={(e) => onMomoFormatChange(e.target.value)}
        >
          {FORMATS.map((f) => (
            <option key={f.value} value={f.value}>
              {f.label}
            </option>
          ))}
        </select>
      </div>

      {momoFormat !== "manual" && (
        <div className="form-group">
          <label>MoMo File</label>
          <DropZone
            label="MoMo file"
            file={momoFile}
            onFile={onMomoFile}
            accept={momoFormat === "csv" ? ".csv" : ".xml"}
          />
        </div>
      )}

      <div className="form-group">
        <label>Sales File</label>
        <DropZone
          label="Sales file"
          file={salesFile}
          onFile={onSalesFile}
          accept=".csv,.xlsx"
        />
      </div>
    </div>
  );
}
