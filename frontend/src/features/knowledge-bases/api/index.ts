import api from '@/shared/api';

export const knowledgeBasesAPI = {
  create: async (data: any) => {
    const response = await api.post('/knowledge-bases/', data);
    return response.data;
  },

  list: async (skip = 0, limit = 100) => {
    const response = await api.get(`/knowledge-bases/?skip=${skip}&limit=${limit}`);
    return response.data;
  },

  get: async (id: string) => {
    const response = await api.get(`/knowledge-bases/${id}`);
    return response.data;
  },

  update: async (id: string, data: any) => {
    const response = await api.put(`/knowledge-bases/${id}`, data);
    return response.data;
  },

  delete: async (id: string) => {
    const response = await api.delete(`/knowledge-bases/${id}`);
    return response.data;
  },

  uploadDocument: async (kbId: string, file: File) => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await api.post(`/knowledge-bases/${kbId}/documents`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  listDocuments: async (kbId: string) => {
    const response = await api.get(`/knowledge-bases/${kbId}/documents`);
    return response.data;
  },

  retryDocument: async (docId: string) => {
    const response = await api.post(`/knowledge-bases/documents/${docId}/retry`);
    return response.data;
  },

  rebuildCollection: async (kbId: string) => {
    const response = await api.post(`/knowledge-bases/${kbId}/rebuild`);
    return response.data;
  },

  deleteDocument: async (docId: string) => {
    const response = await api.delete(`/knowledge-bases/documents/${docId}`);
    return response.data;
  },

  search: async (kbId: string, query: string, searchType = 'hybrid', topK = 10) => {
    const response = await api.post(
      `/knowledge-bases/${kbId}/search?query=${encodeURIComponent(query)}&search_type=${searchType}&top_k=${topK}`
    );
    return response.data;
  },
};

