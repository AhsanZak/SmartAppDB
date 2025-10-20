import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useKBStore } from '../store/kbStore';
import CreateKBModal from '../components/CreateKBModal';
import { Database, FileText, Plus, Trash2, Eye, MessageSquare, Edit2, Calendar, Languages, AlertTriangle } from 'lucide-react';
import toast from 'react-hot-toast';

export default function KnowledgeBasesPage() {
  const navigate = useNavigate();
  const { knowledgeBases, loadKnowledgeBases, createKB, updateKB, deleteKB, isLoading } = useKBStore();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [editingKB, setEditingKB] = useState<any>(null);

  useEffect(() => {
    loadKnowledgeBases();
  }, []);

  const handleCreate = async (data: any) => {
    await createKB(data);
    loadKnowledgeBases();
  };

  const [deleteConfirmModal, setDeleteConfirmModal] = useState<{show: boolean; id: string; name: string}>({
    show: false,
    id: '',
    name: '',
  });

  const handleDelete = async (id: string, name: string) => {
    setDeleteConfirmModal({ show: true, id, name });
  };

  const confirmDelete = async () => {
    await deleteKB(deleteConfirmModal.id);
    setDeleteConfirmModal({ show: false, id: '', name: '' });
  };

  const handleEdit = (kb: any) => {
    setEditingKB(kb);
    setIsEditModalOpen(true);
  };

  const handleUpdate = async (data: any) => {
    try {
      await updateKB(editingKB.id, data);
      setIsEditModalOpen(false);
      setEditingKB(null);
    } catch (error) {
      // Error handled in store
    }
  };

  return (
    <div className="space-y-6 pr-4" dir="rtl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-700 dark:from-white dark:to-gray-300 bg-clip-text text-transparent">
            القواعد المعرفية
          </h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">
            أنشئ وأدِر قواعد المعرفة الخاصة بك
          </p>
        </div>
        <button 
          onClick={() => setIsModalOpen(true)} 
          className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-primary-600 to-primary-700 hover:from-primary-700 hover:to-primary-800 text-white font-semibold rounded-lg shadow-md hover:shadow-lg transform hover:scale-[1.02] transition-all text-sm"
        >
          <Plus className="w-4 h-4" />
          <span>إنشاء قاعدة جديدة</span>
        </button>
      </div>

      {isLoading ? (
        <div className="flex justify-center items-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600" />
        </div>
      ) : knowledgeBases.length === 0 ? (
        <div className="card p-12 text-center border-2 border-dashed border-gray-300 dark:border-gray-600">
          <div className="relative mb-6">
            <div className="absolute inset-0 blur-3xl bg-gradient-to-r from-primary-400 to-blue-400 opacity-20 rounded-full"></div>
            <div className="relative inline-block">
              <Database className="w-24 h-24 text-gray-300 dark:text-gray-600" />
              <div className="absolute -top-2 -right-2 w-8 h-8 bg-gradient-to-br from-primary-500 to-blue-600 rounded-full flex items-center justify-center shadow-lg">
                <Plus className="w-5 h-5 text-white" />
              </div>
            </div>
          </div>
          
          <h3 className="text-2xl font-bold text-gray-900 dark:text-white mb-3">
            لا توجد قواعد معرفية
          </h3>
          <p className="text-gray-600 dark:text-gray-400 mb-8 max-w-md mx-auto">
            القاعدة المعرفية هي مجموعة من المستندات التي يمكنك التحدث معها باستخدام الذكاء الاصطناعي
          </p>
          
          <div className="bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-800 dark:to-gray-700 rounded-2xl p-6 mb-8 max-w-md mx-auto text-right border border-gray-200 dark:border-gray-600">
            <h4 className="font-bold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-primary-500 to-blue-600 flex items-center justify-center text-white text-sm">
                ℹ️
              </div>
              كيفية الاستخدام:
            </h4>
            <div className="space-y-3">
              <div className="flex items-start gap-3 p-3 bg-white dark:bg-gray-900 rounded-xl">
                <div className="w-6 h-6 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center text-primary-600 dark:text-primary-400 font-bold text-sm flex-shrink-0">
                  1
                </div>
                <p className="text-sm text-gray-700 dark:text-gray-300 font-medium">أنشئ قاعدة معرفية جديدة</p>
              </div>
              <div className="flex items-start gap-3 p-3 bg-white dark:bg-gray-900 rounded-xl">
                <div className="w-6 h-6 rounded-full bg-blue-100 dark:bg-blue-900 flex items-center justify-center text-blue-600 dark:text-blue-400 font-bold text-sm flex-shrink-0">
                  2
                </div>
                <p className="text-sm text-gray-700 dark:text-gray-300 font-medium">ارفع مستنداتك (PDF, DOCX, TXT...)</p>
              </div>
              <div className="flex items-start gap-3 p-3 bg-white dark:bg-gray-900 rounded-xl">
                <div className="w-6 h-6 rounded-full bg-green-100 dark:bg-green-900 flex items-center justify-center text-green-600 dark:text-green-400 font-bold text-sm flex-shrink-0">
                  3
                </div>
                <p className="text-sm text-gray-700 dark:text-gray-300 font-medium">ابدأ المحادثة واسأل أي سؤال!</p>
              </div>
            </div>
          </div>
          
          <button 
            onClick={() => setIsModalOpen(true)} 
            className="inline-flex items-center gap-2 px-8 py-4 bg-gradient-to-r from-primary-600 via-primary-700 to-blue-600 hover:from-primary-700 hover:via-primary-800 hover:to-blue-700 text-white font-bold rounded-xl shadow-xl hover:shadow-2xl transform hover:scale-105 transition-all"
          >
            <Plus className="w-5 h-5" />
            <span>إنشاء أول قاعدة معرفية</span>
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {knowledgeBases.map((kb) => (
            <div 
              key={kb.id} 
              className="group relative bg-white dark:bg-gray-800 rounded-xl border-2 border-gray-200 dark:border-gray-700 hover:border-primary-300 dark:hover:border-primary-700 transition-all duration-300 overflow-hidden shadow-md hover:shadow-xl transform hover:-translate-y-1"
            >
              {/* Gradient Top Bar */}
              <div className="h-1 bg-gradient-to-r from-primary-500 via-blue-500 to-cyan-500"></div>
              
              <div className="p-3">
                {/* Header */}
                <div className="flex items-start gap-2 mb-2">
                  <div className="relative">
                    <div className="absolute inset-0 bg-gradient-to-br from-primary-400 to-blue-400 rounded-lg blur-md opacity-30 group-hover:opacity-50 transition-opacity"></div>
                    <div className="relative p-1.5 bg-gradient-to-br from-primary-500 to-blue-600 rounded-lg shadow-lg">
                      <Database className="w-4 h-4 text-white" />
                    </div>
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-bold text-gray-900 dark:text-white mb-0.5 truncate">
                      {kb.name}
                    </h3>
                    <div className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-gray-400">
                      <Calendar className="w-3 h-3" />
                      <span>{new Date(kb.created_at).toLocaleDateString('ar-SA')}</span>
                    </div>
                  </div>
                </div>

                {/* Description */}
                {kb.description ? (
                  <p className="text-xs text-gray-600 dark:text-gray-400 mb-2 line-clamp-2 min-h-[28px]">
                    {kb.description}
                  </p>
                ) : (
                  <div className="mb-2 min-h-[28px]"></div>
                )}

                {/* Stats */}
                <div className="flex items-center gap-1.5 mb-2.5 pb-2.5 border-b border-gray-100 dark:border-gray-700">
                  <div className="flex items-center gap-1 px-2 py-0.5 bg-blue-50 dark:bg-blue-900/20 rounded">
                    <FileText className="w-3 h-3 text-blue-600 dark:text-blue-400" />
                    <span className="text-xs font-semibold text-blue-700 dark:text-blue-300">
                      {kb.document_count || 0}
                    </span>
                    <span className="text-xs text-blue-600 dark:text-blue-400">مستند</span>
                  </div>
                  <div className="flex items-center gap-1 px-2 py-0.5 bg-cyan-50 dark:bg-cyan-900/20 rounded">
                    <Languages className="w-3 h-3 text-cyan-600 dark:text-cyan-400" />
                    <span className="text-xs font-medium text-cyan-700 dark:text-cyan-300">
                      {kb.language === 'ar' ? 'عربي' : kb.language === 'en' ? 'English' : 'Both'}
                    </span>
                  </div>
                </div>

                {/* Action Buttons - All in one row (Standard Design) */}
                <div className="grid grid-cols-4 gap-1.5">
                  <button
                    onClick={() => navigate(`/knowledge-bases/${kb.id}/chat`)}
                    className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-gradient-to-r from-green-500 to-emerald-600 hover:from-green-600 hover:to-emerald-700 text-white font-medium rounded-md shadow-sm hover:shadow-md transform hover:scale-[1.02] transition-all text-xs"
                    title="بدء محادثة"
                  >
                    <MessageSquare className="w-3 h-3" />
                    <span>محادثة</span>
                  </button>
                  <button
                    onClick={() => navigate(`/knowledge-bases/${kb.id}`)}
                    className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-gradient-to-r from-sky-500 to-blue-500 hover:from-sky-600 hover:to-blue-600 text-white font-medium rounded-md shadow-sm hover:shadow-md transform hover:scale-[1.02] transition-all text-xs"
                    title="عرض التفاصيل"
                  >
                    <Eye className="w-3 h-3" />
                    <span>عرض</span>
                  </button>
                  <button
                    onClick={() => handleEdit(kb)}
                    className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-gradient-to-r from-amber-500 to-yellow-600 hover:from-amber-600 hover:to-yellow-700 text-white font-medium rounded-md shadow-sm hover:shadow-md transform hover:scale-[1.02] transition-all text-xs"
                    title="تعديل القاعدة"
                  >
                    <Edit2 className="w-3 h-3" />
                    <span>تعديل</span>
                  </button>
                  <button
                    onClick={() => handleDelete(kb.id, kb.name)}
                    className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white font-medium rounded-md shadow-sm hover:shadow-md transform hover:scale-[1.02] transition-all text-xs"
                    title="حذف القاعدة"
                  >
                    <Trash2 className="w-3 h-3" />
                    <span>حذف</span>
                  </button>
                </div>
              </div>

              {/* Hover Effect Overlay */}
              <div className="absolute inset-0 bg-gradient-to-br from-primary-500/0 to-blue-500/0 group-hover:from-primary-500/5 group-hover:to-blue-500/5 pointer-events-none transition-all duration-300"></div>
            </div>
          ))}
        </div>
      )}

      <CreateKBModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onCreate={handleCreate}
      />

      {/* Edit Modal */}
      {isEditModalOpen && editingKB && (
        <CreateKBModal
          isOpen={isEditModalOpen}
          onClose={() => setIsEditModalOpen(false)}
          onCreate={handleUpdate}
          initialData={editingKB}
          isEdit={true}
        />
      )}

      {/* Delete Confirmation Modal */}
      {deleteConfirmModal.show && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50" dir="rtl">
          <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl max-w-md w-full mx-4 overflow-hidden">
            {/* Warning Header */}
            <div className="bg-gradient-to-r from-red-500 to-red-600 p-6 text-white">
              <div className="flex items-center gap-3 mb-2">
                <div className="w-12 h-12 rounded-full bg-white/20 flex items-center justify-center">
                  <AlertTriangle className="w-6 h-6" />
                </div>
                <h3 className="text-xl font-bold">تحذير: عملية حذف دائمة</h3>
              </div>
            </div>

            {/* Content */}
            <div className="p-6">
              <p className="text-gray-900 dark:text-white font-semibold mb-4">
                هل أنت متأكد من حذف القاعدة المعرفية:
              </p>
              <div className="bg-gray-100 dark:bg-gray-700 rounded-lg p-4 mb-6">
                <p className="font-bold text-gray-900 dark:text-white text-center text-lg">
                  "{deleteConfirmModal.name}"
                </p>
              </div>

              {/* Warning List */}
              <div className="bg-red-50 dark:bg-red-900/20 border-2 border-red-200 dark:border-red-800 rounded-xl p-4 mb-6">
                <p className="font-bold text-red-900 dark:text-red-200 mb-3 flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5" />
                  سيتم حذف كل ما يلي بشكل دائم:
                </p>
                <ul className="space-y-2 text-sm text-red-800 dark:text-red-300">
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 bg-red-600 rounded-full"></span>
                    جميع المستندات المرفوعة
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 bg-red-600 rounded-full"></span>
                    جميع المحادثات والرسائل
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 bg-red-600 rounded-full"></span>
                    البيانات المتجهة (Vectors)
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 bg-red-600 rounded-full"></span>
                    جميع الإحصائيات المرتبطة
                  </li>
                </ul>
                <p className="mt-4 font-bold text-red-900 dark:text-red-200 text-center">
                  ⚠️ هذه العملية لا يمكن التراجع عنها!
                </p>
              </div>

              {/* Buttons */}
              <div className="flex gap-3">
                <button
                  onClick={() => setDeleteConfirmModal({ show: false, id: '', name: '' })}
                  className="flex-1 px-4 py-3 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white font-semibold rounded-xl transition-all border-2 border-gray-300 dark:border-gray-600"
                >
                  إلغاء
                </button>
                <button
                  onClick={confirmDelete}
                  className="flex-1 px-4 py-3 bg-gradient-to-r from-red-600 to-red-700 hover:from-red-700 hover:to-red-800 text-white font-bold rounded-xl shadow-lg hover:shadow-xl transition-all"
                >
                  نعم، احذف نهائياً
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

