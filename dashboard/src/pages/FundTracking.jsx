import { useState, useEffect } from 'react';
import { Wallet, CheckCircle, Clock, Shield, ExternalLink, RefreshCw, FileText } from 'lucide-react';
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

    const fetchData = async () => {
        setLoading(true);
        try {
            const [fundsData, statsData] = await Promise.all([
                api.getFunds(),
                api.request('/funds/stats')
            ]);
            setFunds(fundsData);
            setStats(statsData);
        } catch (err) {
            console.error('Failed to fetch funds data:', err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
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
                        <h1>Fund Tracking</h1>
                        <p>Blockchain-verified fund allocation and disbursement</p>
                    </div>
                    <button onClick={fetchData} className="btn btn-secondary" disabled={loading}>
                        <RefreshCw size={16} className={loading ? 'spinning' : ''} />
                        Refresh
                    </button>
                </div>
            </div>

            {/* Summary Cards */}
            <div className="metrics-grid">
                <div className="metric-card primary">
                    <div className="metric-icon"><Wallet size={24} /></div>
                    <div className="metric-value">₹{(stats.total_allocated / 100000).toFixed(2)}L</div>
                    <div className="metric-label">Total Allocated</div>
                </div>
                <div className="metric-card success">
                    <div className="metric-icon"><CheckCircle size={24} /></div>
                    <div className="metric-value">₹{(stats.total_released / 100000).toFixed(2)}L</div>
                    <div className="metric-label">Released</div>
                </div>
                <div className="metric-card warning">
                    <div className="metric-icon"><Clock size={24} /></div>
                    <div className="metric-value">{stats.in_escrow_count}</div>
                    <div className="metric-label">In Escrow</div>
                </div>
                <div className="metric-card">
                    <div className="metric-icon" style={{ background: 'rgba(139, 92, 246, 0.2)', color: '#8b5cf6' }}><Shield size={24} /></div>
                    <div className="metric-value">{stats.verification_rate}%</div>
                    <div className="metric-label">Blockchain Verified</div>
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
                    Administrative Audit Control
                </div>
                <p>As an administrator, you can review AI-extracted amounts from contractor bills. You have the final authority to adjust the monetary value based on physical audits or policy constraints before triggering the blockchain-verified fund release.</p>
            </div>
        </div>
    );
}

export default FundTracking;
