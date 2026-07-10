import { useDispatch, useSelector } from "react-redux";
import { api } from "../api";
import {
  updateFormField,
  resetForm,
  setAiSummary,
  submitInteraction,
  updateInteraction,
  fetchInteractions,
  clearSuccess,
} from "../slices/interactionSlice";

const INTERACTION_TYPES = ["call", "visit", "email", "conference"];
const SENTIMENTS = ["positive", "neutral", "negative"];

export default function StructuredForm() {
  const dispatch = useDispatch();
  const { selectedHcp } = useSelector((s) => s.hcp);
  const { form, aiSummary, submitting, successMessage, error, editingId } = useSelector(
    (s) => s.interaction
  );

  const handleChange = (field) => (e) => {
    const value =
      e.target.type === "checkbox" ? e.target.checked : e.target.value;
    dispatch(updateFormField({ field, value }));
  };

  const handleSummarize = async () => {
    if (!form.raw_notes.trim()) return;
    const result = await api.summarize({
      raw_notes: form.raw_notes,
      hcp_name: `Dr. ${selectedHcp.first_name} ${selectedHcp.last_name}`,
    });
    dispatch(setAiSummary(result.summary));
    if (result.extracted.products_discussed && !form.products_discussed) {
      dispatch(
        updateFormField({
          field: "products_discussed",
          value: result.extracted.products_discussed,
        })
      );
    }
    if (result.extracted.key_topics && !form.key_topics) {
      dispatch(updateFormField({ field: "key_topics", value: result.extracted.key_topics }));
    }
    if (result.extracted.sentiment && form.sentiment === "neutral") {
      dispatch(updateFormField({ field: "sentiment", value: result.extracted.sentiment }));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const payload = {
      ...form,
      hcp_id: selectedHcp.id,
      duration_minutes: form.duration_minutes ? Number(form.duration_minutes) : null,
      follow_up_date: form.follow_up_date || null,
    };

    if (editingId) {
      await dispatch(updateInteraction({ id: editingId, data: payload }));
    } else {
      await dispatch(submitInteraction(payload));
    }
    dispatch(fetchInteractions(selectedHcp.id));
  };

  return (
    <form className="structured-form" onSubmit={handleSubmit}>
      {successMessage && (
        <div className="alert success">
          {successMessage}
          <button type="button" onClick={() => dispatch(clearSuccess())}>
            ×
          </button>
        </div>
      )}
      {error && <div className="alert error">{error}</div>}

      <div className="form-grid">
        <label>
          Interaction Type
          <select value={form.interaction_type} onChange={handleChange("interaction_type")}>
            {INTERACTION_TYPES.map((t) => (
              <option key={t} value={t}>
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </option>
            ))}
          </select>
        </label>

        <label>
          Date
          <input
            type="date"
            value={form.interaction_date}
            onChange={handleChange("interaction_date")}
            required
          />
        </label>

        <label>
          Duration (minutes)
          <input
            type="number"
            min="1"
            value={form.duration_minutes}
            onChange={handleChange("duration_minutes")}
          />
        </label>

        <label>
          Sentiment
          <select value={form.sentiment} onChange={handleChange("sentiment")}>
            {SENTIMENTS.map((s) => (
              <option key={s} value={s}>
                {s.charAt(0).toUpperCase() + s.slice(1)}
              </option>
            ))}
          </select>
        </label>
      </div>

      <label>
        Products Discussed
        <input
          type="text"
          placeholder="e.g. Cardiovax, Oncolyte"
          value={form.products_discussed}
          onChange={handleChange("products_discussed")}
        />
      </label>

      <label>
        Key Topics
        <input
          type="text"
          placeholder="e.g. dosing, side effects, formulary"
          value={form.key_topics}
          onChange={handleChange("key_topics")}
        />
      </label>

      <label>
        Outcome
        <input
          type="text"
          placeholder="Brief outcome of the interaction"
          value={form.outcome}
          onChange={handleChange("outcome")}
        />
      </label>

      <label className="full-width">
        Notes
        <textarea
          rows={5}
          placeholder="Describe the interaction in your own words..."
          value={form.raw_notes}
          onChange={handleChange("raw_notes")}
        />
      </label>

      <div className="form-actions-inline">
        <button type="button" className="btn-secondary" onClick={handleSummarize}>
          AI Summarize
        </button>
      </div>

      {aiSummary && (
        <div className="ai-summary-box">
          <h4>AI Summary</h4>
          <p>{aiSummary}</p>
        </div>
      )}

      <label className="checkbox-label">
        <input
          type="checkbox"
          checked={form.follow_up_required}
          onChange={handleChange("follow_up_required")}
        />
        Follow-up required
      </label>

      {form.follow_up_required && (
        <label>
          Follow-up Date
          <input
            type="date"
            value={form.follow_up_date}
            onChange={handleChange("follow_up_date")}
          />
        </label>
      )}

      <div className="form-actions">
        <button type="button" className="btn-secondary" onClick={() => dispatch(resetForm())}>
          Reset
        </button>
        <button type="submit" className="btn-primary" disabled={submitting}>
          {submitting ? "Saving..." : editingId ? "Update Interaction" : "Log Interaction"}
        </button>
      </div>
    </form>
  );
}
