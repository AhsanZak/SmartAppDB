import api from '@/shared/api';

export const chatAPI = {
  createConversation: async (data: any) => {
    const response = await api.post('/chat/conversations', data);
    return response.data;
  },

  getConversation: async (id: string) => {
    const response = await api.get(`/chat/conversations/${id}`);
    return response.data;
  },

  listConversations: async (kbId: string, skip = 0, limit = 100) => {
    const response = await api.get(
      `/chat/knowledge-bases/${kbId}/conversations?skip=${skip}&limit=${limit}`
    );
    return response.data;
  },

  sendMessage: async (kbId: string, data: any) => {
    const response = await api.post(`/chat/knowledge-bases/${kbId}/chat`, data);
    return response.data;
  },

  updateConversation: async (id: string, data: any) => {
    const response = await api.put(`/chat/conversations/${id}`, data);
    return response.data;
  },

  deleteConversation: async (id: string) => {
    const response = await api.delete(`/chat/conversations/${id}`);
    return response.data;
  },

  streamMessage: async (
    kbId: string, 
    message: string, 
    conversationId: string | undefined,
    temperature: number | undefined,
    contextWindow: number | undefined, 
    onChunk: (chunk: string) => void,
    onConversationId?: (convId: string) => void
  ) => {
    const response = await fetch(
      `${import.meta.env.VITE_API_BASE_URL}/chat/knowledge-bases/${kbId}/chat`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: JSON.stringify({ 
          message, 
          conversation_id: conversationId,
          temperature: temperature || 0.6,
          context_window: contextWindow || 4000,
          stream: true 
        }),
      }
    );

    if (!response.body) {
      throw new Error('No response body');
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split('\n');

      for (const line of lines) {
        if (line.startsWith('data: ') && !line.includes('[DONE]')) {
          const data = line.substring(6);
          try {
            const parsed = JSON.parse(data);
            if (parsed.type === 'conversation_id' && onConversationId) {
              onConversationId(parsed.conversation_id);
            } else if (parsed.type === 'token') {
              onChunk(parsed.content);
            }
          } catch {
            // Fallback for plain text
            onChunk(data);
          }
        }
      }
    }
  },
};

