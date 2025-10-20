/**
 * Shared TypeScript Types
 */

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: 'ADMIN' | 'USER';
  status: 'ACTIVE' | 'INACTIVE';
  avatar?: string;
  language: 'ar' | 'en';
  last_login_at?: string;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeBase {
  id: string;
  name: string;
  description?: string;
  user_id: string;
  language: 'ar' | 'en' | 'both';
  status: 'ACTIVE' | 'ARCHIVED' | 'PROCESSING';
  created_at: string;
  updated_at: string;
  documents?: Document[];
}

export interface Document {
  id: string;
  knowledge_base_id: string;
  file_name: string;
  original_name: string;
  file_type: string;
  file_size: number;
  status: 'UPLOADING' | 'PROCESSING' | 'READY' | 'FAILED';
  processing_error?: string;
  chunks: number;
  created_at: string;
  updated_at: string;
}

export interface Conversation {
  id: string;
  knowledge_base_id: string;
  user_id: string;
  title: string;
  language: 'ar' | 'en';
  created_at: string;
  updated_at: string;
  messages?: Message[];
}

export interface Message {
  id: string;
  conversation_id: string;
  role: 'USER' | 'ASSISTANT' | 'SYSTEM';
  content: string;
  sources?: Source[];
  created_at: string;
}

export interface Source {
  text: string;
  score: number;
  chunk_index: number;
  document_id: string;
}

export interface APIResponse<T = any> {
  success: boolean;
  message?: string;
  data?: T;
  errors?: Array<{
    field: string;
    message: string;
  }>;
}

