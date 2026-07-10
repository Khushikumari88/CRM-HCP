import { useDispatch, useSelector } from "react-redux";
import { startEdit } from "../slices/interactionSlice";

export default function InteractionHistory() {
  const dispatch = useDispatch();
  const { items, loading } = useSelector((s) => s.interaction);
  const { selectedHcp } = useSelector((s) => s.hcp);

  if (!selectedHcp) {
    return (
      <div className="history-panel">
        <h2>History</h2>
        <p className="muted">Select an HCP to view interaction history.</p>
      </div>
    );
  }

  return (
    <div className="history-panel">
      <h2>Interaction History</h2>
      {loading ? (
        <p className="muted">Loading...</p>
      ) : items.length === 0 ? (
        <p className="muted">No interactions logged yet.</p>
      ) : (
        <ul className="history-list">
          {items.map((item) => (
            <li key={item.id} className="history-item">
              <div className="history-meta">
                <span className={`type-badge ${item.interaction_type}`}>
                  {item.interaction_type}
                </span>
                <span className="date">{item.interaction_date}</span>
                <span className={`sentiment ${item.sentiment}`}>{item.sentiment}</span>
              </div>
              <p className="summary">{item.ai_summary || item.raw_notes || "No notes"}</p>
              {item.products_discussed && (
                <p className="tags">Products: {item.products_discussed}</p>
              )}
              <div className="history-actions">
                <span className="source-badge">{item.source}</span>
                <button type="button" onClick={() => dispatch(startEdit(item))}>
                  Edit
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
