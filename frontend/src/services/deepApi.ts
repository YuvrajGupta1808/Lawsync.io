/**
 * Deep Research API Service
 * Uses Gemini for comprehensive legal research
 */

const DEEP_API_URL = import.meta.env.VITE_DEEP_API_URL || 'http://localhost:8004';

export interface QueryRequest {
    message: string;
}

export interface QueryResponse {
    response: string;
    raw?: any;
}

export interface DeepResearchResponse {
    response: string;
    raw?: any;
}

export const deepApi = {
    /**
     * Send a query to the deep research agent using the /query endpoint
     */
    research: async (query: string): Promise<DeepResearchResponse> => {
        const response = await fetch(`${DEEP_API_URL}/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: query }),
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: response.statusText }));
            throw new Error(error.detail || 'Research request failed');
        }

        const data: QueryResponse = await response.json();
        return {
            response: data.response,
            raw: data.raw,
        };
    },

    /**
     * Check API health
     */
    healthCheck: async (): Promise<any> => {
        const response = await fetch(`${DEEP_API_URL}/health`);
        if (!response.ok) {
            throw new Error('Health check failed');
        }
        return response.json();
    }
};
