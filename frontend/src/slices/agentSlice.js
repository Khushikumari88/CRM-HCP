import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { api } from "../api";

export const sendChatMessage = createAsyncThunk(
  "agent/sendChatMessage",
  async ({ messages, hcpId, threadId, loggedBy }) => {
    return api.agentChat({
      messages,
      hcp_id: hcpId,
      thread_id: threadId,
      logged_by: loggedBy,
    });
  }
);

const agentSlice = createSlice({
  name: "agent",
  initialState: {
    messages: [
      {
        role: "assistant",
        content:
          "Hi! I'm your CRM assistant. Tell me about your HCP interaction — who you met, what you discussed, and any follow-up needed. I can search HCPs, log interactions, and suggest next steps.",
      },
    ],
    threadId: null,
    loading: false,
    lastInteractionId: null,
    toolCalls: [],
    error: null,
  },
  reducers: {
    addUserMessage: (state, action) => {
      state.messages.push({ role: "user", content: action.payload });
    },
    resetChat: (state) => {
      state.messages = [
        {
          role: "assistant",
          content:
            "Hi! I'm your CRM assistant. Tell me about your HCP interaction — who you met, what you discussed, and any follow-up needed.",
        },
      ];
      state.threadId = null;
      state.lastInteractionId = null;
      state.toolCalls = [];
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.loading = false;
        state.messages.push({ role: "assistant", content: action.payload.reply });
        state.threadId = action.payload.thread_id;
        state.lastInteractionId = action.payload.interaction_id;
        state.toolCalls = action.payload.tool_calls || [];
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message;
        state.messages.push({
          role: "assistant",
          content: "Sorry, I encountered an error. Please try again.",
        });
      });
  },
});

export const { addUserMessage, resetChat } = agentSlice.actions;
export default agentSlice.reducer;
