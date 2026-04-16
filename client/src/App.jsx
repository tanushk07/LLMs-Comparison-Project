import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import PromptPage from './pages/PromptPage';
import PromptDetailsPage from './pages/PromptDetailsPage';
import DashboardPage from './pages/DashboardPage';
import HistoryPage from './pages/HistoryPage';
import './index.css';

export default function App() {
  return (
    <BrowserRouter>
      {/* ── Navigation Bar ────────────────────────────── */}
      <nav className="navbar">
        <div className="navbar-brand">
          <div className="brand-icon">AI</div>
          <span>LLM Eval Dashboard</span>
        </div>
        <div className="navbar-links">
          <NavLink
            to="/"
            end
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            Evaluate
          </NavLink>
          <NavLink
            to="/dashboard"
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            Dashboard
          </NavLink>
          <NavLink
            to="/history"
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            History
          </NavLink>
        </div>
      </nav>

      {/* ── Page Content ──────────────────────────────── */}
      <main className="app-container">
        <Routes>
          <Route path="/" element={<PromptPage />} />
          <Route path="/prompt/:id" element={<PromptDetailsPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/history" element={<HistoryPage />} />
        </Routes>
      </main>
    </BrowserRouter>
  );
}
