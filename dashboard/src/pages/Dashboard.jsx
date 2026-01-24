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

                            if (['critical', 'high'].includes(data.data.priority)) {
                                setRecentIssues(prev => [data.data, ...prev.slice(0, 4)]);
                            }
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
                                    resolvedToday: prev.resolvedToday + 1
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
            console.log('📊 Fetching dashboard data...');
            console.log('📊 API base URL:', window.location.origin);
            // Fetch issues from API
            const params = { limit: 100 };

            // Check if current user is an engineer/official with assigned ward
            // Need to decode token or get user info from api service
            const user = JSON.parse(localStorage.getItem('user') || '{}');
            if (user && user.role === 'official' && user.assigned_ward_id) {
                params.ward_id = user.assigned_ward_id;
                console.log('👷 Engineer Dashboard: Filtering for Ward', params.ward_id);
            }

            const issuesResponse = await api.getIssues(params);
            console.log('📊 Issues response:', issuesResponse);
            const issues = issuesResponse.items || issuesResponse || [];

            // Calculate metrics from real data
            const now = new Date();
            const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate());

            const totalIssues = issues.length;
            const pendingIssues = issues.filter(i =>
                !['verified_resolved', 'rejected'].includes(i.status)
            ).length;
            const resolvedToday = issues.filter(i =>
                i.resolved_at && new Date(i.resolved_at) >= todayStart
            ).length;
            const criticalIssues = issues.filter(i => i.priority === 'critical').length;

            setMetrics({ totalIssues, pendingIssues, resolvedToday, criticalIssues });

            // Get recent high-priority issues
            const highPriority = issues
                .filter(i => ['critical', 'high'].includes(i.priority))
                .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
                .slice(0, 5);
            setRecentIssues(highPriority);

            // Calculate issue type distribution
            const typeCounts = {};
            issues.forEach(issue => {
                const type = issue.issue_type || 'other';
                typeCounts[type] = (typeCounts[type] || 0) + 1;
            });

            const typeData = Object.entries(typeCounts).map(([name, value]) => ({
                name: name.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()),
                value,
                color: ISSUE_TYPE_COLORS[name] || '#64748b'
            }));
            setIssueTypes(typeData);

            // Generate trend data (group by week)
            const weeklyData = {};
            issues.forEach(issue => {
                const date = new Date(issue.created_at);
                const weekStart = new Date(date);
                weekStart.setDate(date.getDate() - date.getDay());
                const key = weekStart.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });

                if (!weeklyData[key]) {
                    weeklyData[key] = { date: key, issues: 0, resolved: 0 };
                }
                weeklyData[key].issues++;
                if (issue.status === 'verified_resolved') {
                    weeklyData[key].resolved++;
                }
            });
            setTrendData(Object.values(weeklyData).slice(-7));

            // Generate AI insight based on data
            const wardCounts = {};
            issues.forEach(issue => {
                const ward = issue.ward_id || 'unknown';
                wardCounts[ward] = (wardCounts[ward] || 0) + 1;
            });

            const topWard = Object.entries(wardCounts).sort((a, b) => b[1] - a[1])[0];
            const drainageIssues = issues.filter(i => i.issue_type === 'drainage_block').length;

            setAiInsight({
                summary: `${criticalIssues} critical issues require immediate attention. ${drainageIssues} drainage issues detected - monsoon preparedness recommended. Most active ward has ${topWard ? topWard[1] : 0} reports.`,
                recommendations: [
                    criticalIssues > 0 ? `Deploy emergency teams for ${criticalIssues} critical issues` : 'No critical issues currently',
                    drainageIssues > 0 ? `Clear ${drainageIssues} drainage blockages before monsoon` : 'Drainage systems clear',
                    `Review ${pendingIssues} pending issues for SLA compliance`
                ]
            });

        } catch (err) {
            console.error('📊 Failed to fetch dashboard data:', err);
            console.error('📊 Error name:', err.name);
            console.error('📊 Error message:', err.message);
            setError(`Failed to load dashboard data: ${err.message}. Using cached data.`);
            // Set default data if API fails
            setMetrics({ totalIssues: 0, pendingIssues: 0, resolvedToday: 0, criticalIssues: 0 });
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
            <div className="ai-insight">
                <div className="ai-insight-header">
                    <Sparkles size={18} />
                    AI-Generated Insight
                </div>
                <p>{aiInsight.summary}</p>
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
                        Awaiting action
                    </div>
                </div>

                <div className="metric-card success">
                    <div className="metric-icon">
                        <CheckCircle size={24} />
                    </div>
                    <div className="metric-value">{metrics.resolvedToday}</div>
                    <div className="metric-label">Resolved Today</div>
                    <div className="metric-change positive">
                        <TrendingUp size={14} /> Keep it up!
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
                    <h3 className="card-title">Recent High-Priority Issues</h3>
                    <button className="btn btn-primary">View All</button>
                </div>
                <table className="data-table">
                    <thead>
                        <tr>
                            <th>Tracking ID</th>
                            <th>Type</th>
                            <th>Location</th>
                            <th>Priority</th>
                            <th>Status</th>
                            <th>Risk Score</th>
                            <th>Blockchain</th>
                            <th>IPFS</th>
                        </tr>
                    </thead>
                    <tbody>
                        {recentIssues.length > 0 ? recentIssues.map((issue) => (
                            <tr key={issue.id}>
                                <td style={{ fontFamily: 'monospace' }}>{issue.tracking_id}</td>
                                <td>{issue.issue_type?.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}</td>
                                <td>{issue.address || `${issue.latitude?.toFixed(4)}, ${issue.longitude?.toFixed(4)}`}</td>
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
                                            style={{ color: '#8b5cf6' }}
                                        >
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                                                <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#22c55e' }} />
                                                On-Chain
                                            </div>
                                        </a>
                                    ) : (
                                        <span style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>Pending</span>
                                    )}
                                </td>
                                <td>
                                    {issue.ipfs_hash ? (
                                        <a
                                            href={`https://gateway.pinata.cloud/ipfs/${issue.ipfs_hash}`}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            title="View on IPFS"
                                            style={{ color: '#06b6d4' }}
                                        >
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                                                <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#06b6d4' }} />
                                                IPFS
                                            </div>
                                        </a>
                                    ) : (
                                        <span style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>—</span>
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
