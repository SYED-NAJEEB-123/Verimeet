import React, { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { getToken } from "./lib/api";
import { LandingPage } from "./pages/LandingPage";

const LoginPage = lazy(() => import("./pages/LoginPage").then((m) => ({ default: m.LoginPage })));
const DashboardPage = lazy(() => import("./pages/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const UploadPage = lazy(() => import("./pages/UploadPage").then((m) => ({ default: m.UploadPage })));
const MeetingDetailPage = lazy(() => import("./pages/MeetingDetailPage").then((m) => ({ default: m.MeetingDetailPage })));
const ReviewPage = lazy(() => import("./pages/ReviewPage").then((m) => ({ default: m.ReviewPage })));
const TasksKanbanPage = lazy(() => import("./pages/TasksKanbanPage").then((m) => ({ default: m.TasksKanbanPage })));
const DecisionTimelinePage = lazy(() => import("./pages/DecisionTimelinePage").then((m) => ({ default: m.DecisionTimelinePage })));
const DecisionsAtRiskPage = lazy(() => import("./pages/DecisionsAtRiskPage").then((m) => ({ default: m.DecisionsAtRiskPage })));
const SearchPage = lazy(() => import("./pages/SearchPage").then((m) => ({ default: m.SearchPage })));
const EvaluationPage = lazy(() => import("./pages/EvaluationPage").then((m) => ({ default: m.EvaluationPage })));
const SeriesCommitmentsPage = lazy(() => import("./pages/SeriesCommitmentsPage").then((m) => ({ default: m.SeriesCommitmentsPage })));
const MeetingMinutesPage = lazy(() => import("./pages/MeetingMinutesPage").then((m) => ({ default: m.MeetingMinutesPage })));

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } },
});

const RequireAuth: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  if (!getToken()) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

const RouteFallback = () => (
  <div className="min-h-screen bg-[#0A0B0E] text-[#9A978D] flex items-center justify-center font-mono text-xs">
    Loading VeriMeet...
  </div>
);

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Suspense fallback={<RouteFallback />}>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/evaluation" element={<EvaluationPage />} />

            <Route path="/dashboard" element={<RequireAuth><DashboardPage /></RequireAuth>} />
            <Route path="/upload" element={<RequireAuth><UploadPage /></RequireAuth>} />
            <Route path="/series" element={<RequireAuth><SeriesCommitmentsPage /></RequireAuth>} />
            <Route path="/series/:id/commitments" element={<RequireAuth><SeriesCommitmentsPage /></RequireAuth>} />
            <Route path="/meetings/:id" element={<RequireAuth><MeetingDetailPage /></RequireAuth>} />
            <Route path="/meetings/:id/minutes" element={<RequireAuth><MeetingMinutesPage /></RequireAuth>} />
            <Route path="/meetings/:id/review" element={<RequireAuth><ReviewPage /></RequireAuth>} />
            <Route path="/tasks" element={<RequireAuth><TasksKanbanPage /></RequireAuth>} />
            <Route path="/timeline" element={<RequireAuth><DecisionTimelinePage /></RequireAuth>} />
            <Route path="/at-risk" element={<RequireAuth><DecisionsAtRiskPage /></RequireAuth>} />
            <Route path="/search" element={<RequireAuth><SearchPage /></RequireAuth>} />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
