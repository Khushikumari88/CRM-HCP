import { useDispatch, useSelector } from "react-redux";
import { selectHcp } from "../slices/hcpSlice";
import { fetchInteractions } from "../slices/interactionSlice";
import { setActiveTab } from "../slices/interactionSlice";
import StructuredForm from "./StructuredForm";
import ChatInterface from "./ChatInterface";
import InteractionHistory from "./InteractionHistory";

export default function LogInteractionScreen() {
  const dispatch = useDispatch();
  const { items: hcps, selectedHcp, loading: hcpsLoading } = useSelector((s) => s.hcp);
  const { activeTab } = useSelector((s) => s.interaction);

  const handleSelectHcp = (hcp) => {
    dispatch(selectHcp(hcp));
    dispatch(fetchInteractions(hcp.id));
  };

  return (
    <div className="log-screen">
      <aside className="hcp-sidebar">
        <h2>Select HCP</h2>
        {hcpsLoading ? (
          <p className="muted">Loading HCPs...</p>
        ) : (
          <ul className="hcp-list">
            {hcps.map((hcp) => (
              <li key={hcp.id}>
                <button
                  type="button"
                  className={`hcp-card ${selectedHcp?.id === hcp.id ? "selected" : ""}`}
                  onClick={() => handleSelectHcp(hcp)}
                >
                  <strong>
                    Dr. {hcp.first_name} {hcp.last_name}
                  </strong>
                  <span>{hcp.specialty}</span>
                  <span className="muted">{hcp.institution}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </aside>

      <section className="log-main">
        {!selectedHcp ? (
          <div className="empty-state">
            <h2>Log Interaction</h2>
            <p>Select an HCP from the sidebar to begin logging an interaction.</p>
          </div>
        ) : (
          <>
            <div className="hcp-banner">
              <div>
                <h2>
                  Dr. {selectedHcp.first_name} {selectedHcp.last_name}
                </h2>
                <p>
                  {selectedHcp.specialty} · {selectedHcp.institution} · {selectedHcp.city},{" "}
                  {selectedHcp.state}
                </p>
              </div>
              <div className="tab-toggle">
                <button
                  type="button"
                  className={activeTab === "form" ? "active" : ""}
                  onClick={() => dispatch(setActiveTab("form"))}
                >
                  Structured Form
                </button>
                <button
                  type="button"
                  className={activeTab === "chat" ? "active" : ""}
                  onClick={() => dispatch(setActiveTab("chat"))}
                >
                  AI Chat
                </button>
              </div>
            </div>

            {activeTab === "form" ? <StructuredForm /> : <ChatInterface />}
          </>
        )}
      </section>

      <aside className="history-sidebar">
        <InteractionHistory />
      </aside>
    </div>
  );
}
