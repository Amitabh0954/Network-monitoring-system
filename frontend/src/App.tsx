import { DashboardPage } from "./pages/DashboardPage";
import { LiveStateProvider } from "./store/liveState";

export default function App() {
  return (
    <LiveStateProvider>
      <DashboardPage />
    </LiveStateProvider>
  );
}
