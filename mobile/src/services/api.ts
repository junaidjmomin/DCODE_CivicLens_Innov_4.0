/**
 * CivicLens Mobile API Service
 * Handles all communication with the backend API
 */

// Use your local network IP for physical device testing
const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

// Simple in-memory token storage (for demo purposes)
// In production, use expo-secure-store
let authToken: string | null = null;

class ApiService {
    get token() {
        return authToken;
    }

    setToken(token: string) {
        authToken = token;
    }

    clearToken() {
        authToken = null;
    }

    async request(endpoint: string, options: RequestInit = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        const headers: Record<string, string> = {
            'Content-Type': 'application/json',
            ...options.headers as Record<string, string>,
        };

        if (authToken) {
            headers['Authorization'] = `Bearer ${authToken}`;
        }

        try {
            const response = await fetch(url, {
                ...options,
                headers,
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || 'API request failed');
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    // Auth endpoints
    async login(email: string, password: string) {
        const formData = new URLSearchParams();
        formData.append('username', email);
        formData.append('password', password);

        const response = await fetch(`${API_BASE_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData.toString(),
        });

        const data = await response.json();
        if (data.access_token) {
            this.setToken(data.access_token);
        }
        return data;
    }

    async register(userData: {
        email: string;
        password: string;
        name: string;
        phone?: string;
    }) {
        return this.request('/auth/register', {
            method: 'POST',
            body: JSON.stringify(userData),
        });
    }

    async getProfile() {
        return this.request('/auth/me');
    }

    logout() {
        this.clearToken();
    }

    // Issues endpoints
    async getIssues(params: Record<string, string | number> = {}) {
        const queryString = new URLSearchParams(params as Record<string, string>).toString();
        return this.request(`/issues/?${queryString}`);
    }

    async getMyReports(page = 1, perPage = 20) {
        return this.request(`/issues/my/reports?page=${page}&per_page=${perPage}`);
    }

    async getIssue(trackingId: string) {
        return this.request(`/issues/${trackingId}`);
    }

    async createIssue(issueData: FormData) {
        const url = `${API_BASE_URL}/issues/`;

        const response = await fetch(url, {
            method: 'POST',
            headers: {
                ...(authToken ? { 'Authorization': `Bearer ${authToken}` } : {}),
            },
            body: issueData,
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'Failed to create issue');
        }
        return data;
    }

    // Wards endpoints
    async getWards() {
        return this.request('/wards/');
    }

    // Utility
    getSepoliaExplorerUrl(txHash: string) {
        return `https://sepolia.etherscan.io/tx/${txHash}`;
    }
}

export const api = new ApiService();
export default api;
