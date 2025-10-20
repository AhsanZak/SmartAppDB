import { useEffect, useState } from 'react';
import { BarChart3, Database, FileText, MessageSquare, TrendingUp } from 'lucide-react';

export default function AnalyticsPage() {
  const [stats, setStats] = useState({
    total_knowledge_bases: 0,
    total_documents: 0,
    total_conversations: 0,
    total_queries: 0,
    avg_response_time_ms: 0,
  });

  useEffect(() => {
    // Load real data from API
    const loadData = async () => {
      try {
        const response = await fetch('http://localhost:8000/api/v1/analytics/dashboard?days=30', {
          headers: {
            Authorization: `Bearer ${localStorage.getItem('access_token')}`,
          },
        });
        
        if (response.ok) {
          const data = await response.json();
          if (data.overview) {
            setStats(data.overview);
          }
        }
      } catch (error) {
        console.error('Error loading analytics:', error);
      }
    };

    loadData();
  }, []);

  return (
    <div className="space-y-6 pr-4" dir="rtl">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
          التحليلات والإحصائيات
        </h1>
        <p className="mt-2 text-gray-600 dark:text-gray-400">
          تحليل شامل لأداء النظام واستخدامه
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">القواعد المعرفية</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white mt-1">
                {stats.total_knowledge_bases}
              </p>
            </div>
            <Database className="w-12 h-12 text-primary-600" />
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">المستندات</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white mt-1">
                {stats.total_documents}
              </p>
            </div>
            <FileText className="w-12 h-12 text-green-600" />
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">المحادثات</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white mt-1">
                {stats.total_conversations}
              </p>
            </div>
            <MessageSquare className="w-12 h-12 text-blue-600" />
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">الاستعلامات</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white mt-1">
                {stats.total_queries}
              </p>
            </div>
            <TrendingUp className="w-12 h-12 text-purple-600" />
          </div>
        </div>
      </div>

      {/* Performance Card */}
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          مقاييس الأداء
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">
              متوسط وقت الاستجابة
            </p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">
              {stats.avg_response_time_ms?.toFixed(0) || '0'} ms
            </p>
          </div>
          <div>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">
              إجمالي الاستعلامات
            </p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">
              {stats.total_queries}
            </p>
          </div>
          <div>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">
              الحالة
            </p>
            <p className="text-2xl font-bold text-green-600">
              نشط
            </p>
          </div>
        </div>
      </div>

      {/* Empty State */}
      {stats.total_queries === 0 && (
        <div className="card p-12 text-center">
          <BarChart3 className="w-20 h-20 mx-auto mb-4 text-gray-400" />
          <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
            لا توجد بيانات تحليلية حتى الآن
          </h3>
          <p className="text-gray-600 dark:text-gray-400">
            ابدأ باستخدام النظام لإنشاء قواعد معرفية ومحادثات
          </p>
        </div>
      )}
    </div>
  );
}
