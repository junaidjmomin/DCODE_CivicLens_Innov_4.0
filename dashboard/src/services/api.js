/**
 * CivicLens API Service
 * Handles all communication with the backend API
 */

// Use proxy in dev mode, direct URL in production
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

class ApiService {
    constructor() {
        this.token = localStorage.getItem('civiclens_token');
    }

    setToken(token) {
        this.token = token;
        localStorage.setItem('civiclens_token', token);
    }

    clearToken() {
        this.token = null;
        localStorage.removeItem('civiclens_token');
    }

    async request(endpoint, options = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        console.log('🔵 API Request:', url);
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }

        try {
            console.log('🔵 Fetching...');
            const response = await fetch(url, {
                ...options,
                headers,
            });

            console.log('🟢 API Response status:', response.status);
            const text = await response.text();
            console.log('🟢 Response text length:', text.length);

            let data;
            try {
                data = JSON.parse(text);
            } catch (parseError) {
                console.error('🔴 JSON Parse error:', parseError, 'Text:', text.substring(0, 200));
                throw new Error('Invalid JSON response from server');
            }

            if (!response.ok) {
                console.error('🔴 API Error response:', data);
                throw new Error(data.detail || 'API request failed');
            }

            console.log('🟢 API Success, items:', data.items?.length || 'N/A');
            return data;
        } catch (error) {
            console.error('🔴 API Error:', error.message, error);
            throw error;
        }
    }

    // Auth endpoints
    async login(email, password) {
        const formData = new URLSearchParams();
        formData.append('username', email);
        formData.append('password', password);

        const response = await fetch(`${API_BASE_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData,
        });

        const data = await response.json();
        if (data.access_token) {
            this.setToken(data.access_token);
        }
        return data;
    }

    async register(userData) {
        return this.request('/auth/register', {
            method: 'POST',
            body: JSON.stringify(userData),
        });
    }

    async getProfile() {
        return this.request('/auth/me');
    }

    // Issues endpoints
    async getIssues(params = {}) {
        // Ensure empty/null values are removed
        const cleanParams = Object.fromEntries(
            Object.entries(params).filter(([_, v]) => v != null && v !== '')
        );
        const queryString = new URLSearchParams(cleanParams).toString();
        return this.request(`/issues/?${queryString}`);
    }

    async getIssue(id) {
        return this.request(`/issues/${id}`);
    }

    async createIssue(issueData) {
        return this.request('/issues/', {
            method: 'POST',
            body: JSON.stringify(issueData),
        });
    }

    async updateIssue(id, updateData) {
        return this.request(`/issues/${id}`, {
            method: 'PATCH',
            body: JSON.stringify(updateData),
        });
    }

    // Analytics endpoints (dashboard)
    async getDashboardStats() {
        return this.request('/analytics/dashboard');
    }

    async getWardRisks() {
        return this.request('/analytics/ward-risks');
    }

    async getIssueTypeBreakdown() {
        return this.request('/analytics/issue-breakdown');
    }

    async getAnalyticsTrends() {
        return this.request('/analytics/trends');
    }

    async getAiSummary() {
        return this.request('/analytics/ai-summary');
    }

    // Wards endpoints
    async getWards() {
        return this.request('/wards/');
    }

    async getWard(id) {
        return this.request(`/wards/${id}`);
    }

    // Funds endpoints
    async getFunds(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        return this.request(`/funds/?${queryString}`);
    }

    async createFund(fundData) {
        return this.request('/funds/', {
            method: 'POST',
            body: JSON.stringify(fundData),
        });
    }

    async releaseFund(id, verificationData) {
        return this.request(`/funds/${id}/release`, {
            method: 'POST',
            body: JSON.stringify(verificationData),
        });
    }
}

export const api = new ApiService();
export default api;
