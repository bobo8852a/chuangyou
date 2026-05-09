import { Routes, Route } from "react-router-dom";
import AppLayout from "./components/Layout";
import AuditPage from "./pages/AuditPage";
import HistoryPage from "./pages/HistoryPage";
import DetailPage from "./pages/DetailPage";
import StatsPage from "./pages/StatsPage";
import SettingsPage from "./pages/SettingsPage";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<AuditPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/detail/:id" element={<DetailPage />} />
        <Route path="/stats" element={<StatsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}
