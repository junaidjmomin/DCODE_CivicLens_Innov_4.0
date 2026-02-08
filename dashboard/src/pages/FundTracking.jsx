import { useState, useEffect, useRef } from 'react';
import { Wallet, CheckCircle, Clock, Shield, ExternalLink, RefreshCw, FileText, AlertTriangle, Wifi, WifiOff } from 'lucide-react';
import api from '../services/api';

const statusColors = {
    pending: '#f59e0b',
    allocated: '#8b5cf6',
    escrowed: '#3b82f6',
    audit_pending: '#f59e0b',
    work_verified: '#10b981',
    released: '#22c55e',
    completed: '#22c55e',
    cancelled: '#ef4444'
};

function FundTracking() {
    const [funds, setFunds] = useState([]);
    const [stats, setStats] = useState({
        total_allocated: 0,
        total_released: 0,
        in_escrow_count: 0,
        verification_rate: 100
    });
    const [loading, setLoading] = useState(true);
    const [approvingId, setApprovingId] = useState(null);
    const [newAmount, setNewAmount] = useState('');

    // Real-time updates state
    const [wsConnected, setWsConnected] = useState(false);
    const [budgetAlerts, setBudgetAlerts] = useState([]);
    const [liveUpdates, setLiveUpdates] = useState([]);
    const wsRef = useRef(null);

    // Enhanced fund tracking data
    const [enhancedFundData, setEnhancedFundData] = useState(null);
    const [disbursementAnalytics, setDisbursementAnalytics] = useState(null);

    // ===== WebSocket Connection for Real-time Budget Updates =====
    useEffect(() => {
        const connectWebSocket = () => {
            try {
                const wsUrl = window.location.hostname === 'localhost'
                    ? 'ws://localhost:8000/ws/dashboard'
                    : `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/dashboard`;

                wsRef.current = new WebSocket(wsUrl);

                wsRef.current.onopen = () => {
                    console.log('🔌 Budget WebSocket connected');
                    setWsConnected(true);
                };

                wsRef.current.onmessage = (event) => {
                    const data = JSON.parse(event.data);
                    console.log('📨 Budget WebSocket message:', data);

                    switch (data.type) {
                        case 'BUDGET_CHANGE':
                            setLiveUpdates(prev => [{
                                type: 'budget',
                                message: `Budget updated: ${data.data.department}-${data.data.category}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);

                            // Refresh enhanced fund data
                            fetchEnhancedData();
                            break;

                        case 'DISBURSEMENT_UPDATE':
                            setLiveUpdates(prev => [{
                                type: 'disbursement',
                                message: `Disbursement ${data.data.status}: ₹${data.data.amount?.toLocaleString()}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);

                            // Refresh fund data
                            fetchData();
                            break;

                        case 'THRESHOLD_WARNING':
                            setLiveUpdates(prev => [{
                                type: 'alert',
                                message: `⚠️ ${data.data.message}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);

                            // Update budget alerts
                            fetchBudgetAlerts();
                            break;

                        case 'FUND_TRACKING_UPDATE':
                            setLiveUpdates(prev => [{
                                type: 'fund',
                                message: `Fund tracking updated: ${data.data.fund_reference || 'Unknown'}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);

                            fetchData();
                            break;

                        case 'AI_ANALYSIS_COMPLETE':
                            setLiveUpdates(prev => [{
                                type: 'ai',
                                message: `🤖 ${data.data.message}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);
                            break;
                    }
                };

                wsRef.current.onclose = () => {
                    console.log('🔌 Budget WebSocket disconnected, reconnecting...');
                    setWsConnected(false);
                    setTimeout(connectWebSocket, 3000);
                };

                wsRef.current.onerror = (error) => {
                    console.error('Budget WebSocket error:', error);
                    setWsConnected(false);
                };
            } catch (err) {
                console.error('Budget WebSocket connection failed:', err);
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

    const fetchData = async () => {
        setLoading(true);
        try {
            // Use public endpoints that don't require authentication
            const [fundsData, statsData] = await Promise.all([
                api.request('/analytics/fund-requests'),
                api.request('/analytics/fund-stats-public')
            ]);
            setFunds(fundsData);
            setStats(statsData);
        } catch (err) {
            console.error('Failed to fetch funds data:', err);
        } finally {
            setLoading(false);
        }
    };

    const fetchEnhancedData = async () => {
        try {
            const [enhancedData, analyticsData] = await Promise.all([
                api.request('/analytics/enhanced-fund-tracking'),
                api.request('/analytics/disbursement-analytics')
            ]);
            setEnhancedFundData(enhancedData);
            setDisbursementAnalytics(analyticsData);
        } catch (err) {
            console.error('Failed to fetch enhanced fund data:', err);
        }
    };

    const fetchBudgetAlerts = async () => {
        try {
            const alertsData = await api.request('/analytics/budget-alerts');
            setBudgetAlerts(alertsData.alerts || []);
        } catch (err) {
            console.error('Failed to fetch budget alerts:', err);
        }
    };

    useEffect(() => {
        fetchData();
        fetchEnhancedData();
        fetchBudgetAlerts();

        // Refresh every 30 seconds
        const interval = setInterval(() => {
            fetchData();
            fetchEnhancedData();
        }, 30000);

        return () => clearInterval(interval);
    }, []);

    const handleApprove = async (fundId) => {
        if (!newAmount) return alert('Enter approved amount');
        try {
            await api.request(`POST /funds/${fundId}/approve`, {
                approved_amount: parseFloat(newAmount)
            });
            setApprovingId(null);
            setNewAmount('');
            fetchData();
            alert('Funds released successfully!');
        } catch (err) {
            alert('Approval failed');
        }
    };

    return (
        <div>
            <div className="page-header">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                        <h1>Enhanced Fund Tracking</h1>
                        <p>AI-powered budget management with real-time insights</p>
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
                        <button onClick={() => {
                            fetchData();
                            fetchEnhancedData();
                            fetchBudgetAlerts();
                        }} className="btn btn-secondary" disabled={loading}>
                            <RefreshCw size={16} className={loading ? 'spinning' : ''} />
                            Refresh
                        </button>
                    </div>
                </div>
            </div>

            {/* Budget Alerts */}
            {budgetAlerts.length > 0 && (
                <div className="alert alert-warning" style={{ marginBottom: '1rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                        <AlertTriangle size={18} />
                        <strong>Budget Alerts ({budgetAlerts.length})</strong>
                    </div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                        {budgetAlerts.slice(0, 3).map((alert, index) => (
                            <span key={index} style={{
                                padding: '0.25rem 0.75rem',
                                borderRadius: '20px',
                                fontSize: '0.75rem',
                                background: alert.alert_type === 'critical' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(245, 158, 11, 0.2)',
                                color: alert.alert_type === 'critical' ? '#ef4444' : '#f59e0b'
                            }}>
                                {alert.message}
                            </span>
                        ))}
                        {budgetAlerts.length > 3 && (
                            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                                +{budgetAlerts.length - 3} more
                            </span>
                        )}
                    </div>
                </div>
            )}

            {/* Enhanced Summary Cards */}
            <div className="metrics-grid">
                <div className="metric-card primary">
                    <div className="metric-icon"><Wallet size={24} /></div>
                    <div className="metric-value">
                        ₹{enhancedFundData ? (enhancedFundData.total_allocated / 100000).toFixed(2) : (stats.total_allocated / 100000).toFixed(2)}L
                    </div>
                    <div className="metric-label">Total Allocated</div>
                    {enhancedFundData && (
                        <div className="metric-change">
                            {enhancedFundData.utilization_percentage.toFixed(1)}% utilized
                        </div>
                    )}
                </div>
                <div className="metric-card success">
                    <div className="metric-icon"><CheckCircle size={24} /></div>
                    <div className="metric-value">
                        ₹{enhancedFundData ? (enhancedFundData.total_spent / 100000).toFixed(2) : (stats.total_released / 100000).toFixed(2)}L
                    </div>
                    <div className="metric-label">Total Spent</div>
                    {enhancedFundData && enhancedFundData.efficiency_score && (
                        <div className="metric-change positive">
                            Efficiency: {enhancedFundData.efficiency_score}/100
                        </div>
                    )}
                </div>
                <div className="metric-card warning">
                    <div className="metric-icon"><Clock size={24} /></div>
                    <div className="metric-value">
                        {disbursementAnalytics ? disbursementAnalytics.total_disbursements : stats.in_escrow_count}
                    </div>
                    <div className="metric-label">
                        {disbursementAnalytics ? 'Total Disbursements' : 'In Escrow'}
                    </div>
                    {disbursementAnalytics && (
                        <div className="metric-change">
                            Avg: ₹{disbursementAnalytics.average_disbursement_amount.toLocaleString()}
                        </div>
                    )}
                </div>
                <div className="metric-card">
                    <div className="metric-icon" style={{ background: 'rgba(139, 92, 246, 0.2)', color: '#8b5cf6' }}><Shield size={24} /></div>
                    <div className="metric-value">
                        {enhancedFundData && enhancedFundData.governance_rating ?
                            `${enhancedFundData.governance_rating}/100` :
                            `${stats.verification_rate}%`
                        }
                    </div>
                    <div className="metric-label">
                        {enhancedFundData && enhancedFundData.governance_rating ? 'Governance Score' : 'Blockchain Verified'}
                    </div>
                    {enhancedFundData && (
                        <div className="metric-change">
                            Status: {enhancedFundData.budget_health_status}
                        </div>
                    )}
                </div>
            </div>

            {/* Fund Table */}
            <div className="card">
                <div className="card-header">
                    <h3 className="card-title">Fund Requests & Disbursement</h3>
                </div>
                <table className="data-table">
                    <thead>
                        <tr>
                            <th>Fund Ref</th>
                            <th>Issue ID</th>
                            <th>Amount (₹)</th>
                            <th>Contractor</th>
                            <th>Status</th>
                            <th>Action / Proof</th>
                        </tr>
                    </thead>
                    <tbody>
                        {funds.length > 0 ? funds.map((fund) => (
                            <tr key={fund.id}>
                                <td style={{ fontFamily: 'monospace' }}>{fund.fund_reference}</td>
                                <td style={{ fontFamily: 'monospace' }}>{fund.issue_tracking_id}</td>
                                <td>
                                    {approvingId === fund.id ? (
                                        <input
                                            type="number"
                                            className="form-control"
                                            value={newAmount}
                                            onChange={(e) => setNewAmount(e.target.value)}
                                            style={{ width: '120px', padding: '4px' }}
                                        />
                                    ) : (
                                        <span style={{ fontWeight: 600 }}>₹{fund.approved_amount?.toLocaleString() || fund.estimated_amount?.toLocaleString()}</span>
                                    )}
                                </td>
                                <td>{fund.contractor_name || 'Calculating...'}</td>
                                <td>
                                    <span style={{
                                        display: 'inline-flex',
                                        alignItems: 'center',
                                        gap: '0.25rem',
                                        padding: '0.25rem 0.75rem',
                                        borderRadius: '20px',
                                        fontSize: '0.75rem',
                                        fontWeight: 500,
                                        background: `${statusColors[fund.status] || '#64748b'}20`,
                                        color: statusColors[fund.status] || '#64748b'
                                    }}>
                                        {fund.status === 'released' && <CheckCircle size={12} />}
                                        {fund.status === 'audit_pending' && <FileText size={12} />}
                                        {fund.status.charAt(0).toUpperCase() + fund.status.replace('_', ' ').slice(1)}
                                    </span>
                                </td>
                                <td>
                                    {fund.status === 'audit_pending' ? (
                                        approvingId === fund.id ? (
                                            <div style={{ display: 'flex', gap: '0.5rem' }}>
                                                <button onClick={() => handleApprove(fund.id)} className="btn btn-primary" style={{ padding: '4px 8px', fontSize: '12px' }}>Confirm</button>
                                                <button onClick={() => setApprovingId(null)} className="btn btn-secondary" style={{ padding: '4px 8px', fontSize: '12px' }}>Cancel</button>
                                            </div>
                                        ) : (
                                            <button onClick={() => { setApprovingId(fund.id); setNewAmount(fund.approved_amount || fund.estimated_amount); }} className="btn btn-primary" style={{ padding: '4px 12px', fontSize: '12px' }}>Review & Approve</button>
                                        )
                                    ) : (
                                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                                            {fund.bill_image_url && (
                                                <a href={`http://localhost:8000${fund.bill_image_url}`} target="_blank" rel="noreferrer" style={{ color: '#8b5cf6', textDecoration: 'none', fontSize: '0.875rem' }}>View Bill <ExternalLink size={10} /></a>
                                            )}
                                            {fund.escrow_tx_hash && (
                                                <a href={`https://sepolia.etherscan.io/tx/${fund.escrow_tx_hash}`} target="_blank" rel="noreferrer" style={{ color: '#3b82f6', textDecoration: 'none', fontSize: '0.875rem' }}>Escrow Proof <ExternalLink size={10} /></a>
                                            )}
                                            {fund.release_tx_hash && (
                                                <a href={`https://sepolia.etherscan.io/tx/${fund.release_tx_hash}`} target="_blank" rel="noreferrer" style={{ color: '#22c55e', textDecoration: 'none', fontSize: '0.875rem' }}>Release Proof <ExternalLink size={10} /></a>
                                            )}
                                        </div>
                                    )}
                                </td>
                            </tr>
                        )) : (
                            <tr>
                                <td colSpan={6} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                                    {loading ? 'Fetching records...' : 'No fund requests found'}
                                </td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>

            <div className="ai-insight" style={{ marginTop: '1.5rem' }}>
                <div className="ai-insight-header">
                    <Shield size={18} />
                    Enhanced Budget Management
                </div>
                <p>Real-time budget monitoring with AI-powered insights, threshold warnings, and automated disbursement tracking. WebSocket connection provides live updates for immediate response to budget changes.</p>
                {enhancedFundData && enhancedFundData.ai_predictions && (
                    <div style={{ marginTop: '0.5rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                        AI Predictions: Next month spending forecast available
                    </div>
                )}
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
                            Live Budget Updates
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
                                        : update.type === 'budget' ? '#8b5cf6'
                                            : update.type === 'disbursement' ? '#3b82f6'
                                                : update.type === 'ai' ? '#f59e0b'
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

export default FundTracking;
