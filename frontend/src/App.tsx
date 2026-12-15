import { Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/layout/AppLayout";
import AssetCreate from "./pages/AssetCreate";
import AssetDetail from "./pages/AssetDetail";
import Assets from "./pages/Assets";
import Dashboard from "./pages/Dashboard";
import EmployeeDetail from "./pages/EmployeeDetail";
import Employees from "./pages/Employees";
import NotFound from "./pages/NotFound";
import SubscriptionCreate from "./pages/SubscriptionCreate";
import SubscriptionDetail from "./pages/SubscriptionDetail";
import Subscriptions from "./pages/Subscriptions";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<Dashboard />} />
        <Route path="employees" element={<Employees />} />
        <Route path="employees/:id" element={<EmployeeDetail />} />
        <Route path="assets" element={<Assets />} />
        <Route path="assets/new" element={<AssetCreate />} />
        <Route path="assets/:id" element={<AssetDetail />} />
        <Route path="subscriptions" element={<Subscriptions />} />
        <Route path="subscriptions/new" element={<SubscriptionCreate />} />
        <Route path="subscriptions/:id" element={<SubscriptionDetail />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
