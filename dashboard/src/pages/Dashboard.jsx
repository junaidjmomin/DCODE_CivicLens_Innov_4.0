import { useState, useEffect, useRef } from 'react';
import { AlertTriangle, CheckCircle, Clock, TrendingUp, Sparkles, MapPin, RefreshCw, Wifi, WifiOff } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import api from '../services/api';

const ISSUE_TYPE_COLORS = {
    pothole: '#ef4444',
    open_manhole: '#dc2626',
    water_leakage: '#3b82f6',
    broken_streetlight: '#f59e0b',
    garbage_overflow: '#84cc16',
    road_damage: '#f97316',
    drainage_block: '#8b5cf6',
    other: '#64748b'
};

// WebSocket URL
const WS_URL = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/dashboard`;

function Dashboard() {
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [wsConnected, setWsConnected] = useState(false);
    const [liveUpdates, setLiveUpdates] = useState([]);
    const wsRef = useRef(null);
    const [metrics, setMetrics] = useState({
        totalIssues: 0,
        pendingIssues: 0,
        resolvedToday: 0,
        criticalIssues: 0
    });
    const [recentIssues, setRecentIssues] = useState([]);
    const [issueTypes, setIssueTypes] = useState([]);
    const [trendData, setTrendData] = useState([]);

    const [aiInsight, setAiInsight] = useState({
        summary: "Loading AI insights...",
        recommendations: []
    });

    // Surveyor Activity Feed
    const [surveyorActivity, setSurveyorActivity] = useState([]);

    // ===== WebSocket Connection for Real-time Updates =====
    useEffect(() => {
        const connectWebSocket = () => {
            try {
                const wsUrl = window.location.hostname === 'localhost'
                    ? 'ws://localhost:8000/ws/dashboard'
                    : `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/dashboard`;

                wsRef.current = new WebSocket(wsUrl);

                wsRef.current.onopen = () => {
                    console.log('🔌 Dashboard WebSocket connected');
                    setWsConnected(true);
                };

                wsRef.current.onmessage = (event) => {
                    const data = JSON.parse(event.data);
                    console.log('📨 WebSocket message:', data);

                    switch (data.type) {
                        case 'NEW_ISSUE':
                            setLiveUpdates(prev => [{
                                type: 'new',
                                message: `New issue: ${data.data.title}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data,
                                priorityOverride: data.data.priority_override,
                                duplicateInfo: data.data.duplicate_info
                            }, ...prev.slice(0, 9)]);

                            setMetrics(prev => ({
                                ...prev,
                                totalIssues: prev.totalIssues + 1,
                                pendingIssues: prev.pendingIssues + 1,
                                criticalIssues: data.data.priority === 'critical'
                                    ? prev.criticalIssues + 1
                                    : prev.criticalIssues
                            }));

                            setRecentIssues(prev => [data.data, ...prev.slice(0, 4)]);
                            break;

                        case 'STATUS_UPDATE':
                            setLiveUpdates(prev => [{
                                type: 'update',
                                message: `Status: ${data.data.issue.tracking_id} → ${data.data.new_status}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);

                            if (data.data.new_status === 'verified_resolved') {
                                setMetrics(prev => ({
                                    ...prev,
                                    pendingIssues: Math.max(0, prev.pendingIssues - 1),
                                    totalResolved: prev.totalResolved + 1
                                }));
                            }
                            break;

                        case 'PRIORITY_ALERT':
                            setLiveUpdates(prev => [{
                                type: 'alert',
                                message: `⚠️ ALERT: ${data.data.message}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);
                            break;

                        case 'CONNECTED':
                            console.log('✅ WebSocket confirmed:', data.message);
                            break;
                    }
                };

                wsRef.current.onclose = () => {
                    console.log('🔌 WebSocket disconnected, reconnecting...');
                    setWsConnected(false);
                    setTimeout(connectWebSocket, 3000);
                };

                wsRef.current.onerror = (error) => {
                    console.error('WebSocket error:', error);
                    setWsConnected(false);
                };
            } catch (err) {
                console.error('WebSocket connection failed:', err);
                setWsConnected(false);
            }
        };

        connectWebSocket();

        return () => {
            if (wsRef.current) {
                wsRef.current.close();
            }
        };
    }, []);

    const fetchDashboardData = async () => {
        setLoading(true);
        setError(null);
        try {
            console.log('📊 Fetching real-time dashboard analytics...');

            // 1. Fetch Overview Metrics
            const metricsData = await api.getDashboardStats();
            console.log('📊 Metrics:', metricsData);
            setMetrics({
                totalIssues: metricsData.total_issues || 0,
                pendingIssues: metricsData.pending_issues || 0,
                totalResolved: metricsData.resolved_issues || 0,
                criticalIssues: metricsData.critical_issues || 0,
                issuesToday: metricsData.issues_today || 0,
                issuesThisWeek: metricsData.issues_this_week || 0
            });

            // 2. Fetch Recent Issues for the table & Activity Feed
            const issuesResponse = await api.getIssues({ limit: 10 });
            const recentIssuesList = issuesResponse.items || issuesResponse || [];
            // Show the top 5 most recent issues
            setRecentIssues(recentIssuesList.slice(0, 5));

            // Set surveyor activity (latest 4 with images)
            const activity = recentIssuesList
                .filter(i => i.image_urls && i.image_urls.length > 0)
                .slice(0, 4);
            setSurveyorActivity(activity);

            // 3. Fetch Issue Breakdown (Pie Chart)
            const breakdownData = await api.getIssueTypeBreakdown();
            const typeData = breakdownData.map(item => ({
                name: item.issue_type.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()),
                value: item.count,
                color: ISSUE_TYPE_COLORS[item.issue_type] || '#64748b'
            }));
            setIssueTypes(typeData);

            // 4. Fetch Trends (Line Chart)
            const trends = await api.getAnalyticsTrends();
            const trendMapped = trends.map(t => ({
                date: new Date(t.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
                issues: t.count,
                resolved: t.resolved
            }));
            setTrendData(trendMapped);

            // 5. Fetch AI Summary
            const aiSummary = await api.getAiSummary();
            setAiInsight({
                summary: aiSummary.summary || "AI insight generated from current data.",
                recommendations: aiSummary.recommendations || []
            });

        } catch (err) {
            console.error('📊 Failed to fetch dashboard data:', err);
            setError(`Failed to load real data: ${err.message}. Using fallback.`);

            // Revert to manual calculation or defaults if endpoints fail
            try {
                const issuesResponse = await api.getIssues({ limit: 100 });
                const issues = issuesResponse.items || issuesResponse || [];
                const totalIssues = issues.length;
                const pendingIssues = issues.filter(i => !['verified_resolved', 'rejected'].includes(i.status)).length;
                const criticalIssues = issues.filter(i => i.priority === 'critical').length;
                setMetrics({ totalIssues, pendingIssues, resolvedToday: 0, criticalIssues });
            } catch (fallbackErr) {
                setMetrics({ totalIssues: 0, pendingIssues: 0, resolvedToday: 0, criticalIssues: 0 });
            }
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchDashboardData();
        // Refresh every 30 seconds
        const interval = setInterval(fetchDashboardData, 30000);
        return () => clearInterval(interval);
    }, []);

    return (
        <div>
            <div className="page-header">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                        <h1>Dashboard</h1>
                        <p>Real-time civic issue monitoring and AI-powered insights</p>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                        {/* WebSocket Status Indicator */}
                        <div style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.5rem',
                            padding: '0.5rem 1rem',
                            borderRadius: '9999px',
                            background: wsConnected ? 'rgba(34, 197, 94, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                            color: wsConnected ? '#22c55e' : '#ef4444',
                            fontSize: '0.875rem',
                            fontWeight: 500
                        }}>
                            {wsConnected ? <Wifi size={16} /> : <WifiOff size={16} />}
                            {wsConnected ? 'Live' : 'Offline'}
                        </div>
                        <button
                            onClick={fetchDashboardData}
                            className="btn btn-secondary"
                            disabled={loading}
                            style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}
                        >
                            <RefreshCw size={16} className={loading ? 'spinning' : ''} />
                            Refresh
                        </button>
                    </div>
                </div>
            </div>

            {error && (
                <div className="alert alert-warning" style={{ marginBottom: '1rem' }}>
                    {error}
                </div>
            )}

            {/* AI Insight Banner */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', marginBottom: '1.5rem' }}>
                <div className="ai-insight" style={{ marginBottom: 0 }}>
                    <div className="ai-insight-header">
                        <Sparkles size={18} />
                        AI Strategic Summary
                    </div>
                    <p>{aiInsight.summary}</p>
                </div>
                <div className="card" style={{ padding: '1rem', display: 'flex', alignItems: 'center', gap: '1rem', background: 'rgba(59, 130, 246, 0.05)' }}>
                    <div className="metric-icon" style={{ marginBottom: 0, width: 40, height: 40, background: 'rgba(59, 130, 246, 0.1)' }}>
                        <Wifi size={20} />
                    </div>
                    <div>
                        <div style={{ fontSize: '0.875rem', fontWeight: 600 }}>Real-time Node Status</div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                            {wsConnected ? 'Connected to Live Blockchain Gateway' : 'Syncing with Local Database...'}
                        </div>
                    </div>
                </div>
            </div>

            {/* Live Surveyor activity Feed - "Surveyor Section" reflection */}
            <div style={{ marginBottom: '2rem' }}>
                <div className="card-header" style={{ marginBottom: '1rem' }}>
                    <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <MapPin size={18} />
                        Live Surveyor Feed
                    </h3>
                    <span style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Latest verified uploads from the field</span>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem' }}>
                    {surveyorActivity.length > 0 ? (
                        surveyorActivity.map((issue) => (
                            <div key={issue.id} className="card" style={{ padding: 0, overflow: 'hidden', transition: 'transform 0.2s' }}>
                                <div style={{ height: '140px', position: 'relative', background: '#f3f4f6' }}>
                                    <img
                                        src={issue.image_urls[0]}
                                        alt={issue.title}
                                        style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                                        onError={(e) => { e.target.style.display = 'none'; }}
                                    />
                                    <div style={{ position: 'absolute', top: 8, right: 8 }}>
                                        <span className={`badge ${issue.priority}`} style={{ fontSize: '10px' }}>
                                            {issue.priority.toUpperCase()}
                                        </span>
                                    </div>
                                    <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, padding: '8px', background: 'linear-gradient(to top, rgba(0,0,0,0.8), transparent)', color: 'white', fontSize: '10px' }}>
                                        {issue.address ? issue.address.split(',')[0] : 'Remote Location'}
                                    </div>
                                </div>
                                <div style={{ padding: '12px' }}>
                                    <div style={{ fontWeight: 700, fontSize: '0.875rem', marginBottom: '4px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                        {issue.issue_type.replace('_', ' ').toUpperCase()}
                                    </div>
                                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                                        <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                                            AI Confidence: {(issue.ai_analysis?.confidence * 100 || 85).toFixed(0)}%
                                        </div>
                                        <div style={{ fontSize: '11px', fontWeight: 600, color: 'var(--accent-primary)' }}>
                                            {issue.tracking_id}
                                        </div>
                                    </div>
                                </div>
                            </div>
                        ))
                    ) : (
                        [1, 2, 3, 4].map(i => (
                            <div key={i} className="card" style={{ padding: '2rem', textAlign: 'center', background: 'rgba(0,0,0,0.02)' }}>
                                <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>Awaiting report...</div>
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* Metrics Grid */}
            <div className="metrics-grid">
                <div className="metric-card primary">
                    <div className="metric-icon">
                        <MapPin size={24} />
                    </div>
                    <div className="metric-value">{metrics.totalIssues.toLocaleString()}</div>
                    <div className="metric-label">Total Active Issues</div>
                    <div className="metric-change positive">
                        <TrendingUp size={14} /> Live data from API
                    </div>
                </div>

                <div className="metric-card warning">
                    <div className="metric-icon">
                        <Clock size={24} />
                    </div>
                    <div className="metric-value">{metrics.pendingIssues}</div>
                    <div className="metric-label">Pending Resolution</div>
                    <div className="metric-change">
                        + {(metrics.totalIssues - metrics.totalResolved) || 0} Open
                    </div>
                </div>

                <div className="metric-card success">
                    <div className="metric-icon">
                        <CheckCircle size={24} />
                    </div>
                    <div className="metric-value">{metrics.totalResolved}</div>
                    <div className="metric-label">Total Resolved</div>
                    <div className="metric-change positive">
                        <TrendingUp size={14} /> Resolution rate: {((metrics.totalResolved / metrics.totalIssues) * 100 || 0).toFixed(1)}%
                    </div>
                </div>

                <div className="metric-card danger">
                    <div className="metric-icon">
                        <AlertTriangle size={24} />
                    </div>
                    <div className="metric-value">{metrics.criticalIssues}</div>
                    <div className="metric-label">Critical Priority</div>
                    <div className="metric-change negative">
                        Immediate action needed
                    </div>
                </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', marginBottom: '2rem' }}>
                <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1rem 1.5rem' }}>
                    <div>
                        <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Reported Today</div>
                        <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{metrics.issuesToday || 0}</div>
                    </div>
                    <div style={{ background: 'rgba(59, 130, 246, 0.1)', color: 'var(--accent-primary)', padding: '0.5rem', borderRadius: '8px' }}>
                        <RefreshCw size={20} />
                    </div>
                </div>
                <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1rem 1.5rem' }}>
                    <div>
                        <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Weekly Volume</div>
                        <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{metrics.issuesThisWeek || 0}</div>
                    </div>
                    <div style={{ background: 'rgba(139, 92, 246, 0.1)', color: 'var(--accent-secondary)', padding: '0.5rem', borderRadius: '8px' }}>
                        <TrendingUp size={20} />
                    </div>
                </div>
            </div>

            {/* Dashboard Grid */}
            <div className="dashboard-grid">
                {/* Trend Chart */}
                <div className="card">
                    <div className="card-header">
                        <h3 className="card-title">Issue Trends</h3>
                        <span style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
                            Based on real data
                        </span>
                    </div>
                    <div className="chart-container">
                        {trendData.length > 0 ? (
                            <ResponsiveContainer width="100%" height="100%">
                                <LineChart data={trendData}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                                    <XAxis dataKey="date" stroke="#64748b" />
                                    <YAxis stroke="#64748b" />
                                    <Tooltip
                                        contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }}
                                    />
                                    <Line type="monotone" dataKey="issues" stroke="#3b82f6" strokeWidth={2} dot={false} name="Reported" />
                                    <Line type="monotone" dataKey="resolved" stroke="#22c55e" strokeWidth={2} dot={false} name="Resolved" />
                                </LineChart>
                            </ResponsiveContainer>
                        ) : (
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-secondary)' }}>
                                No trend data available
                            </div>
                        )}
                    </div>
                </div>

                {/* Issue Type Distribution */}
                <div className="card">
                    <div className="card-header">
                        <h3 className="card-title">Issue Distribution</h3>
                    </div>
                    {issueTypes.length > 0 ? (
                        <>
                            <ResponsiveContainer width="100%" height={200}>
                                <PieChart>
                                    <Pie
                                        data={issueTypes}
                                        cx="50%"
                                        cy="50%"
                                        innerRadius={60}
                                        outerRadius={80}
                                        paddingAngle={5}
                                        dataKey="value"
                                    >
                                        {issueTypes.map((entry, index) => (
                                            <Cell key={`cell-${index}`} fill={entry.color} />
                                        ))}
                                    </Pie>
                                    <Tooltip />
                                </PieChart>
                            </ResponsiveContainer>
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', justifyContent: 'center' }}>
                                {issueTypes.map((type) => (
                                    <div key={type.name} style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', fontSize: '0.75rem' }}>
                                        <div style={{ width: 8, height: 8, borderRadius: '50%', background: type.color }} />
                                        {type.name} ({type.value})
                                    </div>
                                ))}
                            </div>
                        </>
                    ) : (
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: 200, color: 'var(--text-secondary)' }}>
                            No issue data available
                        </div>
                    )}
                </div>
            </div>

            {/* Recent Issues Table */}
            <div className="card" style={{ marginTop: '1.5rem' }}>
                <div className="card-header">
                    <h3 className="card-title">Recent Reported Issues</h3>
                    <button className="btn btn-primary">View All</button>
                </div>
                <table className="data-table">
                    <thead>
                        <tr>
                            <th>Preview</th>
                            <th>Tracking ID</th>
                            <th>Type</th>
                            <th>Location</th>
                            <th>Priority</th>
                            <th>Status</th>
                            <th>Risk Score</th>
                            <th>Blockchain</th>
                        </tr>
                    </thead>
                    <tbody>
                        {recentIssues.length > 0 ? recentIssues.map((issue) => (
                            <tr key={issue.id}>
                                <td>
                                    <div style={{ width: 48, height: 48, borderRadius: 8, overflow: 'hidden', border: '1px solid var(--border-color)', background: '#f3f4f6', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                                        {issue.image_urls?.length > 0 ? (
                                            <img
                                                src={issue.image_urls[0]}
                                                alt="issue"
                                                style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                                                onError={(e) => { e.target.style.display = 'none'; e.target.parentElement.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#9ca3af" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/></svg>'; }}
                                            />
                                        ) : (
                                            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#9ca3af" strokeWidth="2"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/></svg>
                                        )}
                                    </div>
                                </td>
                                <td style={{ fontFamily: 'monospace', fontWeight: 600 }}>{issue.tracking_id}</td>
                                <td>
                                    <div style={{ display: 'flex', flexDirection: 'column' }}>
                                        <span style={{ fontWeight: 500 }}>{issue.issue_type?.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}</span>
                                        <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>{issue.ai_analysis?.detected_type || 'Verified'}</span>
                                    </div>
                                </td>
                                <td>
                                    <div title={issue.address} style={{ maxWidth: '150px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                        {issue.address || `${issue.latitude?.toFixed(4)}, ${issue.longitude?.toFixed(4)}`}
                                    </div>
                                </td>
                                <td><span className={`badge ${issue.priority}`}>{issue.priority}</span></td>
                                <td><span className={`badge ${issue.status === 'verified_resolved' ? 'resolved' : 'pending'}`}>{issue.status?.replace('_', ' ')}</span></td>
                                <td>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                        <div className="risk-bar" style={{ width: 60 }}>
                                            <div
                                                className={`risk-bar-fill ${issue.risk_score >= 80 ? 'critical' : issue.risk_score >= 60 ? 'high' : issue.risk_score >= 40 ? 'medium' : 'low'}`}
                                                style={{ width: `${issue.risk_score || 0}%` }}
                                            />
                                        </div>
                                        <span style={{ fontSize: '0.875rem' }}>{Math.round(issue.risk_score || 0)}</span>
                                    </div>
                                </td>
                                <td>
                                    {issue.blockchain_tx_create ? (
                                        <a
                                            href={`https://sepolia.etherscan.io/tx/${issue.blockchain_tx_create}`}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            title="View on Sepolia Etherscan"
                                            style={{ color: '#000' }}
                                        >
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', fontSize: '11px', fontWeight: 600 }}>
                                                <div style={{ width: 6, height: 6, borderRadius: '50%', background: '#000' }} />
                                                ON-CHAIN
                                            </div>
                                        </a>
                                    ) : (
                                        <span style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>Pending</span>
                                    )}
                                </td>
                            </tr>
                        )) : (
                            <tr>
                                <td colSpan={8} style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>
                                    {loading ? 'Loading issues...' : 'No high-priority issues found'}
                                </td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>

            {/* Live Updates Panel */}
            {liveUpdates.length > 0 && (
                <div className="card" style={{ marginTop: '1.5rem' }}>
                    <div className="card-header">
                        <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <span style={{
                                width: 8,
                                height: 8,
                                borderRadius: '50%',
                                background: '#22c55e',
                                animation: 'pulse 2s infinite'
                            }} />
                            Live Updates
                        </h3>
                        <button
                            className="btn btn-secondary"
                            onClick={() => setLiveUpdates([])}
                            style={{ fontSize: '0.75rem', padding: '0.25rem 0.5rem' }}
                        >
                            Clear
                        </button>
                    </div>
                    <div style={{ maxHeight: 200, overflowY: 'auto' }}>
                        {liveUpdates.map((update, index) => (
                            <div
                                key={index}
                                style={{
                                    padding: '0.75rem 1rem',
                                    borderBottom: '1px solid var(--border-color)',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.75rem',
                                    animation: index === 0 ? 'slideIn 0.3s ease' : 'none'
                                }}
                            >
                                <div style={{
                                    width: 8,
                                    height: 8,
                                    borderRadius: '50%',
                                    background: update.type === 'alert' ? '#ef4444'
                                        : update.type === 'new' ? '#3b82f6'
                                            : '#22c55e',
                                    flexShrink: 0
                                }} />
                                <div style={{ flex: 1 }}>
                                    <div style={{ fontSize: '0.875rem' }}>{update.message}</div>
                                </div>
                                <div style={{
                                    fontSize: '0.75rem',
                                    color: 'var(--text-secondary)',
                                    flexShrink: 0
                                }}>
                                    {update.time}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}

export default Dashboard;
