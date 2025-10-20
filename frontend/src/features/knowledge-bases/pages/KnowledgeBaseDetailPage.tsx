import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useKBStore } from '../store/kbStore';
import FileUploader from '../components/FileUploader';
import { getFileIcon, getFileColor } from '@/shared/utils';
import { 
  ArrowRight, 
  MessageSquare, 
  FileText, 
  Trash2, 
  Download,
  Sparkles,
  Clock,
  CheckCircle,
  AlertCircle,
  Upload,
  List,
  RefreshCw,
} from 'lucide-react';
import toast from 'react-hot-toast';

export default function KnowledgeBaseDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { currentKB, documents, loadKB, uploadDocument, deleteDocument, isLoading } = useKBStore();
  const [activeTab, setActiveTab] = useState<'documents' | 'upload'>('documents');
  const [showRebuildModal, setShowRebuildModal] = useState(false);
  const [isRebuilding, setIsRebuilding] = useState(false);

  useEffect(() => {
    if (id) {
      loadKB(id);
    }
  }, [id]);

  const handleUpload = async (file: File) => {
    if (id) {
      await uploadDocument(id, file);
      await loadKB(id);
    }
  };

  const handleDeleteDoc = async (docId: string, name: string) => {
    if (confirm(`هل أنت متأكد من حذف "${name}"؟`)) {
      await deleteDocument(docId);
      if (id) await loadKB(id);
    }
  };

  const handleRetryDoc = async (docId: string) => {
    try {
      const { knowledgeBasesAPI } = await import('../api');
      await knowledgeBasesAPI.retryDocument(docId);
      toast.success('جاري إعادة معالجة المستند...');
      if (id) {
        setTimeout(() => loadKB(id), 2000);
      }
    } catch (error) {
      toast.error('فشلت إعادة المحاولة');
    }
  };

  const handleRebuildCollection = async () => {
    if (!id) return;
    setShowRebuildModal(false);
    setIsRebuilding(true);
    
    try {
      const { knowledgeBasesAPI } = await import('../api');
      const result = await knowledgeBasesAPI.rebuildCollection(id);
      toast.success(
        `${result.message}\n\nنجح: ${result.success_count}\nفشل: ${result.failed_count}`,
        { duration: 5000 }
      );
      await loadKB(id);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'فشل في إعادة بناء القاعدة المعرفية');
    } finally {
      setIsRebuilding(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'READY':
        return <CheckCircle className="w-4 h-4 text-green-600" />;
      case 'PROCESSING':
        return <Clock className="w-4 h-4 text-yellow-600 animate-spin" />;
      case 'FAILED':
        return <AlertCircle className="w-4 h-4 text-red-600" />;
      default:
        return <Clock className="w-4 h-4 text-gray-600" />;
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'READY':
        return 'جاهز';
      case 'PROCESSING':
        return 'جاري المعالجة';
      case 'FAILED':
        return 'فشل';
      case 'UPLOADING':
        return 'جاري الرفع';
      default:
        return status;
    }
  };

  const getStatusBadgeClass = (status: string) => {
    switch (status) {
      case 'READY':
        return 'bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-300 border-green-200 dark:border-green-800';
      case 'PROCESSING':
        return 'bg-yellow-50 dark:bg-yellow-900/20 text-yellow-700 dark:text-yellow-300 border-yellow-200 dark:border-yellow-800';
      case 'FAILED':
        return 'bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800';
      default:
        return 'bg-gray-50 dark:bg-gray-900/20 text-gray-700 dark:text-gray-300 border-gray-200 dark:border-gray-800';
    }
  };

  if (isLoading || !currentKB) {
    return (
      <div className="flex justify-center items-center h-96" dir="rtl">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600" />
      </div>
    );
  }

  return (
    <div className="space-y-6 pr-4" dir="rtl">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/knowledge-bases')}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <ArrowRight className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-700 dark:from-white dark:to-gray-300 bg-clip-text text-transparent">
              {currentKB.name}
            </h1>
            {currentKB.description && (
              <p className="text-gray-600 dark:text-gray-400 mt-1">
                {currentKB.description}
              </p>
            )}
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowRebuildModal(true)}
            className="btn bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-600 hover:to-amber-700 text-white flex items-center gap-2 shadow-lg hover:shadow-xl transform hover:scale-[1.02] transition-all disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
            disabled={documents.filter(d => d.status === 'READY').length === 0 || isRebuilding}
            title={
              isRebuilding 
                ? 'جاري إعادة بناء القاعدة المعرفية...' 
                : documents.filter(d => d.status === 'READY').length === 0 
                  ? 'لا توجد مستندات مكتملة لإعادة البناء' 
                  : 'إعادة بناء القاعدة المعرفية من المستندات الموجودة'
            }
          >
            <RefreshCw className={`w-5 h-5 ${isRebuilding ? 'animate-spin' : ''}`} />
            {isRebuilding ? 'جاري إعادة البناء...' : 'إعادة بناء Collection'}
          </button>
          
          <button
            onClick={() => navigate(`/knowledge-bases/${id}/chat`)}
            className="btn bg-gradient-to-r from-green-600 to-green-700 hover:from-green-700 hover:to-green-800 text-white flex items-center gap-2 shadow-lg hover:shadow-xl transform hover:scale-[1.02] transition-all disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
            disabled={documents.length === 0}
            title={documents.length === 0 ? 'ارفع مستندات أولاً' : 'بدء محادثة مع المستندات'}
          >
            <MessageSquare className="w-5 h-5" />
            بدء محادثة
            <Sparkles className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card p-4">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-blue-100 dark:bg-blue-900 rounded-xl">
              <FileText className="w-6 h-6 text-blue-600 dark:text-blue-400" />
            </div>
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">المستندات</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">{documents.length}</p>
            </div>
          </div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-green-100 dark:bg-green-900 rounded-xl">
              <CheckCircle className="w-6 h-6 text-green-600 dark:text-green-400" />
            </div>
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">جاهز</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">
                {documents.filter(d => d.status === 'READY').length}
              </p>
            </div>
          </div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-3">
          <div className="p-3 bg-cyan-100 dark:bg-cyan-900 rounded-xl">
            <MessageSquare className="w-6 h-6 text-cyan-600 dark:text-cyan-400" />
          </div>
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">اللغة</p>
              <p className="text-lg font-bold text-gray-900 dark:text-white">
                {currentKB.language === 'ar' ? 'عربي' : currentKB.language === 'en' ? 'English' : 'Both'}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="card overflow-hidden">
        {/* Tab Headers */}
        <div className="flex border-b border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800">
          <button
            onClick={() => setActiveTab('documents')}
            className={`flex-1 flex items-center justify-center gap-2 px-6 py-4 font-semibold transition-all ${
              activeTab === 'documents'
                ? 'bg-white dark:bg-gray-900 text-primary-600 dark:text-primary-400 border-b-2 border-primary-600'
                : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200 hover:bg-gray-100 dark:hover:bg-gray-700'
            }`}
          >
            <List className="w-5 h-5" />
            <span>المستندات ({documents.length})</span>
          </button>
          <button
            onClick={() => setActiveTab('upload')}
            className={`flex-1 flex items-center justify-center gap-2 px-6 py-4 font-semibold transition-all ${
              activeTab === 'upload'
                ? 'bg-white dark:bg-gray-900 text-primary-600 dark:text-primary-400 border-b-2 border-primary-600'
                : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200 hover:bg-gray-100 dark:hover:bg-gray-700'
            }`}
          >
            <Upload className="w-5 h-5" />
            <span>رفع ملفات جديدة</span>
          </button>
        </div>

        {/* Tab Content */}
        <div className="p-6">
          {activeTab === 'documents' ? (
            /* Documents List Tab */
            documents.length === 0 ? (
              <div className="text-center py-12">
                <div className="relative mb-6">
                  <div className="absolute inset-0 blur-2xl bg-gradient-to-r from-blue-400 to-purple-400 opacity-20 rounded-full"></div>
                  <FileText className="relative w-20 h-20 mx-auto text-gray-300 dark:text-gray-600" />
                </div>
                <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
                  لا توجد مستندات
                </h3>
                <p className="text-gray-600 dark:text-gray-400 mb-6">
                  ابدأ برفع أول مستند لإنشاء قاعدتك المعرفية
                </p>
                <button
                  onClick={() => setActiveTab('upload')}
                  className="btn bg-gradient-to-r from-primary-600 to-primary-700 hover:from-primary-700 hover:to-primary-800 text-white inline-flex items-center gap-2"
                >
                  <Upload className="w-4 h-4" />
                  رفع مستندات
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                {documents.map((doc) => (
                  <div
                    key={doc.id}
                    className="group flex items-center justify-between p-4 bg-gradient-to-r from-gray-50 to-gray-100 dark:from-gray-800 dark:to-gray-700 rounded-xl border border-gray-200 dark:border-gray-600 hover:shadow-lg transition-all"
                  >
                    <div className="flex items-center gap-4 flex-1 min-w-0">
                      {/* Dynamic Icon based on file type */}
                      <div className={`p-3 bg-gradient-to-br ${getFileColor(doc.file_type)} rounded-xl shadow-lg text-3xl flex items-center justify-center`}>
                        {getFileIcon(doc.file_type)}
                      </div>
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold text-gray-900 dark:text-white truncate">
                          {doc.original_name}
                        </h3>
                        <div className="flex items-center gap-4 text-sm text-gray-600 dark:text-gray-400 mt-1">
                          <span className="flex items-center gap-1">
                            <Download className="w-3 h-3" />
                            {(doc.file_size / 1024).toFixed(2)} KB
                          </span>
                          <span>{doc.chunks} أجزاء</span>
                          <span className={`flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border ${getStatusBadgeClass(doc.status)}`}>
                            {getStatusIcon(doc.status)}
                            {getStatusText(doc.status)}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                      {/* Retry button - only show if FAILED */}
                      {doc.status === 'FAILED' && (
                        <button
                          onClick={() => handleRetryDoc(doc.id)}
                          className="flex items-center gap-1 px-3 py-2 text-yellow-600 bg-yellow-50 hover:bg-yellow-100 dark:bg-yellow-900/20 dark:hover:bg-yellow-900/30 rounded-lg transition-colors font-medium text-sm border border-yellow-200 dark:border-yellow-800"
                          title="إعادة المحاولة"
                        >
                          <RefreshCw className="w-4 h-4" />
                          <span>إعادة</span>
                        </button>
                      )}
                      <button
                        onClick={() => handleDeleteDoc(doc.id, doc.original_name)}
                        className="p-2 text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors"
                        disabled={doc.status === 'PROCESSING'}
                        title="حذف المستند"
                      >
                        <Trash2 className="w-5 h-5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )
          ) : (
            /* Upload Tab */
            <div>
              <div className="mb-6">
                <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
                  رفع مستندات جديدة
                </h2>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  أضف المستندات التي تريد التحدث معها
                </p>
              </div>

              <div className="bg-gradient-to-br from-blue-50 to-cyan-50 dark:from-blue-900/20 dark:to-cyan-900/20 border-2 border-blue-200 dark:border-blue-800 rounded-xl p-5 mb-6">
                <h3 className="font-bold text-blue-900 dark:text-blue-200 mb-3 flex items-center gap-2">
                  <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center">
                    <FileText className="w-4 h-4 text-white" />
                  </div>
                  معلومات مهمة
                </h3>
                <div className="space-y-2 text-sm text-blue-900 dark:text-blue-200">
                  <p className="flex items-start gap-2">
                    <span className="text-blue-600 dark:text-blue-400 font-bold">•</span>
                    <span><strong>الصيغ المدعومة:</strong> PDF, DOCX, DOC, TXT, MD, RTF, PPTX, PPT, XLSX, XLS, JSON, CSV, XML, HTML, PNG, JPG, JPEG, TIFF, BMP</span>
                  </p>
                  <p className="flex items-start gap-2">
                    <span className="text-blue-600 dark:text-blue-400 font-bold">•</span>
                    <span><strong>اللغات:</strong> يمكنك رفع ملفات بأي لغة (عربي، إنجليزي، أو مختلط)</span>
                  </p>
                  <p className="flex items-start gap-2">
                    <span className="text-blue-600 dark:text-blue-400 font-bold">•</span>
                    <span><strong>المعالجة:</strong> سيتم استخراج النص وتحليله تلقائياً باستخدام AI</span>
                  </p>
                  <p className="flex items-start gap-2">
                    <span className="text-blue-600 dark:text-blue-400 font-bold">•</span>
                    <span><strong>الحد الأقصى:</strong> 50 ميجابايت لكل ملف</span>
                  </p>
                </div>
              </div>
              
              <FileUploader kbId={id!} onUpload={handleUpload} />

              {documents.length > 0 && (
                <div className="mt-6 p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                  <p className="text-sm text-green-900 dark:text-green-200 flex items-center gap-2">
                    <CheckCircle className="w-4 h-4" />
                    <span>لديك <strong>{documents.length}</strong> مستند في هذه القاعدة المعرفية</span>
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Rebuild Collection Modal */}
      {showRebuildModal && (
        <div 
          className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4" 
          dir="rtl"
          onClick={() => setShowRebuildModal(false)}
        >
          <div 
            className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl max-w-md w-full border border-gray-200 dark:border-gray-700 overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header */}
            <div className="bg-gradient-to-r from-amber-500 to-amber-600 p-6 text-white">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center">
                  <RefreshCw className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="text-xl font-bold">إعادة بناء القاعدة المعرفية</h3>
                  <p className="text-amber-100 text-sm mt-0.5">تأكيد العملية</p>
                </div>
              </div>
            </div>

            {/* Body */}
            <div className="p-6 space-y-4">
              <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-4">
                <p className="text-sm text-amber-900 dark:text-amber-200 leading-relaxed">
                  هل أنت متأكد من إعادة بناء القاعدة المعرفية؟
                </p>
              </div>

              <div className="space-y-3 text-sm text-gray-700 dark:text-gray-300">
                <div className="flex items-start gap-2">
                  <CheckCircle className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
                  <p>سيتم إعادة معالجة جميع المستندات المكتملة</p>
                </div>
                <div className="flex items-start gap-2">
                  <CheckCircle className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
                  <p>سيتم إعادة فهرسة المحتوى في Qdrant</p>
                </div>
                <div className="flex items-start gap-2">
                  <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
                  <p className="text-amber-900 dark:text-amber-200">قد تستغرق هذه العملية بعض الوقت حسب عدد المستندات</p>
                </div>
              </div>
            </div>

            {/* Footer */}
            <div className="bg-gray-50 dark:bg-gray-900/50 px-6 py-4 flex gap-3 justify-end">
              <button
                onClick={() => setShowRebuildModal(false)}
                className="px-4 py-2 text-gray-700 dark:text-gray-300 bg-white dark:bg-gray-800 border-2 border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors font-medium"
              >
                إلغاء
              </button>
              <button
                onClick={handleRebuildCollection}
                className="px-4 py-2 bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-600 hover:to-amber-700 text-white rounded-lg font-medium shadow-lg hover:shadow-xl transition-all flex items-center gap-2"
              >
                <RefreshCw className="w-4 h-4" />
                بدء إعادة البناء
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
