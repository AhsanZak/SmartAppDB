import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { 
  Database, MessageSquare, FileText, TrendingUp, Plus, 
  Brain, BarChart3, Zap, Clock, CheckCircle 
} from 'lucide-react';
import { useKBStore } from '@/features/knowledge-bases/store/kbStore';
import toast from 'react-hot-toast';

export default function DashboardPage() {
  const navigate = useNavigate();
  const { knowledgeBases, loadKnowledgeBases } = useKBStore();
  const [stats, setStats] = useState({
    total_knowledge_bases: 0,
    total_documents: 0,
    total_conversations: 0,
    total_queries: 0,
    avg_response_time_ms: 0,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadKnowledgeBases();
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/v1/analytics/dashboard?days=30', {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('access_token')}`,
        },
      });
      
      if (response.ok) {
        const data = await response.json();
        if (data.overview) {
          // Ensure all numeric values are actually numbers
          setStats({
            total_knowledge_bases: Number(data.overview.total_knowledge_bases) || 0,
            total_documents: Number(data.overview.total_documents) || 0,
            total_conversations: Number(data.overview.total_conversations) || 0,
            total_queries: Number(data.overview.total_queries) || 0,
            avg_response_time_ms: Number(data.overview.avg_response_time_ms) || 0,
          });
        }
      }
    } catch (error) {
      console.error('Error loading stats:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 pr-4" dir="rtl">
      {/* Welcome Header */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-primary-500 via-primary-600 to-blue-600 p-8 shadow-xl">
        <div className="relative z-10">
          <h1 className="text-4xl font-bold text-white mb-2">
            مرحباً بك في Smart Mijharr
          </h1>
          <p className="text-primary-100 text-lg">
            نظام ذكي لإدارة قواعد المعرفة والمحادثة مع المستندات
          </p>
        </div>
        <div className="absolute top-0 right-0 w-64 h-64 bg-white/10 rounded-full -mr-32 -mt-32"></div>
        <div className="absolute bottom-0 left-0 w-48 h-48 bg-white/10 rounded-full -ml-24 -mb-24"></div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="card p-6 hover:shadow-xl transition-shadow">
          <div className="flex items-center justify-between mb-3">
            <div className="p-3 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl shadow-lg">
              <Database className="w-7 h-7 text-white" />
            </div>
          </div>
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">القواعد المعرفية</p>
          <p className="text-3xl font-bold text-gray-900 dark:text-white">
            {stats.total_knowledge_bases}
          </p>
        </div>

        <div className="card p-6 hover:shadow-xl transition-shadow">
          <div className="flex items-center justify-between mb-3">
            <div className="p-3 bg-gradient-to-br from-green-500 to-green-600 rounded-xl shadow-lg">
              <FileText className="w-7 h-7 text-white" />
            </div>
          </div>
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">المستندات</p>
          <p className="text-3xl font-bold text-gray-900 dark:text-white">
            {stats.total_documents}
          </p>
        </div>

        <div className="card p-6 hover:shadow-xl transition-shadow">
          <div className="flex items-center justify-between mb-3">
            <div className="p-3 bg-gradient-to-br from-cyan-500 to-cyan-600 rounded-xl shadow-lg">
              <MessageSquare className="w-7 h-7 text-white" />
            </div>
          </div>
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">المحادثات</p>
          <p className="text-3xl font-bold text-gray-900 dark:text-white">
            {stats.total_conversations}
          </p>
        </div>

        <div className="card p-6 hover:shadow-xl transition-shadow">
          <div className="flex items-center justify-between mb-3">
            <div className="p-3 bg-gradient-to-br from-orange-500 to-orange-600 rounded-xl shadow-lg">
              <TrendingUp className="w-7 h-7 text-white" />
            </div>
          </div>
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">الاستعلامات</p>
          <p className="text-3xl font-bold text-gray-900 dark:text-white">
            {stats.total_queries}
          </p>
        </div>
      </div>

      {/* Performance Metrics */}
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <BarChart3 className="w-5 h-5 text-primary-600" />
          مقاييس الأداء
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="p-4 bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-800 dark:to-gray-700 rounded-xl">
            <div className="flex items-center gap-2 mb-2">
              <Clock className="w-4 h-4 text-blue-600" />
              <p className="text-sm text-gray-600 dark:text-gray-400">متوسط وقت الاستجابة</p>
            </div>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">
              {stats.avg_response_time_ms.toFixed(0)} <span className="text-sm font-normal">ms</span>
            </p>
          </div>
          <div className="p-4 bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-800 dark:to-gray-700 rounded-xl">
            <div className="flex items-center gap-2 mb-2">
              <Zap className="w-4 h-4 text-yellow-600" />
              <p className="text-sm text-gray-600 dark:text-gray-400">إجمالي الاستعلامات</p>
            </div>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">
              {stats.total_queries}
            </p>
          </div>
          <div className="p-4 bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-800 dark:to-gray-700 rounded-xl">
            <div className="flex items-center gap-2 mb-2">
              <CheckCircle className="w-4 h-4 text-green-600" />
              <p className="text-sm text-gray-600 dark:text-gray-400">حالة النظام</p>
            </div>
            <p className="text-2xl font-bold text-green-600">نشط</p>
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="card p-6">
        <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-6 flex items-center gap-2">
          <Zap className="w-6 h-6 text-primary-600" />
          إجراءات سريعة
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <button
            onClick={() => navigate('/knowledge-bases')}
            className="group p-6 bg-gradient-to-br from-blue-50 to-blue-100 dark:from-blue-900/20 dark:to-blue-800/20 rounded-xl hover:shadow-lg transition-all transform hover:scale-105 border-2 border-blue-200 dark:border-blue-800"
          >
            <div className="w-14 h-14 mx-auto mb-4 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl flex items-center justify-center shadow-lg transform group-hover:scale-110 transition-transform">
              <Database className="w-8 h-8 text-white" />
            </div>
            <p className="font-bold text-gray-900 dark:text-white mb-1">قاعدة معرفية جديدة</p>
            <p className="text-sm text-gray-600 dark:text-gray-400">أنشئ قاعدة وارفع المستندات</p>
          </button>

          <button
            onClick={() => navigate('/models')}
            className="group p-6 bg-gradient-to-br from-cyan-50 to-cyan-100 dark:from-cyan-900/20 dark:to-cyan-800/20 rounded-xl hover:shadow-lg transition-all transform hover:scale-105 border-2 border-cyan-200 dark:border-cyan-800"
          >
            <div className="w-14 h-14 mx-auto mb-4 bg-gradient-to-br from-cyan-500 to-cyan-600 rounded-xl flex items-center justify-center shadow-lg transform group-hover:scale-110 transition-transform">
              <Brain className="w-8 h-8 text-white" />
            </div>
            <p className="font-bold text-gray-900 dark:text-white mb-1">إضافة نموذج AI</p>
            <p className="text-sm text-gray-600 dark:text-gray-400">أضف نماذج ذكاء اصطناعي</p>
          </button>

          <button
            onClick={() => {
              if (knowledgeBases.length > 0) {
                navigate(`/knowledge-bases/${knowledgeBases[0].id}/chat`);
              } else {
                toast.info('أنشئ قاعدة معرفية أولاً');
              }
            }}
            className="group p-6 bg-gradient-to-br from-green-50 to-green-100 dark:from-green-900/20 dark:to-green-800/20 rounded-xl hover:shadow-lg transition-all transform hover:scale-105 border-2 border-green-200 dark:border-green-800"
          >
            <div className="w-14 h-14 mx-auto mb-4 bg-gradient-to-br from-green-500 to-green-600 rounded-xl flex items-center justify-center shadow-lg transform group-hover:scale-110 transition-transform">
              <MessageSquare className="w-8 h-8 text-white" />
            </div>
            <p className="font-bold text-gray-900 dark:text-white mb-1">بدء محادثة</p>
            <p className="text-sm text-gray-600 dark:text-gray-400">تحدث مع المستندات</p>
          </button>
        </div>
      </div>

      {/* Recent Knowledge Bases */}
      {knowledgeBases.length > 0 && (
        <div className="card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
              <Database className="w-6 h-6 text-primary-600" />
              القواعد المعرفية الأخيرة
            </h2>
            <Link to="/knowledge-bases" className="text-primary-600 hover:text-primary-700 text-sm font-medium">
              عرض الكل ←
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {knowledgeBases.slice(0, 3).map((kb) => (
              <button
                key={kb.id}
                onClick={() => navigate(`/knowledge-bases/${kb.id}`)}
                className="text-right p-4 bg-gray-50 dark:bg-gray-700 rounded-xl hover:bg-gray-100 dark:hover:bg-gray-600 transition-all border border-gray-200 dark:border-gray-600"
              >
                <p className="font-semibold text-gray-900 dark:text-white mb-1 truncate">{kb.name}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  {new Date(kb.created_at).toLocaleDateString('ar-SA')}
                </p>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
