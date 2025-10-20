import { useEffect, useState, useRef } from 'react';
import { useParams } from 'react-router-dom';
import { useChatStore } from '../store/chatStore';
import { useKBStore } from '@/features/knowledge-bases/store/kbStore';
import { modelsAPI } from '@/features/models/api';
import { 
  ArrowUp, Sparkles, Database, Brain, ChevronDown, Plus, 
  MessageSquare, ChevronLeft, ChevronRight, Zap, Copy, Check, Edit2, Loader2, Clock, Trash2, ArrowDown
} from 'lucide-react';
import toast from 'react-hot-toast';

export default function ChatPage() {
  const { id } = useParams<{ id: string }>();
  const { currentKB, knowledgeBases, loadKnowledgeBases, loadKB } = useKBStore();
  const { messages, sendStreamingMessage, isSending, conversations, loadConversations, createConversation, currentConversation, loadConversation, updateConversation, deleteConversation } = useChatStore();
  const [input, setInput] = useState('');
  const [models, setModels] = useState<any[]>([]);
  const [selectedModel, setSelectedModel] = useState<any>(null);
  const [selectedKB, setSelectedKB] = useState<string>(id || '');
  const [showKBDropdown, setShowKBDropdown] = useState(false);
  const [showModelDropdown, setShowModelDropdown] = useState(false);
  const [conversationsCollapsed, setConversationsCollapsed] = useState(false);
  const [temperature, setTemperature] = useState(0.6);
  const [contextWindow, setContextWindow] = useState(4000);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [editingMessageId, setEditingMessageId] = useState<string | null>(null);
  const [editConversationModal, setEditConversationModal] = useState<{show: boolean; id: string; title: string}>({show: false, id: '', title: ''});
  const [deleteConversationModal, setDeleteConversationModal] = useState<{show: boolean; id: string; title: string}>({show: false, id: '', title: ''});
  const [showDeleteAllModal, setShowDeleteAllModal] = useState(false);
  const [hoveredConvId, setHoveredConvId] = useState<string | null>(null);
  const [showScrollButton, setShowScrollButton] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadKnowledgeBases();
    loadModels();
  }, []);

  // Close dropdowns when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      const target = event.target as HTMLElement;
      
      // Check if click is outside any dropdown container
      const isOutsideKB = !target.closest('.kb-dropdown-container');
      const isOutsideModel = !target.closest('.model-dropdown-container');
      
      // Close dropdowns if clicking outside their respective containers
      if (isOutsideKB) {
        setShowKBDropdown(false);
      }
      if (isOutsideModel) {
        setShowModelDropdown(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    if (id) {
      setSelectedKB(id);
      loadKB(id);
      loadConversations(id);
    }
  }, [id]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Track scroll position to show/hide scroll-to-bottom button
  useEffect(() => {
    const container = messagesContainerRef.current;
    if (!container) return;

    const handleScroll = () => {
      const { scrollTop, scrollHeight, clientHeight } = container;
      const isNearBottom = scrollHeight - scrollTop - clientHeight < 100;
      setShowScrollButton(!isNearBottom);
    };

    container.addEventListener('scroll', handleScroll);
    return () => container.removeEventListener('scroll', handleScroll);
  }, []);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadModels = async () => {
    try {
      const data = await modelsAPI.list(true);
      setModels(data);
      
      if (data.length > 0 && !selectedModel) {
        const defaultModel = data.find((m: any) => m.is_default) || data[0];
        setSelectedModel(defaultModel);
      }
    } catch (error) {
      console.error('Failed to load models:', error);
    }
  };

  const handleSend = async () => {
    if (!input.trim() || isSending || !selectedKB) return;

    const message = input.trim();
    setInput('');
    setEditingMessageId(null);
    
    // Reset textarea height properly
    if (inputRef.current) {
      inputRef.current.style.height = 'auto';
      inputRef.current.style.height = '56px';
    }

    try {
      await sendStreamingMessage(selectedKB, message, currentConversation?.id, temperature, contextWindow);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'فشل في إرسال الرسالة');
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleNewChat = async () => {
    if (!selectedKB) return;
    await createConversation(selectedKB);
  };

  const adjustTextareaHeight = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const textarea = e.target;
    setInput(textarea.value);
    
    // Reset to auto to get accurate scrollHeight
    textarea.style.height = 'auto';
    const newHeight = Math.max(56, Math.min(textarea.scrollHeight, 200));
    textarea.style.height = newHeight + 'px';
  };

  const handleCopy = async (content: string, messageId: string) => {
    try {
      await navigator.clipboard.writeText(content);
      setCopiedId(messageId);
      setTimeout(() => setCopiedId(null), 3000);
      toast.success('تم نسخ الرسالة');
    } catch (error) {
      toast.error('فشل النسخ');
    }
  };

  const handleEdit = (message: any) => {
    setInput(message.content);
    setEditingMessageId(message.id);
    if (inputRef.current) {
      inputRef.current.focus();
      inputRef.current.style.height = '56px';
      const newHeight = Math.min(inputRef.current.scrollHeight, 200);
      inputRef.current.style.height = newHeight + 'px';
    }
  };

  const formatTime = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleTimeString('ar-EG', { hour: '2-digit', minute: '2-digit' });
  };

  const formatResponseTime = (milliseconds?: number) => {
    if (!milliseconds) return '~0s';
    const seconds = milliseconds / 1000;
    if (seconds < 1) return `${Math.round(milliseconds)}ms`;
    if (seconds < 60) return `${seconds.toFixed(1)}s`;
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.round(seconds % 60);
    return `${minutes}m ${remainingSeconds}s`;
  };

  const handleDeleteAllConversations = async () => {
    try {
      // Delete all conversations from the store
      for (const conversation of conversations) {
        await deleteConversation(conversation.id);
      }
      
      // Clear current conversation if it exists
      if (currentConversation) {
        // Reset to new conversation
        window.location.href = '/chat';
      }
      
      toast.success('تم حذف كامل السجل بنجاح');
      setShowDeleteAllModal(false);
    } catch (error) {
      console.error('Error deleting all conversations:', error);
      toast.error('فشل في حذف السجل');
    }
  };

  const handleLoadConversation = async (convId: string) => {
    await loadConversation(convId);
  };

  const handleEditConversation = () => {
    if (!editConversationModal.id || !editConversationModal.title.trim()) return;
    updateConversation(editConversationModal.id, editConversationModal.title);
    setEditConversationModal({ show: false, id: '', title: '' });
  };

  const handleDeleteConversation = async () => {
    if (!deleteConversationModal.id) return;
    await deleteConversation(deleteConversationModal.id);
    setDeleteConversationModal({ show: false, id: '', title: '' });
  };

  return (
    <>
    <div className="h-[96vh] flex gap-0 bg-white dark:bg-gray-900 overflow-hidden -mr-8" dir="rtl">
      {/* Conversations Sidebar - Smaller & Collapsible */}
      <div className="relative">
        {/* Toggle Button - Always visible, outside collapsible area */}
        <button
          onClick={() => setConversationsCollapsed(!conversationsCollapsed)}
          className="absolute -left-4 top-1/2 -translate-y-1/2 z-[60] w-6 h-6 rounded-full bg-white dark:bg-gray-800 shadow-md border border-gray-300 dark:border-gray-600 flex items-center justify-center hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
        >
          {conversationsCollapsed ? <ChevronLeft className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
        </button>
        
        <div className={`${conversationsCollapsed ? 'w-0 overflow-hidden' : 'w-64'} transition-all duration-300`}>
          <div className={`${conversationsCollapsed ? 'w-0 opacity-0 pointer-events-none border-0 overflow-hidden' : 'w-64 opacity-100 border-l border-gray-200 dark:border-gray-700'} h-[96vh] transition-all duration-300 flex flex-col bg-white dark:bg-gray-800 relative z-10`}>
          {!conversationsCollapsed && (
            <div className="w-full h-full flex flex-col">
            {/* New Chat Button - Smaller */}
            <div className="pt-6 px-4 pb-4">
              <button
                onClick={handleNewChat}
                className="w-full flex items-center justify-center gap-2 bg-gradient-to-r from-primary-600 to-primary-700 hover:from-primary-700 hover:to-primary-800 text-white font-semibold py-2 px-3 rounded-lg transition-all transform hover:scale-[1.02] shadow-md hover:shadow-lg text-sm"
              >
                <Plus className="w-4 h-4" />
                <span>محادثة جديدة</span>
              </button>
            </div>

            {/* Conversations List */}
            <div className="flex-1 overflow-y-auto overflow-x-hidden p-2 pb-24">
              <div className="flex items-center justify-between px-2 mb-2 group">
                <h3 className="text-sm font-semibold text-gray-600 dark:text-gray-300 uppercase tracking-wider">
                  السابقة
                </h3>
                {conversations.length > 0 && (
                  <button
                    onClick={() => setShowDeleteAllModal(true)}
                    className="opacity-0 group-hover:opacity-100 transition-opacity p-1 hover:bg-red-100 dark:hover:bg-red-900/20 rounded text-red-500 hover:text-red-700 dark:hover:text-red-400"
                    title="حذف كامل السجل"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                )}
              </div>
              <div className="space-y-1">
                {conversations.length === 0 ? (
                  <div className="text-center py-6 text-gray-400 dark:text-gray-500">
                    <MessageSquare className="w-6 h-6 mx-auto mb-1 opacity-50" />
                    <p className="text-xs">لا توجد محادثات</p>
                  </div>
                ) : (
                  conversations.map((conv) => (
                    <div 
                      key={conv.id}
                      className="group relative"
                      onMouseEnter={() => setHoveredConvId(conv.id)}
                      onMouseLeave={() => setHoveredConvId(null)}
                    >
                      <button
                        onClick={() => handleLoadConversation(conv.id)}
                        className={`w-full text-right p-2 rounded-lg transition-all ${
                          currentConversation?.id === conv.id
                            ? 'bg-gradient-to-r from-primary-50 to-primary-100 dark:from-primary-900/30 dark:to-primary-800/20 text-primary-700 dark:text-primary-300'
                            : 'hover:bg-gray-100 dark:hover:bg-gray-700/50 text-gray-700 dark:text-gray-300'
                        }`}
                      >
                        <div className="flex items-center gap-2">
                          <MessageSquare className="w-3 h-3 flex-shrink-0" />
                          <span className="text-xs truncate font-medium flex-1">{conv.title}</span>
                        </div>
                      </button>
                      
                      {hoveredConvId === conv.id && (
                        <div className="absolute left-2 top-1/2 -translate-y-1/2 flex gap-1">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              setEditConversationModal({ show: true, id: conv.id, title: conv.title });
                            }}
                            className="p-1 bg-white dark:bg-gray-700 hover:bg-amber-50 dark:hover:bg-amber-900/20 text-amber-600 dark:text-amber-400 rounded shadow-sm border border-gray-200 dark:border-gray-600 transition-colors"
                            title="تعديل"
                          >
                            <Edit2 className="w-3 h-3" />
                          </button>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              setDeleteConversationModal({ show: true, id: conv.id, title: conv.title });
                            }}
                            className="p-1 bg-white dark:bg-gray-700 hover:bg-red-50 dark:hover:bg-red-900/20 text-red-600 dark:text-red-400 rounded shadow-sm border border-gray-200 dark:border-gray-600 transition-colors"
                            title="حذف"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
            </div>
          )}
          </div>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Messages */}
        <div ref={messagesContainerRef} className="flex-1 overflow-y-auto p-6 relative">
          <div className="max-w-4xl mx-auto" dir="rtl">
            {/* عنوان المحادثة في المنتصف */}
            {selectedKB && (
              <div className="sticky top-0 z-10 flex justify-center mb-4">
                <div className="px-4 py-2 bg-white/10 dark:bg-gray-800/10 backdrop-blur-sm rounded-full border border-gray-200/50 dark:border-gray-700/50 shadow-sm">
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    {currentConversation?.title || 'محادثة جديدة'}
                  </span>
                </div>
              </div>
            )}

            <div className="space-y-4">
              {messages.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full text-center py-20">
                  <div className="relative mb-8">
                    <div className="absolute inset-0 blur-3xl bg-gradient-to-r from-primary-400 to-blue-400 opacity-20 rounded-full"></div>
                    <div className="relative w-24 h-24 rounded-3xl bg-gradient-to-br from-primary-500 via-primary-600 to-blue-600 flex items-center justify-center shadow-2xl transform hover:scale-110 transition-transform duration-300">
                      <Sparkles className="w-12 h-12 text-white" />
                    </div>
                  </div>
                  <h3 className="text-4xl font-bold bg-gradient-to-r from-primary-600 to-blue-600 bg-clip-text text-transparent mb-4">
                    مرحباً! أنا مساعدك الذكي
                  </h3>
                  <p className="text-gray-600 dark:text-gray-400 max-w-md mb-12 text-lg">
                    اختر قاعدة معرفية ونموذج AI، ثم ابدأ بطرح أسئلتك
                  </p>
                </div>
              ) : (
                  <>
                    {messages.filter(msg => msg.content && msg.content.trim()).map((msg, index) => {
                      console.log(`📝 Message ${index}:`, { id: msg.id, role: msg.role, content: msg.content.substring(0, 50) });
                      const isThinking = msg.content === '🤔 جارٍ التفكير...';
                      const isUser = msg.role?.toLowerCase() === 'user';
                      
                      if (isThinking && !isUser) {
                        console.log('✅ Showing thinking message for:', msg.id);
                        return (
                          <div key={msg.id || index} className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400 animate-pulse mb-2">
                            <Loader2 className="w-4 h-4 animate-spin" />
                            <span>جارٍ التفكير...</span>
                          </div>
                        );
                      }

                      return (
                        <div key={msg.id || index} className="group mb-4">
                          {isUser ? (
                            <div className="flex flex-col items-start mb-6">
                              <div className="p-4 rounded-2xl shadow-lg bg-gradient-to-br from-gray-100 to-gray-200 dark:from-gray-700 dark:to-gray-800 text-gray-900 dark:text-gray-100 border border-gray-200 dark:border-gray-600">
                                <p className="whitespace-pre-wrap text-sm leading-relaxed">{msg.content}</p>
                              </div>
                              <div className="mt-2 flex items-center gap-3 text-xs text-gray-500 dark:text-gray-400">
                                <div className="flex items-center gap-1">
                                  <Clock className="w-3 h-3" />
                                  <span>{formatTime(msg.created_at)}</span>
                                </div>
                                <button
                                  onClick={() => handleCopy(msg.content, msg.id)}
                                  className="opacity-0 group-hover:opacity-100 flex items-center gap-1 px-2 py-1 hover:text-primary-600 dark:hover:text-primary-400 hover:bg-gray-100 dark:hover:bg-gray-700 rounded transition-all"
                                  title="نسخ"
                                >
                                  {copiedId === msg.id ? (
                                    <Check className="w-3.5 h-3.5 text-green-600" />
                                  ) : (
                                    <Copy className="w-3.5 h-3.5" />
                                  )}
                                </button>
                                <button
                                  onClick={() => handleEdit(msg)}
                                  className="opacity-0 group-hover:opacity-100 flex items-center gap-1 px-2 py-1 hover:text-primary-600 dark:hover:text-primary-400 hover:bg-gray-100 dark:hover:bg-gray-700 rounded transition-all"
                                  title="تعديل"
                                >
                                  <Edit2 className="w-3.5 h-3.5" />
                                </button>
                              </div>
                            </div>
                          ) : (
                            <div className="flex-1 mb-8 mt-4">
                              <div className="text-gray-900 dark:text-gray-100">
                                <p className="whitespace-pre-wrap text-sm leading-relaxed">{msg.content}</p>
                              </div>
                              <div className="mt-2 flex items-center gap-3 text-xs text-gray-500 dark:text-gray-400">
                                <div className="flex items-center gap-1">
                                  <Clock className="w-3 h-3" />
                                  <span>{formatTime(msg.created_at)}</span>
                                </div>
                                <div className="flex items-center gap-1">
                                  <Brain className="w-3 h-3" />
                                  <span>{selectedModel?.display_name || 'AI'}</span>
                                </div>
                                <div className="flex items-center gap-1">
                                  <Zap className="w-3 h-3" />
                                  <span>{formatResponseTime(msg.response_time_ms)}</span>
                                </div>
                                <button
                                  onClick={() => handleCopy(msg.content, msg.id)}
                                  className="opacity-0 group-hover:opacity-100 flex items-center gap-1 px-2 py-1 hover:text-primary-600 dark:hover:text-primary-400 hover:bg-gray-100 dark:hover:bg-gray-700 rounded transition-all"
                                  title="نسخ"
                                >
                                  {copiedId === msg.id ? (
                                    <Check className="w-3.5 h-3.5 text-green-600" />
                                  ) : (
                                    <Copy className="w-3.5 h-3.5" />
                                  )}
                                </button>
                              </div>
                              {msg.sources && msg.sources.length > 0 && (
                                <div className="mt-2 flex items-center gap-2 text-xs text-gray-500 dark:text-gray-400">
                                  <Database className="w-3 h-3" />
                                  <span className="font-medium">{msg.sources.length} مصادر</span>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                    <div ref={messagesEndRef} />
                  </>
              )}
            </div>
          </div>

          {/* Scroll to Bottom Button */}
          {showScrollButton && (
            <button
              onClick={scrollToBottom}
              className="absolute bottom-2 left-1/2 transform -translate-x-1/2 z-20 w-10 h-10 rounded-full bg-white dark:bg-gray-700 hover:bg-gray-50 dark:hover:bg-gray-600 text-primary-600 dark:text-primary-400 shadow-lg hover:shadow-xl transition-all flex items-center justify-center group border-2 border-gray-200 dark:border-gray-600"
              title="العودة للأسفل"
            >
              <ArrowDown className="w-5 h-5 group-hover:translate-y-0.5 transition-transform" />
            </button>
          )}
        </div>

        {/* Input Area - Redesigned */}
        <div className="bg-white dark:bg-gray-800 px-4 pt-1 pb-0 relative z-0">
          <div className="max-w-4xl mx-auto">
            {/* Combined Input Container */}
            <div className="relative bg-gray-50 dark:bg-gray-900 rounded-2xl border-2 border-gray-200 dark:border-gray-700 transition-all shadow-sm overflow-visible">
              {/* Top Row: KB & Model Selectors */}
              <div className="flex gap-0 border-b border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800">
                {/* KB Selector */}
                <div className="relative flex-1 border-l border-gray-200 dark:border-gray-700 kb-dropdown-container">
                  <button
                    onClick={() => {
                      setShowKBDropdown(!showKBDropdown);
                      setShowModelDropdown(false); // Close model dropdown when opening KB dropdown
                    }}
                    className="w-full flex items-center justify-between gap-2 px-3 py-2 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors text-xs"
                  >
                    <div className="flex items-center gap-1.5 flex-1 min-w-0">
                      <Database className="w-3.5 h-3.5 flex-shrink-0 text-primary-600" />
                      <div className="flex flex-col min-w-0">
                        <span className="truncate font-medium">{currentKB?.name || 'اختر قاعدة'}</span>
                        {knowledgeBases.length > 0 && (
                          <span className="text-xs text-gray-500 dark:text-gray-400 truncate">
                            {knowledgeBases.length} قواعد معرفة متاحة
                          </span>
                        )}
                      </div>
                    </div>
                    <ChevronDown className={`w-3 h-3 flex-shrink-0 transition-transform ${showKBDropdown ? 'rotate-180' : ''}`} />
                  </button>
                  {showKBDropdown && (
                    <div className="absolute bottom-full mb-1 left-0 right-0 bg-white dark:bg-gray-800 rounded-lg shadow-2xl border border-gray-200 dark:border-gray-700 max-h-64 overflow-y-auto z-50">
                      {knowledgeBases.length === 0 ? (
                        <div className="px-3 py-2 text-xs text-gray-500 dark:text-gray-400">
                          لا توجد قواعد معرفة متاحة
                        </div>
                      ) : (
                        <>
                          <div className="px-3 py-2 text-xs font-medium text-gray-700 dark:text-gray-300 border-b border-gray-200 dark:border-gray-600">
                            قواعد المعرفة المتاحة ({knowledgeBases.length})
                          </div>
                          {knowledgeBases.map((kb) => (
                            <button
                              key={kb.id}
                              onClick={() => {
                                setSelectedKB(kb.id);
                                loadKB(kb.id);
                                loadConversations(kb.id);
                                setShowKBDropdown(false);
                              }}
                              className={`w-full text-right px-3 py-2 hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-colors text-xs border-b border-gray-100 dark:border-gray-700 last:border-0 flex items-center justify-between ${
                                selectedKB === kb.id ? 'bg-primary-50 dark:bg-primary-900/20' : ''
                              }`}
                            >
                              <div className="flex flex-col gap-1 w-full">
                                <span className="font-medium text-sm text-gray-900 dark:text-gray-100">
                                  {kb.name}
                                </span>
                                <span className="text-xs bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300 px-1.5 py-0.5 rounded self-start">
                                  متاح
                                </span>
                              </div>
                              {selectedKB === kb.id && (
                                <span className="text-xs text-primary-600 dark:text-primary-400">✓</span>
                              )}
                            </button>
                          ))}
                        </>
                      )}
                    </div>
                  )}
                </div>

                {/* Model Selector */}
                <div className="relative flex-1 model-dropdown-container">
                  <button
                    onClick={() => {
                      setShowModelDropdown(!showModelDropdown);
                      setShowKBDropdown(false); // Close KB dropdown when opening model dropdown
                    }}
                    className="w-full flex items-center justify-between gap-2 px-3 py-2 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors text-xs"
                  >
                    <div className="flex items-center gap-1.5 flex-1 min-w-0">
                      <Brain className="w-3.5 h-3.5 flex-shrink-0 text-blue-600" />
                      <div className="flex flex-col min-w-0">
                        <span className="truncate font-medium">{selectedModel?.display_name || 'اختر نموذج'}</span>
                        {selectedModel && (
                          <span className="text-xs text-gray-500 dark:text-gray-400 truncate">
                            {models.length} نماذج متاحة
                          </span>
                        )}
                      </div>
                    </div>
                    <ChevronDown className={`w-3 h-3 flex-shrink-0 transition-transform ${showModelDropdown ? 'rotate-180' : ''}`} />
                  </button>
                  {showModelDropdown && (
                    <div className="absolute bottom-full mb-1 left-0 right-0 bg-white dark:bg-gray-800 rounded-lg shadow-2xl border border-gray-200 dark:border-gray-700 max-h-64 overflow-y-auto z-50">
                      {models.length === 0 ? (
                        <div className="px-3 py-2 text-xs text-gray-500 dark:text-gray-400">
                          لا توجد نماذج متاحة
                        </div>
                      ) : (
                        <>
                          <div className="px-3 py-2 text-xs font-medium text-gray-700 dark:text-gray-300 border-b border-gray-200 dark:border-gray-600">
                            النماذج المتاحة ({models.length})
                          </div>
                          {models.map((model) => (
                            <button
                              key={model.id}
                              onClick={() => {
                                setSelectedModel(model);
                                setShowModelDropdown(false);
                              }}
                              className={`w-full text-right px-3 py-2 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-colors text-xs border-b border-gray-100 dark:border-gray-700 last:border-0 flex items-center justify-between ${
                                selectedModel?.id === model.id ? 'bg-blue-50 dark:bg-blue-900/20' : ''
                              }`}
                            >
                              <div className="flex flex-col gap-1 w-full">
                                <span className="font-medium text-sm text-gray-900 dark:text-gray-100">
                                  {model.display_name}
                                </span>
                                <span className="text-xs text-gray-500 dark:text-gray-400">
                                  {model.name}
                                </span>
                                {model.is_default && (
                                  <span className="text-xs bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 px-1.5 py-0.5 rounded self-start">
                                    افتراضي
                                  </span>
                                )}
                              </div>
                              {selectedModel?.id === model.id && (
                                <span className="text-xs text-blue-600 dark:text-blue-400">✓</span>
                              )}
                            </button>
                          ))}
                        </>
                      )}
                    </div>
                  )}
                </div>

                {/* Temperature Control - Compact */}
                <div className="flex items-center gap-1 px-2 py-1.5 border-l border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800/50">
                  <Zap className="w-3 h-3 text-orange-600 flex-shrink-0" />
                  <span className="text-xs text-gray-600 dark:text-gray-400 whitespace-nowrap">T:</span>
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.1"
                    value={temperature}
                    onChange={(e) => setTemperature(parseFloat(e.target.value))}
                    className="w-16 h-1 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer slider"
                  />
                  <span className="text-xs text-gray-900 dark:text-white font-medium w-6">
                    {temperature.toFixed(1)}
                  </span>
                </div>

                {/* Context Window Control - Compact */}
                <div className="flex items-center gap-1 px-2 py-1.5 border-l border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800/50">
                  <Database className="w-3 h-3 text-cyan-600 flex-shrink-0" />
                  <span className="text-xs text-gray-600 dark:text-gray-400 whitespace-nowrap">C:</span>
                  <input
                    type="range"
                    min="1000"
                    max="8000"
                    step="1000"
                    value={contextWindow}
                    onChange={(e) => setContextWindow(parseInt(e.target.value))}
                    className="w-16 h-1 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer slider"
                  />
                  <span className="text-xs text-gray-900 dark:text-white font-medium w-8">
                    {(contextWindow/1000).toFixed(0)}k
                  </span>
                </div>
              </div>

              {/* Textarea with integrated send button */}
              <div className="relative">
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={adjustTextareaHeight}
                  onKeyPress={handleKeyPress}
                  placeholder="اكتب سؤالك هنا... (Enter للإرسال)"
                  className="w-full resize-none py-4 px-4 pr-14 text-sm bg-transparent border-none focus:outline-none focus:ring-0 text-gray-900 dark:text-white placeholder-gray-400"
                  disabled={isSending || !selectedKB}
                  style={{ minHeight: '56px', maxHeight: '200px' }}
                />
                <button
                  onClick={handleSend}
                  disabled={isSending || !input.trim() || !selectedKB}
                  className="absolute left-2 bottom-2 w-10 h-10 rounded-full bg-gradient-to-r from-primary-600 to-primary-700 hover:from-primary-700 hover:to-primary-800 disabled:from-gray-300 disabled:to-gray-400 dark:disabled:from-gray-700 dark:disabled:to-gray-600 text-white transition-all flex items-center justify-center shadow-lg hover:shadow-xl transform hover:scale-105 disabled:transform-none disabled:cursor-not-allowed group"
                >
                  {isSending ? (
                    <div className="animate-spin rounded-full h-5 w-5 border-2 border-white border-t-transparent" />
                  ) : (
                    <ArrowUp className="w-5 h-5 transform group-hover:-translate-y-0.5 transition-transform" />
                  )}
                </button>
              </div>
            </div>

            {/* Hints */}
            <div className="mt-1 mb-4 flex items-center justify-between text-xs text-gray-500 dark:text-gray-400 px-1">
              <div className="flex items-center gap-3">
                <span className="flex items-center gap-1">
                  <Zap className="w-3 h-3" />
                  Enter للإرسال
                </span>
                <span>Shift + Enter للسطر الجديد</span>
              </div>
              {selectedKB && selectedModel && (
                <span className="text-green-600 dark:text-green-400 font-medium flex items-center gap-1">
                  <span className="w-1.5 h-1.5 bg-green-500 rounded-full animate-pulse"></span>
                  جاهز
                </span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Edit Conversation Modal */}
      {editConversationModal.show && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50" dir="rtl">
          <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl max-w-md w-full mx-4 p-6">
            <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-4">
              تعديل عنوان المحادثة
            </h3>
            <input
              type="text"
              value={editConversationModal.title}
              onChange={(e) => setEditConversationModal({...editConversationModal, title: e.target.value})}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              placeholder="عنوان المحادثة"
            />
            <div className="flex gap-3 mt-6">
              <button
                onClick={handleEditConversation}
                className="flex-1 px-4 py-2 bg-gradient-to-r from-primary-600 to-primary-700 hover:from-primary-700 hover:to-primary-800 text-white font-medium rounded-lg transition-all"
              >
                حفظ
              </button>
              <button
                onClick={() => setEditConversationModal({ show: false, id: '', title: '' })}
                className="flex-1 px-4 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 font-medium rounded-lg transition-all border border-gray-300 dark:border-gray-600"
              >
                إلغاء
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Conversation Modal */}
      {deleteConversationModal.show && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50" dir="rtl">
          <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl max-w-md w-full mx-4 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-12 h-12 rounded-xl bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
                <Trash2 className="w-6 h-6 text-red-600 dark:text-red-400" />
              </div>
              <div>
                <h3 className="text-xl font-bold text-gray-900 dark:text-white">
                  تأكيد الحذف
                </h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  هذا الإجراء لا يمكن التراجع عنه
                </p>
              </div>
            </div>
            <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-4 mb-6">
              <p className="text-sm text-amber-800 dark:text-amber-200">
                <strong>المحادثة:</strong> "{deleteConversationModal.title}"
              </p>
              <p className="text-sm text-amber-700 dark:text-amber-300 mt-2">
                سيتم حذف جميع الرسائل في هذه المحادثة بشكل دائم.
              </p>
            </div>
            <div className="flex gap-3">
              <button
                onClick={handleDeleteConversation}
                className="flex-1 px-4 py-2 bg-gradient-to-r from-red-600 to-red-700 hover:from-red-700 hover:to-red-800 text-white font-medium rounded-lg transition-all"
              >
                حذف نهائياً
              </button>
              <button
                onClick={() => setDeleteConversationModal({ show: false, id: '', title: '' })}
                className="flex-1 px-4 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 font-medium rounded-lg transition-all border border-gray-300 dark:border-gray-600"
              >
                إلغاء
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete All Conversations Modal */}
      {showDeleteAllModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50" dir="rtl">
          <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl max-w-md w-full mx-4 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-12 h-12 rounded-xl bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
                <Trash2 className="w-6 h-6 text-red-600 dark:text-red-400" />
              </div>
              <div>
                <h3 className="text-xl font-bold text-gray-900 dark:text-white">
                  حذف كامل السجل
                </h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  هذا الإجراء دائم ولا يمكن التراجع عنه
                </p>
              </div>
            </div>
            <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4 mb-6">
              <p className="text-sm text-red-800 dark:text-red-200 font-semibold mb-2">
                ⚠️ تحذير: عملية حذف دائمة
              </p>
              <p className="text-sm text-red-700 dark:text-red-300">
                سيتم حذف <strong>جميع المحادثات</strong> في السجل بشكل نهائي. 
                هذا الإجراء لا يمكن التراجع عنه وسيتم فقدان جميع البيانات نهائياً.
              </p>
              <p className="text-sm text-red-600 dark:text-red-400 mt-2">
                عدد المحادثات: <strong>{conversations.length}</strong>
              </p>
            </div>
            <div className="flex gap-3">
              <button
                onClick={handleDeleteAllConversations}
                className="flex-1 px-4 py-2 bg-gradient-to-r from-red-600 to-red-700 hover:from-red-700 hover:to-red-800 text-white font-medium rounded-lg transition-all"
              >
                حذف كامل السجل نهائياً
              </button>
              <button
                onClick={() => setShowDeleteAllModal(false)}
                className="flex-1 px-4 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 font-medium rounded-lg transition-all border border-gray-300 dark:border-gray-600"
              >
                إلغاء
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
    </>
  );
}
