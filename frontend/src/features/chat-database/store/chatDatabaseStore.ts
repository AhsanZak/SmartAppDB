import { create } from 'zustand';
import { chatDatabaseApi, DatabaseSession, DatabaseQuery, QueryResult, DatabaseSchema, DatabaseStats, CreateDatabaseSessionRequest } from '../api';

interface ChatDatabaseState {
  // State
  sessions: DatabaseSession[];
  currentSession: DatabaseSession | null;
  queries: DatabaseQuery[];
  currentQuery: QueryResult | null;
  schema: DatabaseSchema[];
  stats: DatabaseStats | null;
  loading: boolean;
  error: string | null;

  // Actions
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  setSessions: (sessions: DatabaseSession[]) => void;
  setCurrentSession: (session: DatabaseSession | null) => void;
  setQueries: (queries: DatabaseQuery[]) => void;
  setCurrentQuery: (query: QueryResult | null) => void;
  setSchema: (schema: DatabaseSchema[]) => void;
  setStats: (stats: DatabaseStats | null) => void;
  
  // API Actions
  createSession: (data: any) => Promise<void>;
  fetchSessions: () => Promise<void>;
  fetchSession: (sessionId: string) => Promise<void>;
  updateSession: (sessionId: string, data: any) => Promise<void>;
  deleteSession: (sessionId: string) => Promise<void>;
  executeQuery: (data: any) => Promise<void>;
  processNaturalLanguage: (data: any) => Promise<void>;
  fetchSessionQueries: (sessionId: string) => Promise<void>;
  fetchSchema: (sessionId: string, tableName?: string) => Promise<void>;
  fetchStats: () => Promise<void>;
  testConnection: (request: CreateDatabaseSessionRequest) => Promise<any>;
  extractSchemaManually: (sessionId: string) => Promise<any>;
  extractTableSchemaManually: (sessionId: string, tableName: string) => Promise<any>;
}

export const useChatDatabaseStore = create<ChatDatabaseState>((set, get) => ({
  // Initial state
  sessions: [],
  currentSession: null,
  queries: [],
  currentQuery: null,
  schema: [],
  stats: null,
  loading: false,
  error: null,

  // Basic setters
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error }),
  setSessions: (sessions) => set({ sessions }),
  setCurrentSession: (currentSession) => set({ currentSession }),
  setQueries: (queries) => set({ queries }),
  setCurrentQuery: (currentQuery) => set({ currentQuery }),
  setSchema: (schema) => set({ schema }),
  setStats: (stats) => set({ stats }),

  // API Actions
  createSession: async (data) => {
    try {
      set({ loading: true, error: null });
      const session = await chatDatabaseApi.createSession(data);
      set((state) => ({
        sessions: [session, ...state.sessions],
        currentSession: session,
        loading: false,
      }));
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to create session',
        loading: false 
      });
      throw error;
    }
  },

  fetchSessions: async () => {
    try {
      set({ loading: true, error: null });
      const sessions = await chatDatabaseApi.getSessions();
      set({ sessions, loading: false });
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to fetch sessions',
        loading: false 
      });
      throw error;
    }
  },

  fetchSession: async (sessionId: string) => {
    try {
      set({ loading: true, error: null });
      const session = await chatDatabaseApi.getSession(sessionId);
      set({ currentSession: session, loading: false });
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to fetch session',
        loading: false 
      });
      throw error;
    }
  },

  updateSession: async (sessionId: string, data: any) => {
    try {
      set({ loading: true, error: null });
      const session = await chatDatabaseApi.updateSession(sessionId, data);
      set((state) => ({
        sessions: state.sessions.map(s => s.id === sessionId ? session : s),
        currentSession: state.currentSession?.id === sessionId ? session : state.currentSession,
        loading: false,
      }));
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to update session',
        loading: false 
      });
      throw error;
    }
  },

  deleteSession: async (sessionId: string) => {
    try {
      set({ loading: true, error: null });
      await chatDatabaseApi.deleteSession(sessionId);
      set((state) => ({
        sessions: state.sessions.filter(s => s.id !== sessionId),
        currentSession: state.currentSession?.id === sessionId ? null : state.currentSession,
        loading: false,
      }));
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to delete session',
        loading: false 
      });
      throw error;
    }
  },

  executeQuery: async (data: any) => {
    try {
      set({ loading: true, error: null });
      const result = await chatDatabaseApi.executeQuery(data);
      set({ currentQuery: result, loading: false });
      
      // Refresh queries if we have a session
      if (data.session_id) {
        get().fetchSessionQueries(data.session_id);
      }
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to execute query',
        loading: false 
      });
      throw error;
    }
  },

  processNaturalLanguage: async (data: any) => {
    try {
      set({ loading: true, error: null });
      const result = await chatDatabaseApi.processNaturalLanguage(data);
      set({ currentQuery: result, loading: false });
      
      // Refresh queries if we have a session
      if (data.session_id) {
        get().fetchSessionQueries(data.session_id);
      }
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to process natural language',
        loading: false 
      });
      throw error;
    }
  },

  fetchSessionQueries: async (sessionId: string) => {
    try {
      set({ loading: true, error: null });
      const queries = await chatDatabaseApi.getSessionQueries(sessionId);
      set({ queries, loading: false });
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to fetch queries',
        loading: false 
      });
      throw error;
    }
  },

  fetchSchema: async (sessionId: string, tableName?: string) => {
    try {
      set({ loading: true, error: null });
      const schema = await chatDatabaseApi.getSchema(sessionId, tableName);
      set({ schema, loading: false });
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to fetch schema',
        loading: false 
      });
      throw error;
    }
  },

  fetchStats: async () => {
    try {
      set({ loading: true, error: null });
      const stats = await chatDatabaseApi.getStats();
      set({ stats, loading: false });
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to fetch stats',
        loading: false 
      });
      throw error;
    }
  },

  testConnection: async (request: CreateDatabaseSessionRequest) => {
    try {
      set({ loading: true, error: null });
      const result = await chatDatabaseApi.testConnection(request);
      set({ loading: false });
      return result;
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to test database connection',
        loading: false 
      });
      throw error;
    }
  },

  extractSchemaManually: async (sessionId: string) => {
    try {
      set({ loading: true, error: null });
      const result = await chatDatabaseApi.extractSchemaManually(sessionId);
      set({ loading: false });
      return result;
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to extract schema manually',
        loading: false 
      });
      throw error;
    }
  },

  extractTableSchemaManually: async (sessionId: string, tableName: string) => {
    try {
      set({ loading: true, error: null });
      const result = await chatDatabaseApi.extractTableSchemaManually(sessionId, tableName);
      set({ loading: false });
      return result;
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to extract table schema manually',
        loading: false 
      });
      throw error;
    }
  },
}));
