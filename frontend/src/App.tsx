import { useCallback, useEffect, useState } from "react";
import type { HealthOut } from "./types/api";
import { apiClient } from "./lib/apiClient";
import { extractErrorMessage } from "./lib/formatters";
import { Layout, type NavRoute } from "./components/Layout";
import { ApplicationsPage } from "./pages/ApplicationsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { RemindersPage } from "./pages/RemindersPage";
import { ResumesPage } from "./pages/ResumesPage";

const VALID_ROUTES: NavRoute[] = [
  "dashboard",
  "applications",
  "resumes",
  "reminders",
];

function readRouteFromHash(): NavRoute {
  const hash = window.location.hash.replace(/^#\/?/, "").toLowerCase();
  return VALID_ROUTES.includes(hash as NavRoute)
    ? (hash as NavRoute)
    : "dashboard";
}

export default function App() {
  const [route, setRoute] = useState<NavRoute>(() => readRouteFromHash());
  const [health, setHealth] = useState<HealthOut | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [healthLoading, setHealthLoading] = useState(true);

  const navigate = useCallback((next: NavRoute) => {
    setRoute(next);
    window.location.hash = `#/${next}`;
  }, []);

  const refreshHealth = useCallback(async () => {
    setHealthLoading(true);
    setHealthError(null);
    try {
      const data = await apiClient.getHealth();
      setHealth(data);
    } catch (err) {
      setHealth(null);
      setHealthError(extractErrorMessage(err));
    } finally {
      setHealthLoading(false);
    }
  }, []);

  useEffect(() => {
    const onHashChange = () => setRoute(readRouteFromHash());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  useEffect(() => {
    refreshHealth();
    const interval = window.setInterval(refreshHealth, 30_000);
    return () => window.clearInterval(interval);
  }, [refreshHealth]);

  return (
    <Layout
      activeRoute={route}
      onNavigate={navigate}
      health={health}
      healthError={healthError}
      healthLoading={healthLoading}
      onRefreshHealth={refreshHealth}
    >
      {route === "dashboard" && <DashboardPage onNavigate={navigate} />}
      {route === "applications" && <ApplicationsPage />}
      {route === "resumes" && <ResumesPage />}
      {route === "reminders" && <RemindersPage />}
    </Layout>
  );
}
