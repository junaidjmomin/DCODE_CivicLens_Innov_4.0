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
        // Handle endpoint starting with slash or not
        const cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;

        // Construct final URL
        let url;
        if (API_BASE_URL.startsWith('http')) {
            url = `${API_BASE_URL}${cleanEndpoint}`;
        } else {
            // Relative path, use window.location origin if available
            const origin = typeof window !== 'undefined' ? window.location.origin : '';
            // If API_BASE_URL is '/api/v1', and endpoint is '/analytics/dashboard'
            // resulting path should be '/api/v1/analytics/dashboard'
            url = `${API_BASE_URL}${cleanEndpoint}`.replace(/\/+/g, '/');
            if (origin && !url.startsWith('http')) {
                url = `${origin}${url}`;
            }
        }

        console.log('🔵 API Requesting:', url);

        const headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            ...options.headers,
        };

        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }

        try {
            const response = await fetch(url, {
                ...options,
                headers,
                // Add mode: 'cors' explicitly if absolute URL
                mode: url.startsWith('http') ? 'cors' : 'same-origin'
            });

            const text = await response.text();

            if (!response.ok) {
                let errorData;
                try {
                    errorData = JSON.parse(text);
                } catch (e) {
                    errorData = { detail: text || `Error ${response.status}` };
                }
                throw new Error(errorData.detail || errorData.message || 'API request failed');
            }

            try {
                return JSON.parse(text);
            } catch (parseError) {
                console.error('🔴 JSON Parse error:', parseError, 'Text:', text.substring(0, 500));
                throw new Error('Invalid JSON response from server');
            }
        } catch (error) {
            console.error('🔴 API Error:', error.message);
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
        // Map 'limit' to 'per_page' for backend compatibility
        const mappedParams = { ...params };
        if (mappedParams.limit) {
            mappedParams.per_page = mappedParams.limit;
            delete mappedParams.limit;
        }

        const cleanParams = Object.fromEntries(
            Object.entries(mappedParams).filter(([_, v]) => v != null && v !== '')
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
