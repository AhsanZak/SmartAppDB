import api from '@/shared/api';

export const analyticsAPI = {
  getDashboard: async (days: number = 30) => {
    const response = await api.get(`/analytics/dashboard?days=${days}`);
    return response.data;
  },

  getInsights: async (kbId?: string, days: number = 30) => {
    const params = new URLSearchParams({ days: days.toString() });
    if (kbId) params.append('kb_id', kbId);
    
    const response = await api.get(`/analytics/insights?${params}`);
    return response.data;
  },

  getPerformanceMetrics: async () => {
    const response = await api.get('/analytics/performance');
    return response.data;
  },

  exportData: async (format: 'json' | 'csv' = 'json', days: number = 30) => {
    const response = await api.get(`/analytics/export?format=${format}&days=${days}`);
    return response.data;
  },
};

