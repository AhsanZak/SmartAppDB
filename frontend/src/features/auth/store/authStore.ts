import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { authAPI } from '../api';
import toast from 'react-hot-toast';

interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: string;
  language: string;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: any) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<void>;
}

export const useAuthStore = create<AuthState>(
  persist(
    (set) => ({
      user: null,
      isAuthenticated: false,
      isLoading: true, // Start with true to prevent flash

  login: async (email, password) => {
    try {
      set({ isLoading: true });
      const data = await authAPI.login(email, password);
      
      localStorage.setItem('access_token', data.tokens.access_token);
      localStorage.setItem('refresh_token', data.tokens.refresh_token);
      
      set({ user: data.user, isAuthenticated: true, isLoading: false });
      toast.success('تم تسجيل الدخول بنجاح');
    } catch (error: any) {
      set({ isLoading: false });
      toast.error(error.response?.data?.detail || 'خطأ في تسجيل الدخول');
      throw error;
    }
  },

  register: async (userData) => {
    try {
      set({ isLoading: true });
      const data = await authAPI.register(userData);
      
      localStorage.setItem('access_token', data.tokens.access_token);
      localStorage.setItem('refresh_token', data.tokens.refresh_token);
      
      set({ user: data.user, isAuthenticated: true, isLoading: false });
      toast.success('تم إنشاء الحساب بنجاح');
    } catch (error: any) {
      set({ isLoading: false });
      toast.error(error.response?.data?.detail || 'خطأ في إنشاء الحساب');
      throw error;
    }
  },

  logout: async () => {
    try {
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        await authAPI.logout(refreshToken);
      }
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      set({ user: null, isAuthenticated: false });
      toast.success('تم تسجيل الخروج بنجاح');
    }
  },

  checkAuth: async () => {
    const token = localStorage.getItem('access_token');
    
    if (!token) {
      set({ isAuthenticated: false, user: null, isLoading: false });
      return;
    }

    // Set loading at the start
    set({ isLoading: true });

    try {
      const user = await authAPI.getCurrentUser();
      set({ user, isAuthenticated: true, isLoading: false });
    } catch (error: any) {
      console.error('Auth check failed:', error);
      
      // Only clear auth if it's actually unauthorized (401)
      // For network errors or 500s, keep user logged in
      if (error.response?.status === 401) {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        set({ user: null, isAuthenticated: false, isLoading: false });
      } else {
        // Network error or server error - assume user is still logged in
        console.log('Network/Server error - keeping user logged in');
        set({ isAuthenticated: true, isLoading: false });
      }
    }
  },
}),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);

