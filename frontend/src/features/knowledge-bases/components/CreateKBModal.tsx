import { useState, useEffect } from 'react';
import { X } from 'lucide-react';

interface CreateKBModalProps {
  isOpen: boolean;
  onClose: () => void;
  onCreate: (data: any) => Promise<void>;
  initialData?: any;
  isEdit?: boolean;
}

export default function CreateKBModal({ isOpen, onClose, onCreate, initialData, isEdit = false }: CreateKBModalProps) {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    language: 'ar',
  });
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (initialData) {
      setFormData({
        name: initialData.name || '',
        description: initialData.description || '',
        language: initialData.language || 'ar',
      });
    } else {
      setFormData({ name: '', description: '', language: 'ar' });
    }
  }, [initialData, isOpen]);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    try {
      await onCreate(formData);
      onClose();
      setFormData({ name: '', description: '', language: 'ar' });
    } catch (error) {
      // Error handled in parent
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50" dir="rtl">
      <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl max-w-md w-full mx-4">
        <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700">
          <div>
            <h3 className="text-xl font-bold text-gray-900 dark:text-white">
              {isEdit ? 'تعديل القاعدة المعرفية' : 'إنشاء قاعدة معرفية جديدة'}
            </h3>
            <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
              {isEdit ? 'تحديث المعلومات الأساسية' : 'الخطوة 1 من 2: المعلومات الأساسية'}
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              الاسم *
            </label>
            <input
              type="text"
              required
              minLength={3}
              className="input"
              placeholder="مثال: قاعدة معرفية للشركة"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              الوصف
            </label>
            <textarea
              className="input"
              rows={3}
              placeholder="وصف مختصر للقاعدة المعرفية..."
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              لغة المحادثة مع الـ AI
            </label>
            <select
              className="input"
              value={formData.language}
              onChange={(e) => setFormData({ ...formData, language: e.target.value })}
            >
              <option value="ar">العربية (الـ AI سيجيب بالعربية)</option>
              <option value="en">English (AI will respond in English)</option>
              <option value="both">تلقائي (AI يجيب بنفس لغة السؤال)</option>
            </select>
            <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
              💡 يمكنك رفع ملفات بأي لغة - هذا الخيار فقط للمحادثة
            </p>
          </div>

          {!isEdit && (
            <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4 mb-4">
              <p className="text-sm text-blue-900 dark:text-blue-200">
                📌 <strong>الخطوة التالية:</strong> بعد إنشاء القاعدة، ستتمكن من رفع المستندات (PDF, DOCX, TXT, إلخ)
              </p>
            </div>
          )}

          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="btn btn-secondary flex-1 border-2 border-gray-300 dark:border-gray-600"
              disabled={isLoading}
            >
              إلغاء
            </button>
            <button
              type="submit"
              className="btn btn-primary flex-1"
              disabled={isLoading}
            >
              {isLoading 
                ? (isEdit ? 'جاري التحديث...' : 'جاري الإنشاء...') 
                : (isEdit ? 'تحديث' : 'إنشاء ← ثم رفع الملفات')
              }
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

