import { DashboardPage } from "./pages/DashboardPage";
import { LiveStateProvider } from "./store/liveState";

export default function App() {
  return (
    <LiveStateProvider>
      <div style={{ fontFamily: "sans-serif", padding: "2rem" }}>
        <DashboardPage />
      </div>
    </LiveStateProvider>
  );
}
