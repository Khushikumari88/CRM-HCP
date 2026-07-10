import { useEffect } from "react";
import { useDispatch } from "react-redux";
import { fetchHcps, seedData } from "./slices/hcpSlice";
import LogInteractionScreen from "./components/LogInteractionScreen";

export default function App() {
  const dispatch = useDispatch();

  useEffect(() => {
    dispatch(seedData()).then(() => dispatch(fetchHcps()));
  }, [dispatch]);

  return (
    <div className="app">
      <header className="app-header">
        <div className="brand">
          <span className="brand-icon">Rx</span>
          <div>
            <h1>CRM HCP Module</h1>
            <p>AI-First Interaction Logging for Field Representatives</p>
          </div>
        </div>
      </header>
      <main>
        <LogInteractionScreen />
      </main>
    </div>
  );
}
