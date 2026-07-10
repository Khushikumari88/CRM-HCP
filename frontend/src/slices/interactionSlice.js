import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { api } from "../api";

export const fetchInteractions = createAsyncThunk(
  "interaction/fetchInteractions",
  async (hcpId) => api.listInteractions(hcpId)
);

export const submitInteraction = createAsyncThunk(
  "interaction/submitInteraction",
  async (data) => api.createInteraction(data)
);

export const updateInteraction = createAsyncThunk(
  "interaction/updateInteraction",
  async ({ id, data }) => api.updateInteraction(id, data)
);

const initialForm = {
  interaction_type: "visit",
  interaction_date: new Date().toISOString().split("T")[0],
  duration_minutes: 30,
  products_discussed: "",
  key_topics: "",
  sentiment: "neutral",
  outcome: "",
  follow_up_required: false,
  follow_up_date: "",
  raw_notes: "",
  logged_by: "field_rep",
  source: "form",
};

const interactionSlice = createSlice({
  name: "interaction",
  initialState: {
    items: [],
    total: 0,
    form: { ...initialForm },
    aiSummary: null,
    loading: false,
    submitting: false,
    error: null,
    successMessage: null,
    activeTab: "form",
    editingId: null,
  },
  reducers: {
    setActiveTab: (state, action) => {
      state.activeTab = action.payload;
    },
    updateFormField: (state, action) => {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    resetForm: (state) => {
      state.form = { ...initialForm };
      state.aiSummary = null;
      state.successMessage = null;
      state.editingId = null;
    },
    setAiSummary: (state, action) => {
      state.aiSummary = action.payload;
    },
    startEdit: (state, action) => {
      const item = action.payload;
      state.editingId = item.id;
      state.form = {
        interaction_type: item.interaction_type,
        interaction_date: item.interaction_date,
        duration_minutes: item.duration_minutes || "",
        products_discussed: item.products_discussed || "",
        key_topics: item.key_topics || "",
        sentiment: item.sentiment || "neutral",
        outcome: item.outcome || "",
        follow_up_required: item.follow_up_required,
        follow_up_date: item.follow_up_date || "",
        raw_notes: item.raw_notes || "",
        logged_by: item.logged_by || "field_rep",
        source: item.source || "form",
      };
      state.aiSummary = item.ai_summary;
      state.activeTab = "form";
    },
    clearSuccess: (state) => {
      state.successMessage = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.pending, (state) => {
        state.loading = true;
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.loading = false;
        state.items = action.payload.items;
        state.total = action.payload.total;
      })
      .addCase(fetchInteractions.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message;
      })
      .addCase(submitInteraction.pending, (state) => {
        state.submitting = true;
        state.error = null;
      })
      .addCase(submitInteraction.fulfilled, (state) => {
        state.submitting = false;
        state.successMessage = "Interaction logged successfully.";
        state.form = { ...initialForm };
        state.aiSummary = null;
        state.editingId = null;
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.submitting = false;
        state.error = action.error.message;
      })
      .addCase(updateInteraction.fulfilled, (state) => {
        state.submitting = false;
        state.successMessage = "Interaction updated successfully.";
        state.form = { ...initialForm };
        state.aiSummary = null;
        state.editingId = null;
      });
  },
});

export const {
  setActiveTab,
  updateFormField,
  resetForm,
  setAiSummary,
  startEdit,
  clearSuccess,
} = interactionSlice.actions;
export default interactionSlice.reducer;
