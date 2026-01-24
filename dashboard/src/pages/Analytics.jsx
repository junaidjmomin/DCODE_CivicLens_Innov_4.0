import { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts';
import { TrendingUp, TrendingDown, AlertTriangle, Target, Sparkles, RefreshCw } from 'lucide-react';
import api from '../services/api';

function Analytics() {
    const [loading, setLoading] = useState(true);
    const [wardRisks, setWardRisks] = useState([]);
    const [trends, setTrends] = useState([]);
    const [aiSummary, setAiSummary] = useState(null);
    const [metrics, setMetrics] = useState(null);

    const fetchData = async () => {
        setLoading(true);
        try {
            const [risks, trendData, summary, dashboardMetrics] = await Promise.all([
                api.getWardRisks(),
                api.getAnalyticsTrends(),
                api.getAiSummary(),
                api.getDashboardStats()
            ]);

            setWardRisks(risks);
            setTrends(trendData);
            setAiSummary(summary);
            setMetrics(dashboardMetrics);
        } catch (err) {
            console.error('Failed to fetch analytics data:', err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
    }, []);

    return (
        <div>
            <div className="page-header">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                        <h1>Predictive Analytics</h1>
                        <p>AI-powered infrastructure failure prediction and risk forecasting</p>
                    </div>
                    <button onClick={fetchData} className="btn btn-secondary" disabled={loading}>
                        <RefreshCw size={16} className={loading ? 'spinning' : ''} />
                        Refresh
                    </button>
                </div>
            </div>

            {/* AI Predictions */}
            <div className="card" style={{ marginBottom: '1.5rem' }}>
                <div className="card-header">
                    <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <Sparkles size={20} color="#8b5cf6" />
                        AI Analytics Summary
                    </h3>
                </div>
                {aiSummary ? (
                    <div style={{ display: 'grid', gap: '1rem' }}>
                        <div className="ai-insight">
                            <p style={{ margin: 0, fontSize: '1.1rem', lineHeight: 1.6 }}>{aiSummary.summary}</p>
                        </div>
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '1rem' }}>
                            <div>
                                <h4 style={{ marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Top Risks</h4>
                                <ul style={{ margin: 0, paddingLeft: '1.2rem' }}>
                                    {aiSummary.top_risks.map((risk, i) => <li key={i}>{risk}</li>)}
                                </ul>
                            </div>
                            <div>
                                <h4 style={{ marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Recommendations</h4>
                                <ul style={{ margin: 0, paddingLeft: '1.2rem' }}>
                                    {aiSummary.recommendations.map((rec, i) => <li key={i}>{rec}</li>)}
                                </ul>
                            </div>
                        </div>
                    </div>
                ) : (
                    <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                        {loading ? 'Processing AI insights...' : 'No AI insights available'}
                    </div>
                )}
            </div>

            {/* Charts Grid */}
            <div className="dashboard-grid">
                {/* Ward Performance */}
                <div className="card">
                    <div className="card-header">
                        <h3 className="card-title">Ward-wise Risk Distribution</h3>
                    </div>
                    <div className="chart-container">
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={wardRisks} layout="vertical">
                                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                                <XAxis type="number" stroke="#64748b" />
                                <YAxis dataKey="ward_name" type="category" stroke="#64748b" width={100} />
                                <Tooltip contentStyle={{ background: '#1e293b', border: '1px solid #334155' }} />
                                <Bar dataKey="risk_score" fill="#ef4444" name="Risk Score" radius={[0, 4, 4, 0]} />
                                <Bar dataKey="pending_issues" fill="#3b82f6" name="Pending Issues" radius={[0, 4, 4, 0]} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Trends Accuracy */}
                <div className="card">
                    <div className="card-header">
                        <h3 className="card-title">Daily Issue Trends</h3>
                    </div>
                    <div className="chart-container">
                        <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={trends}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                                <XAxis dataKey="date" stroke="#64748b" />
                                <YAxis stroke="#64748b" />
                                <Tooltip contentStyle={{ background: '#1e293b', border: '1px solid #334155' }} />
                                <Area type="monotone" dataKey="count" stroke="#8b5cf6" fill="rgba(139, 92, 246, 0.2)" name="New Issues" />
                                <Area type="monotone" dataKey="resolved" stroke="#22c55e" fill="rgba(34, 197, 94, 0.2)" name="Resolved" />
                                <Area type="monotone" dataKey="critical" stroke="#ef4444" fill="rgba(239, 68, 68, 0.2)" name="Critical" />
                            </AreaChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            </div>

            {/* Key Insights */}
            <div className="card" style={{ marginTop: '1.5rem' }}>
                <h3 className="card-title" style={{ marginBottom: '1.5rem' }}>Key Performance Indicators</h3>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1.5rem' }}>
                    <div style={{ textAlign: 'center' }}>
                        <div style={{ fontSize: '2rem', fontWeight: 700, color: '#22c55e' }}>{metrics?.resolution_rate || 0}%</div>
                        <div style={{ color: 'var(--text-secondary)' }}>Resolution Rate</div>
                    </div>
                    <div style={{ textAlign: 'center' }}>
                        <div style={{ fontSize: '2rem', fontWeight: 700, color: '#3b82f6' }}>{metrics?.avg_resolution_time_hours || 0}h</div>
                        <div style={{ color: 'var(--text-secondary)' }}>Avg Resolution Time</div>
                    </div>
                    <div style={{ textAlign: 'center' }}>
                        <div style={{ fontSize: '2rem', fontWeight: 700, color: '#f59e0b' }}>{aiSummary?.predicted_issues_next_week || 0}</div>
                        <div style={{ color: 'var(--text-secondary)' }}>Forecasted Next Week</div>
                    </div>
                    <div style={{ textAlign: 'center' }}>
                        <div style={{ fontSize: '2rem', fontWeight: 700, color: '#8b5cf6' }}>{metrics?.total_issues || 0}</div>
                        <div style={{ color: 'var(--text-secondary)' }}>Lifetime Issues</div>
                    </div>
                </div>
            </div>
        </div>
    );
}


export default Analytics;
