import { create } from 'zustand';
import { chatAPI } from '../api';
import toast from 'react-hot-toast';

interface Message {
  id: string;
  role: string;
  content: string;
  sources?: any[];
  created_at: string;
  response_time_ms?: number; // Milliseconds taken to generate the response
}

interface Conversation {
  id: string;
  knowledge_base_id: string;
  title: string;
  created_at: string;
}

interface ChatState {
  conversations: Conversation[];
  currentConversation: Conversation | null;
  messages: Message[];
  isLoading: boolean;
  isSending: boolean;
  loadConversations: (kbId: string) => Promise<void>;
  createConversation: (kbId: string) => Promise<void>;
  loadConversation: (id: string) => Promise<void>;
  updateConversation: (id: string, title: string) => Promise<void>;
  sendMessage: (kbId: string, message: string, conversationId?: string) => Promise<void>;
  sendStreamingMessage: (kbId: string, message: string, conversationId?: string, temperature?: number, contextWindow?: number) => Promise<void>;
  deleteConversation: (id: string) => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  currentConversation: null,
  messages: [],
  isLoading: false,
  isSending: false,

  loadConversations: async (kbId: string) => {
    try {
      set({ isLoading: true });
      const data = await chatAPI.listConversations(kbId);
      set({ conversations: data, isLoading: false });
    } catch (error: any) {
      set({ isLoading: false });
      toast.error('فشل تحميل المحادثات');
    }
  },

  createConversation: async (kbId: string) => {
    try {
      set({ currentConversation: null, messages: [] });
      toast.success('محادثة جديدة');
    } catch (error: any) {
      toast.error('فشل إنشاء المحادثة');
    }
  },

  loadConversation: async (id: string) => {
    try {
      set({ isLoading: true });
      const data = await chatAPI.getConversation(id);
      set({
        currentConversation: data,
        messages: data.messages || [],
        isLoading: false,
      });
    } catch (error: any) {
      set({ isLoading: false });
      toast.error('فشل تحميل المحادثة');
    }
  },

  sendMessage: async (kbId: string, message: string, conversationId?: string) => {
    try {
      console.log('📨 sendMessage called with:', { kbId, message, conversationId });
      set({ isSending: true });

      // Add user message immediately
      const userMessage: Message = {
        id: 'temp-user-' + Date.now(),
        role: 'USER',
        content: message,
        created_at: new Date().toISOString(),
      };

      // Add thinking placeholder for assistant
      const thinkingMessage: Message = {
        id: 'temp-assistant-' + Date.now(),
        role: 'ASSISTANT',
        content: '🤔 جارٍ التفكير...',
        created_at: new Date().toISOString(),
      };

      console.log('➕ Adding temporary messages:', { userMessage, thinkingMessage });

      set((state) => {
        console.log('📝 Current messages before adding temp:', state.messages);
        const newMessages = [...state.messages, userMessage, thinkingMessage];
        console.log('➕ Messages after adding temp:', newMessages);
        return { messages: newMessages };
      });

      const data = await chatAPI.sendMessage(kbId, {
        message,
        conversation_id: conversationId,
        stream: false,
      });

      console.log('✅ Chat API Response:', data);
      console.log('🔍 Response structure:', {
        hasUserMessage: !!data.user_message,
        hasAssistantMessage: !!data.assistant_message,
        userMessageContent: data.user_message?.content,
        assistantMessageContent: data.assistant_message?.content,
        fullResponse: JSON.stringify(data, null, 2)
      });

      // Replace temporary messages with real ones
      set((state) => {
        console.log('📝 Current state messages:', state.messages);
        
        // Remove only the temporary messages we just added
        const messagesWithoutTemp = state.messages.filter(
          m => !m.id.startsWith('temp-')
        );
        
        console.log('🧹 Messages without temp:', messagesWithoutTemp);
        
        // Ensure we have valid messages from API
        const newMessages = [];
        if (data.user_message && data.user_message.content) {
          console.log('👤 User message:', data.user_message);
          newMessages.push(data.user_message);
        } else {
          console.warn('⚠️ No valid user message in response', data.user_message);
        }
        
        if (data.assistant_message && data.assistant_message.content) {
          console.log('🤖 Assistant message:', data.assistant_message);
          newMessages.push(data.assistant_message);
        } else {
          console.warn('⚠️ No valid assistant message in response', data.assistant_message);
        }

        console.log('➕ New messages to add:', newMessages);

        const finalMessages = [
          ...messagesWithoutTemp,
          ...newMessages,
        ];

        console.log('✅ Final messages array (total: ' + finalMessages.length + '):', finalMessages);

        return {
          currentConversation: state.currentConversation || {
            id: data.conversation_id,
            knowledge_base_id: kbId,
            title: message.substring(0, 50),
            created_at: new Date().toISOString(),
          },
          messages: finalMessages,
          isSending: false,
        };
      });
    } catch (error: any) {
      console.error('Chat API Error:', error);
      console.error('Error response:', error.response);
      // Remove temporary messages on error
      set((state) => ({
        messages: state.messages.filter(m => !m.id.startsWith('temp-')),
        isSending: false,
      }));
      toast.error(error.response?.data?.detail || 'فشل إرسال الرسالة');
      throw error;
    }
  },

