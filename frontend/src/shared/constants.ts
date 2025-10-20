/**
 * Application Constants
 */

export const APP_NAME = import.meta.env.VITE_APP_NAME || 'Smart Mijharr';

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export const SUPPORTED_FILE_TYPES = [
  'pdf',
  'docx',
  'doc',
  'txt',
  'md',
  'csv',
  'xlsx',
  'pptx',
];

export const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB

export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  KNOWLEDGE_BASES: '/knowledge-bases',
  KNOWLEDGE_BASE_DETAIL: '/knowledge-bases/:id',
  CHAT: '/knowledge-bases/:id/chat',
  ANALYTICS: '/analytics',
} as const;

export const USER_ROLES = {
  ADMIN: 'ADMIN',
  USER: 'USER',
} as const;

export const LANGUAGES = {
  AR: 'ar',
  EN: 'en',
  BOTH: 'both',
} as const;

