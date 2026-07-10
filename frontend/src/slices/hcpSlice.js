import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { api } from "../api";

export const fetchHcps = createAsyncThunk("hcp/fetchHcps", async (query) => {
  return api.listHcps(query);
});

export const seedData = createAsyncThunk("hcp/seedData", async () => {
  return api.seed();
});

const hcpSlice = createSlice({
  name: "hcp",
  initialState: {
    items: [],
    total: 0,
    selectedHcp: null,
    loading: false,
    error: null,
  },
  reducers: {
    selectHcp: (state, action) => {
      state.selectedHcp = action.payload;
    },
    clearSelectedHcp: (state) => {
      state.selectedHcp = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchHcps.fulfilled, (state, action) => {
        state.loading = false;
        state.items = action.payload.items;
        state.total = action.payload.total;
      })
      .addCase(fetchHcps.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message;
      });
  },
});

export const { selectHcp, clearSelectedHcp } = hcpSlice.actions;
export default hcpSlice.reducer;
