import { create } from 'zustand';
import { knowledgeBasesAPI } from '../api';
import toast from 'react-hot-toast';

interface KnowledgeBase {
  id: string;
  name: string;
  description?: string;
  language: string;
  status: string;
  created_at: string;
  updated_at: string;
}

interface Document {
  id: string;
  original_name: string;
  file_type: string;
  file_size: number;
  status: string;
  chunks: number;
  created_at: string;
}

interface KBState {
  knowledgeBases: KnowledgeBase[];
  currentKB: KnowledgeBase | null;
  documents: Document[];
  isLoading: boolean;
  loadKnowledgeBases: () => Promise<void>;
  loadKB: (id: string) => Promise<void>;
  createKB: (data: any) => Promise<KnowledgeBase>;
  updateKB: (id: string, data: any) => Promise<void>;
  deleteKB: (id: string) => Promise<void>;
  uploadDocument: (kbId: string, file: File) => Promise<void>;
  deleteDocument: (docId: string) => Promise<void>;
}

export const useKBStore = create<KBState>((set, get) => ({
  knowledgeBases: [],
  currentKB: null,
  documents: [],
  isLoading: false,

  loadKnowledgeBases: async () => {
    try {
      set({ isLoading: true });
      const data = await knowledgeBasesAPI.list();
      set({ knowledgeBases: data, isLoading: false });
    } catch (error: any) {
      set({ isLoading: false });
      toast.error('فشل تحميل القواعد المعرفية');
    }
  },

  loadKB: async (id: string) => {
    try {
      set({ isLoading: true });
      const data = await knowledgeBasesAPI.get(id);
      set({ 
        currentKB: data, 
        documents: data.documents || [],
        isLoading: false 
      });
    } catch (error: any) {
      set({ isLoading: false });
      toast.error('فشل تحميل القاعدة المعرفية');
    }
  },

  createKB: async (data: any) => {
    try {
      set({ isLoading: true });
      const kb = await knowledgeBasesAPI.create(data);
      set((state) => ({
        knowledgeBases: [kb, ...state.knowledgeBases],
        isLoading: false,
      }));
      toast.success('تم إنشاء القاعدة المعرفية بنجاح');
      return kb;
    } catch (error: any) {
      set({ isLoading: false });
      toast.error(error.response?.data?.detail || 'فشل إنشاء القاعدة المعرفية');
      throw error;
    }
  },

  updateKB: async (id: string, data: any) => {
    try {
      set({ isLoading: true });
      const kb = await knowledgeBasesAPI.update(id, data);
      set((state) => ({
        knowledgeBases: state.knowledgeBases.map((k) => k.id === id ? kb : k),
        currentKB: state.currentKB?.id === id ? kb : state.currentKB,
        isLoading: false,
      }));
      toast.success('تم تحديث القاعدة المعرفية بنجاح');
    } catch (error: any) {
      set({ isLoading: false });
      toast.error(error.response?.data?.detail || 'فشل تحديث القاعدة المعرفية');
      throw error;
    }
  },

  deleteKB: async (id: string) => {
    try {
      await knowledgeBasesAPI.delete(id);
      set((state) => ({
        knowledgeBases: state.knowledgeBases.filter((kb) => kb.id !== id),
      }));
      toast.success('تم حذف القاعدة المعرفية');
    } catch (error: any) {
      toast.error('فشل حذف القاعدة المعرفية');
    }
  },

  uploadDocument: async (kbId: string, file: File) => {
    try {
      const doc = await knowledgeBasesAPI.uploadDocument(kbId, file);
      set((state) => ({
        documents: [doc, ...state.documents],
      }));
      toast.success('تم رفع المستند بنجاح');
    } catch (error: any) {
      toast.error('فشل رفع المستند');
      throw error;
    }
  },

  deleteDocument: async (docId: string) => {
    try {
      await knowledgeBasesAPI.deleteDocument(docId);
      set((state) => ({
        documents: state.documents.filter((doc) => doc.id !== docId),
      }));
      toast.success('تم حذف المستند');
    } catch (error: any) {
      toast.error('فشل حذف المستند');
    }
  },
}));

