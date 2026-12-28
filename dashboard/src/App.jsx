import { BrowserRouter as Router, Routes, Route, NavLink } from 'react-router-dom';
import { LayoutDashboard, MapPin, BarChart3, Wallet, FileText, Settings, Bell, Sparkles, Globe } from 'lucide-react';
import Dashboard from './pages/Dashboard';
import IssueMap from './pages/IssueMap';
import Analytics from './pages/Analytics';
import FundTracking from './pages/FundTracking';
import Reports from './pages/Reports';

function App() {
    return (
        <Router basename="/dashboard">
            <div className="app-container">
                <aside className="sidebar">
                    <div className="logo">
                        <div className="logo-icon">
                            <Sparkles size={24} color="white" />
                        </div>
                        <h1>CivicLens</h1>
                    </div>

                    <nav>
                        <div className="nav-section">
                            <h3>Overview</h3>
                            <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                                <LayoutDashboard size={20} />
                                Dashboard
                            </NavLink>
                            <NavLink to="/map" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                                <MapPin size={20} />
                                Issue Map
                            </NavLink>
                            <NavLink to="/analytics" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                                <BarChart3 size={20} />
                                Analytics
                            </NavLink>
                        </div>

                        <div className="nav-section">
                            <h3>Management</h3>
                            <NavLink to="/funds" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                                <Wallet size={20} />
                                Fund Tracking
                            </NavLink>
                            <NavLink to="/reports" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                                <FileText size={20} />
                                Reports
                            </NavLink>
                        </div>

                        <div className="nav-section">
                            <h3>System</h3>
                            <NavLink to="/settings" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                                <Settings size={20} />
                                Settings
                            </NavLink>
                            <a href="http://localhost:3001" className="nav-link" target="_blank" rel="noopener noreferrer">
                                <Globe size={20} />
                                Visit Website
                            </a>
                        </div>
                    </nav>
                </aside>

                <main className="main-content">
                    <Routes>
                        <Route path="/" element={<Dashboard />} />
                        <Route path="/map" element={<IssueMap />} />
                        <Route path="/analytics" element={<Analytics />} />
                        <Route path="/funds" element={<FundTracking />} />
                        <Route path="/reports" element={<Reports />} />
                    </Routes>
                </main>
            </div>
        </Router>
    );
}

export default App;
