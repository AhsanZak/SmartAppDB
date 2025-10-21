import { api } from '../../../shared/api';

export interface DatabaseConnectionConfig {
  host: string;
  port: number;
  database: string;
  username: string;
  password: string;
  ssl_mode?: string;
  connection_timeout?: number;
}

export interface CreateDatabaseSessionRequest {
  title: string;
  description?: string;
  database_type: 'postgresql' | 'mysql' | 'sqlite' | 'sqlserver' | 'oracle';
  connection_config: DatabaseConnectionConfig;
}

export interface DatabaseSession {
  id: string;
  title: string;
  description?: string;
  database_type: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  query_count?: number;
}

export interface QueryResult {
  success: boolean;
  data?: Record<string, any>[];
  columns?: string[];
  row_count?: number;
  execution_time_ms?: number;
  query_type?: string;
  sql_query?: string;
  error_message?: string;
  warnings?: string[];
}

export interface DatabaseQuery {
  id: string;
  session_id: string;
  query_text: string;
  query_type: string;
  natural_language_query?: string;
  sql_query: string;
  execution_time_ms?: number;
  rows_affected?: number;
  success: boolean;
  error_message?: string;
  result_data?: Record<string, any>[];
  created_at: string;
}

export interface DatabaseSchema {
  table_name: string;
  columns: Array<{
    column_name: string;
    data_type: string;
    is_nullable: boolean;
    column_default?: string;
  }>;
  sample_data?: Record<string, any[]>;
  relationships?: Array<{
    column: string;
    referenced_table: string;
    referenced_column: string;
  }>;
}

export interface DatabaseStats {
  total_sessions: number;
  active_sessions: number;
  total_queries: number;
  successful_queries: number;
  failed_queries: number;
  avg_execution_time_ms?: number;
  most_used_tables: Array<{
    table_name: string;
    query_count: number;
  }>;
  query_types_distribution: Record<string, number>;
}

// API functions
export const chatDatabaseApi = {
  // Sessions
  createSession: async (data: CreateDatabaseSessionRequest): Promise<DatabaseSession> => {
    const response = await api.post('/chat-database/sessions', data);
    return response.data;
  },

  getSessions: async (): Promise<DatabaseSession[]> => {
    const response = await api.get('/chat-database/sessions');
    return response.data;
  },

  getSession: async (sessionId: string): Promise<DatabaseSession> => {
    const response = await api.get(`/chat-database/sessions/${sessionId}`);
    return response.data;
  },

  updateSession: async (sessionId: string, data: Partial<CreateDatabaseSessionRequest>): Promise<DatabaseSession> => {
    const response = await api.put(`/chat-database/sessions/${sessionId}`, data);
    return response.data;
  },

  deleteSession: async (sessionId: string): Promise<void> => {
    await api.delete(`/chat-database/sessions/${sessionId}`);
  },

  // Queries
  executeQuery: async (data: {
    session_id: string;
    query: string;
    query_type?: string;
    max_rows?: number;
    explain_only?: boolean;
    safe_mode?: boolean;
  }): Promise<QueryResult> => {
    const response = await api.post('/chat-database/execute', data);
    return response.data;
  },

  processNaturalLanguage: async (data: {
    session_id: string;
    natural_language: string;
    context?: string;
    max_rows?: number;
  }): Promise<QueryResult> => {
    const response = await api.post('/chat-database/natural-language', data);
    return response.data;
  },

  getSessionQueries: async (sessionId: string): Promise<DatabaseQuery[]> => {
    const response = await api.get(`/chat-database/sessions/${sessionId}/queries`);
    return response.data;
  },

  // Schema
  getSchema: async (sessionId: string, tableName?: string): Promise<DatabaseSchema[]> => {
    const params = tableName ? { table_name: tableName } : {};
    const response = await api.get(`/chat-database/schema`, { params: { session_id: sessionId, ...params } });
    return response.data;
  },

  // Stats
  getStats: async (): Promise<DatabaseStats> => {
    const response = await api.get('/chat-database/stats');
    return response.data;
  },

  // Test Database Connection
  testConnection: async (request: CreateDatabaseSessionRequest): Promise<any> => {
    const response = await api.post('/chat-database/test-connection', request);
    return response.data;
  },

  // Manual Schema Extraction
  extractSchemaManually: async (sessionId: string): Promise<any> => {
    const response = await api.post(`/chat-database/sessions/${sessionId}/extract-schema-manual`);
    return response.data;
  },

  extractTableSchemaManually: async (sessionId: string, tableName: string): Promise<any> => {
    const response = await api.post(`/chat-database/sessions/${sessionId}/extract-table-schema`, null, {
      params: { table_name: tableName }
    });
    return response.data;
  },

  // Table and Column Management
  updateTableStatus: async (sessionId: string, tableName: string, isActive: boolean): Promise<any> => {
    const response = await api.put(`/chat-database/sessions/${sessionId}/tables/${tableName}/status`, null, {
      params: { is_active: isActive }
    });
    return response.data;
  },

  updateColumnStatus: async (sessionId: string, tableName: string, columnName: string, isActive: boolean): Promise<any> => {
    const response = await api.put(`/chat-database/sessions/${sessionId}/tables/${tableName}/columns/${columnName}/status`, null, {
      params: { is_active: isActive }
    });
    return response.data;
  },

  updateTableDescription: async (sessionId: string, tableName: string, description: string, businessPurpose?: string): Promise<any> => {
    const response = await api.put(`/chat-database/sessions/${sessionId}/tables/${tableName}/description`, null, {
      params: { description, business_purpose: businessPurpose }
    });
    return response.data;
  },

  updateColumnDescription: async (sessionId: string, tableName: string, columnName: string, description: string, businessPurpose?: string): Promise<any> => {
    const response = await api.put(`/chat-database/sessions/${sessionId}/tables/${tableName}/columns/${columnName}/description`, null, {
      params: { description, business_purpose: businessPurpose }
    });
    return response.data;
  },
};
