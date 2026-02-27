const PLACEHOLDER = `[
  {
    "amount": 50.00,
    "phone": "0241234567",
    "date": "25/02/2026",
    "reference": "TXN001",
    "name": "John Doe"
  }
]`;

export default function ManualEntry({ value, onChange }) {
  return (
    <div className="form-group">
      <label htmlFor="manual-json">MoMo Transactions (JSON)</label>
      <textarea
        id="manual-json"
        className="manual-entry"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={PLACEHOLDER}
        rows={10}
      />
    </div>
  );
}
