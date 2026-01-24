import React from 'react';
import { View, Text, ScrollView, StyleSheet, TouchableOpacity, Linking } from 'react-native';
import api from '../services/api';

export default function IssueDetail({ route }) {
    const { issue } = route.params || {};

    const openExplorer = () => {
        if (issue?.blockchain_tx_create) {
            Linking.openURL(api.getSepoliaExplorerUrl(issue.blockchain_tx_create));
        }
    };

    return (
        <ScrollView style={styles.container}>
            {/* Header */}
            <View style={styles.header}>
                <Text style={styles.issueType}>{issue?.title || issue?.type || 'Issue'}</Text>
                <Text style={styles.issueId}>{issue?.tracking_id || 'ID Pending'}</Text>
            </View>

            {/* Status Timeline - Simplified for now based on status */}
            <View style={styles.card}>
                <Text style={styles.cardTitle}>Status: {issue?.status?.replace('_', ' ').toUpperCase()}</Text>
                <View style={styles.timeline}>
                    <View style={styles.timelineItem}>
                        <View style={[styles.timelineDot, styles.dotCompleted]} />
                        <View style={styles.timelineContent}>
                            <Text style={styles.timelineTitle}>Reported</Text>
                            <Text style={styles.timelineDate}>{new Date(issue?.created_at).toLocaleDateString()}</Text>
                        </View>
                    </View>
                    {/* Add more timeline items based on issue status logic later */}
                </View>
            </View>

            {/* AI Analysis */}
            <View style={styles.card}>
                <Text style={styles.cardTitle}>✨ AI Analysis</Text>
                <View style={styles.analysisRow}>
                    <Text style={styles.analysisLabel}>Detected Type</Text>
                    <Text style={styles.analysisValue}>{issue?.issue_type || 'N/A'}</Text>
                </View>
                <View style={styles.analysisRow}>
                    <Text style={styles.analysisLabel}>Severity</Text>
                    <Text style={[styles.analysisValue, { color: issue?.priority === 'high' ? '#ef4444' : '#f59e0b' }]}>
                        {issue?.priority || 'Pending'}
                    </Text>
                </View>
            </View>

            {/* Blockchain Verification */}
            {issue?.blockchain_tx_create && (
                <View style={styles.card}>
                    <Text style={styles.cardTitle}>⛓️ Blockchain Proof</Text>
                    <View style={styles.txRow}>
                        <Text style={styles.txLabel}>Creation TX</Text>
                        <Text style={styles.txValue} numberOfLines={1} ellipsizeMode="middle">
                            {issue.blockchain_tx_create}
                        </Text>
                    </View>
                    <TouchableOpacity style={styles.verifyButton} onPress={openExplorer}>
                        <Text style={styles.verifyButtonText}>Verify on Sepolia</Text>
                    </TouchableOpacity>
                </View>
            )}
        </ScrollView>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#0f172a',
    },
    header: {
        padding: 20,
        backgroundColor: '#1e293b',
        borderBottomWidth: 1,
        borderBottomColor: '#334155',
    },
    issueType: {
        fontSize: 24,
        fontWeight: 'bold',
        color: '#f8fafc',
    },
    issueId: {
        fontSize: 14,
        color: '#64748b',
        fontFamily: 'monospace',
        marginTop: 4,
    },
    card: {
        backgroundColor: '#1e293b',
        margin: 16,
        marginBottom: 0,
        padding: 16,
        borderRadius: 12,
        borderWidth: 1,
        borderColor: '#334155',
    },
    cardTitle: {
        fontSize: 16,
        fontWeight: '600',
        color: '#f8fafc',
        marginBottom: 16,
    },
    timeline: {
        gap: 16,
    },
    timelineItem: {
        flexDirection: 'row',
        alignItems: 'flex-start',
        gap: 12,
    },
    timelineDot: {
        width: 12,
        height: 12,
        borderRadius: 6,
        backgroundColor: '#334155',
        marginTop: 4,
    },
    dotCompleted: {
        backgroundColor: '#22c55e',
    },
    dotActive: {
        backgroundColor: '#3b82f6',
    },
    timelineContent: {},
    timelineTitle: {
        fontSize: 14,
        fontWeight: '500',
        color: '#f8fafc',
    },
    timelineDate: {
        fontSize: 12,
        color: '#64748b',
        marginTop: 2,
    },
    analysisRow: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        paddingVertical: 8,
        borderBottomWidth: 1,
        borderBottomColor: '#334155',
    },
    analysisLabel: {
        fontSize: 14,
        color: '#94a3b8',
    },
    analysisValue: {
        fontSize: 14,
        fontWeight: '600',
        color: '#f8fafc',
    },
    txRow: {
        marginBottom: 12,
    },
    txLabel: {
        fontSize: 12,
        color: '#64748b',
        marginBottom: 4,
    },
    txValue: {
        fontSize: 14,
        color: '#3b82f6',
        fontFamily: 'monospace',
    },
    verifyButton: {
        backgroundColor: 'rgba(139, 92, 246, 0.2)',
        padding: 12,
        borderRadius: 8,
        alignItems: 'center',
    },
    verifyButtonText: {
        color: '#8b5cf6',
        fontWeight: '600',
    },
});
