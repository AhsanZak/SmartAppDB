/**
 * Embedding Models API Client
 */
import api from '@/shared/api';

export interface EmbeddingModelType {
  type: 'multilingual' | 'arabic_specialized' | 'chinese_specialized' | 'long_context' | 'fast' | 'custom';
}

export interface EmbeddingModelStatus {
  status: 'available' | 'downloading' | 'ready' | 'failed' | 'disabled';
}

export interface EmbeddingModel {
  id: string;
  name: string;
  display_name: string;
  description?: string;
  model_type: string;
  model_path: string;
  dimensions: number;
  max_sequence_length: number;
  supported_languages: string[];
  strengths: string[];
  size_mb?: number;
  speed_rating: number;
  quality_rating: number;
  status: string;
  is_active: boolean;
  is_default: boolean;
  remote_api_url?: string;
  parameters: Record<string, any>;
  extra_metadata: Record<string, any>;
  order_index: number;
  created_at: string;
  updated_at: string;
}

export interface RecommendedModel {
  name: string;
  display_name: string;
  description: string;
  model_type: string;
  model_path: string;
  dimensions: number;
  max_sequence_length: number;
  supported_languages: string[];
  strengths: string[];
  size_mb: number;
  speed_rating: number;
  quality_rating: number;
  recommended_for: string[];
  is_installed: boolean;
}

export interface CreateEmbeddingModelRequest {
  name: string;
  display_name: string;
  description?: string;
  model_type: string;
  model_path: string;
  dimensions: number;
  max_sequence_length?: number;
  supported_languages?: string[];
  strengths?: string[];
  size_mb?: number;
  speed_rating?: number;
  quality_rating?: number;
  is_active?: boolean;
  remote_api_url?: string;
  remote_api_key?: string;
  parameters?: Record<string, any>;
  order_index?: number;
}

export interface UpdateEmbeddingModelRequest {
  display_name?: string;
  description?: string;
  is_active?: boolean;
  status?: string;
  remote_api_url?: string;
  remote_api_key?: string;
  parameters?: Record<string, any>;
  order_index?: number;
}

export interface TestModelRequest {
  text: string;
}

export interface TestModelResponse {
  success: boolean;
  model_id: string;
  model_name: string;
  dimensions: number;
  embedding_sample: number[];
  processing_time_ms: number;
  message?: string;
}

export const embeddingModelsAPI = {
  /**
   * Get recommended embedding models
   */
  getRecommended: async (modelType?: string): Promise<RecommendedModel[]> => {
    const params = modelType ? { model_type: modelType } : {};
    const response = await api.get('/embedding-models/recommended', { params });
    return response.data;
  },

  /**
   * Create a new embedding model
   */
  create: async (data: CreateEmbeddingModelRequest): Promise<EmbeddingModel> => {
    const response = await api.post('/embedding-models/', data);
    return response.data;
  },

  /**
   * Get all embedding models
   */
  list: async (modelType?: string, isActive?: boolean): Promise<EmbeddingModel[]> => {
    const params: any = {};
    if (modelType) params.model_type = modelType;
    if (isActive !== undefined) params.is_active = isActive;
    const response = await api.get('/embedding-models/', { params });
    return response.data;
  },

  /**
   * Get a specific embedding model
   */
  get: async (modelId: string): Promise<EmbeddingModel> => {
    const response = await api.get(`/embedding-models/${modelId}`);
    return response.data;
  },

  /**
   * Get the default embedding model
   */
  getDefault: async (): Promise<EmbeddingModel | null> => {
    const response = await api.get('/embedding-models/default/current');
    return response.data;
  },

  /**
   * Update an embedding model
   */
  update: async (modelId: string, data: UpdateEmbeddingModelRequest): Promise<EmbeddingModel> => {
    const response = await api.put(`/embedding-models/${modelId}`, data);
    return response.data;
  },

  /**
   * Delete an embedding model
   */
  delete: async (modelId: string): Promise<void> => {
    await api.delete(`/embedding-models/${modelId}`);
  },

  /**
   * Set a model as default
   */
  setDefault: async (modelId: string): Promise<EmbeddingModel> => {
    const response = await api.post(`/embedding-models/${modelId}/set-default`);
    return response.data;
  },

  /**
   * Test an embedding model
   */
  test: async (modelId: string, text: string): Promise<TestModelResponse> => {
    const response = await api.post(`/embedding-models/${modelId}/test`, { text });
    return response.data;
  },

  // Auto-installation methods
  autoInstall: async (): Promise<any> => {
    const response = await api.post('/embedding-models/auto-install');
    return response.data;
  },

  getInstallationStatus: async (): Promise<any> => {
    const response = await api.get('/embedding-models/installation-status');
    return response.data;
  },

  checkAndInstallMissing: async (): Promise<any> => {
    const response = await api.post('/embedding-models/check-and-install-missing');
    return response.data;
  },
};