  sendStreamingMessage: async (kbId: string, message: string, conversationId?: string, temperature?: number, contextWindow?: number) => {
    try {
      set({ isSending: true });

      // Add user message immediately
      const userMessage: Message = {
        id: 'temp-user-' + Date.now(),
        role: 'USER',
        content: message,
        created_at: new Date().toISOString(),
      };

      const assistantMessage: Message = {
        id: 'temp-assistant-' + Date.now(),
        role: 'ASSISTANT',
        content: '🤔 جارٍ التفكير...',
        created_at: new Date().toISOString(),
      };

      set((state) => {
        const newMessages = [...state.messages, userMessage, assistantMessage];
        console.log('🔄 Adding messages with thinking:', newMessages);
        return {
          messages: newMessages,
          currentConversation: state.currentConversation || {
            id: 'temp-conv-' + Date.now(),
            knowledge_base_id: kbId,
            title: message.substring(0, 50),
            created_at: new Date().toISOString(),
          },
        };
      });

      // Track response time
      const startTime = Date.now();
      
      // Stream response with conversation ID and parameters
      let firstChunk = true;
      await chatAPI.streamMessage(
        kbId, 
        message, 
        conversationId,
        temperature,
        contextWindow, 
        (chunk) => {
          set((state) => {
            const messages = [...state.messages];
            const lastMessage = messages[messages.length - 1];
            if (lastMessage.role?.toLowerCase() === 'assistant') {
              // Replace "جارٍ التفكير..." with actual content on first chunk
              if (firstChunk && lastMessage.content === '🤔 جارٍ التفكير...') {
                console.log('🔄 Replacing thinking message with first chunk:', chunk);
                lastMessage.content = chunk;
                firstChunk = false;
              } else {
                lastMessage.content += chunk;
              }
            }
            return { messages };
          });
        },
        (convId) => {
          // Update conversation ID when received from stream
          const newConversation = {
            id: convId,
            knowledge_base_id: kbId,
            title: message.substring(0, 50),
            created_at: new Date().toISOString(),
          };
          
          set((state) => ({
            currentConversation: newConversation,
            conversations: [newConversation, ...state.conversations.filter(c => c.id !== convId)],
          }));
        }
      );

      // Calculate response time after streaming is complete
      const responseTimeMs = Date.now() - startTime;
      
      // Update assistant message with response time
      set((state) => {
        const messages = [...state.messages];
        const lastMessage = messages[messages.length - 1];
        if (lastMessage.role?.toLowerCase() === 'assistant') {
          lastMessage.response_time_ms = responseTimeMs;
        }
        return { messages };
      });

      set({ isSending: false });
    } catch (error: any) {
      set({ isSending: false});
      toast.error('فشل إرسال الرسالة');
    }
  },

  updateConversation: async (id: string, title: string) => {
    try {
      await chatAPI.updateConversation(id, { title });
      set((state) => ({
        conversations: state.conversations.map(c => 
          c.id === id ? { ...c, title } : c
        ),
        currentConversation: state.currentConversation?.id === id 
          ? { ...state.currentConversation, title } 
          : state.currentConversation,
      }));
      toast.success('تم تحديث عنوان المحادثة');
    } catch (error: any) {
      toast.error('فشل تحديث المحادثة');
    }
  },

  deleteConversation: async (id: string) => {
    try {
      await chatAPI.deleteConversation(id);
      set((state) => ({
        conversations: state.conversations.filter((c) => c.id !== id),
        currentConversation: state.currentConversation?.id === id ? null : state.currentConversation,
        messages: state.currentConversation?.id === id ? [] : state.messages,
      }));
      toast.success('تم حذف المحادثة');
    } catch (error: any) {
      toast.error('فشل حذف المحادثة');
    }
  },
}));

