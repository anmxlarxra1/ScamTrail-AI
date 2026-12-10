import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Landing from "./pages/Landing";
import Dashboard from "./pages/Dashboard";
import Analyzer from "./pages/Analyzer";
import ScamTrail from "./pages/ScamTrail";
import Model from "./pages/Model";
import Results from "./pages/Results";
import HistoryPage from "./pages/History";
import Analytics from "./pages/Analytics";
import Assistant from "./pages/Assistant";
import About from "./pages/About";
import NotFound from "./pages/NotFound";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route element={<Layout />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/analyze" element={<Analyzer />} />
        <Route path="/scamtrail" element={<ScamTrail />} />
        <Route path="/model" element={<Model />} />
        <Route path="/results/:id" element={<Results />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/analytics" element={<Analytics />} />
        <Route path="/assistant" element={<Assistant />} />
        <Route path="/about" element={<About />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
