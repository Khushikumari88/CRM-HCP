import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { addUserMessage, sendChatMessage, resetChat } from "../slices/agentSlice";
import { fetchInteractions } from "../slices/interactionSlice";

export default function ChatInterface() {
  const dispatch = useDispatch();
  const { selectedHcp } = useSelector((s) => s.hcp);
  const { messages, loading, threadId, lastInteractionId, toolCalls } = useSelector(
    (s) => s.agent
  );
  const [input, setInput] = useState("");

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userText = input.trim();
    setInput("");
    dispatch(addUserMessage(userText));

    const chatMessages = [
      ...messages.filter((m) => m.role !== "assistant" || messages.indexOf(m) > 0),
      { role: "user", content: userText },
    ].map(({ role, content }) => ({ role, content }));

    await dispatch(
      sendChatMessage({
        messages: chatMessages,
        hcpId: selectedHcp.id,
        threadId,
        loggedBy: "field_rep",
      })
    );

    if (selectedHcp) {
      dispatch(fetchInteractions(selectedHcp.id));
    }
  };

  return (
    <div className="chat-interface">
      <div className="chat-header">
        <span className="badge">Powered by LangGraph + Groq</span>
        <button type="button" className="btn-text" onClick={() => dispatch(resetChat())}>
          New conversation
        </button>
      </div>

      <div className="chat-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`chat-bubble ${msg.role}`}>
            {msg.content}
          </div>
        ))}
        {loading && <div className="chat-bubble assistant typing">Thinking...</div>}
      </div>

      {toolCalls.length > 0 && (
        <div className="tool-calls">
          <h4>Agent Tools Used</h4>
          <ul>
            {toolCalls.map((tc, i) => (
              <li key={i}>
                <code>{tc.name}</code>
              </li>
            ))}
          </ul>
        </div>
      )}

      {lastInteractionId && (
        <div className="alert success">
          Interaction #{lastInteractionId} logged via AI agent.
        </div>
      )}

      <form className="chat-input-form" onSubmit={handleSend}>
        <textarea
          rows={2}
          placeholder={`e.g. "Had a 30-min visit with Dr. ${selectedHcp.last_name}. Discussed Cardiovax efficacy data. She's interested but wants formulary review. Follow up next week."`}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              handleSend(e);
            }
          }}
        />
        <button type="submit" className="btn-primary" disabled={loading || !input.trim()}>
          Send
        </button>
      </form>

      <div className="chat-suggestions">
        <span>Try:</span>
        {[
          "Show recent interactions",
          "Suggest follow-up actions",
          "What are Cardiovax talking points?",
        ].map((s) => (
          <button key={s} type="button" onClick={() => setInput(s)}>
            {s}
          </button>
        ))}
      </div>
    </div>
  );
}
