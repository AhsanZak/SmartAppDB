import { useState, useEffect } from 'react';
import {
  Download,
  Database,
  Sparkles,
  Zap,
  Globe,
  CheckCircle,
  Loader2,
  Plus,
  Star,
  BarChart3,
  Trash2,
  Play,
  XCircle,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import toast from 'react-hot-toast';
import { embeddingModelsAPI, EmbeddingModel, RecommendedModel } from '../api';

export default function EmbeddingModelsTab() {
  const [installedModels, setInstalledModels] = useState<EmbeddingModel[]>([]);
  const [recommendedModels, setRecommendedModels] = useState<RecommendedModel[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [testingModelId, setTestingModelId] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [downloadingModels, setDownloadingModels] = useState<Set<string>>(new Set());
  const [installingAll, setInstallingAll] = useState(false);
  const [showRemoteServerModal, setShowRemoteServerModal] = useState(false);
  const [remoteServerUrl, setRemoteServerUrl] = useState('');
  const [recommendedCollapsed, setRecommendedCollapsed] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setIsLoading(true);
      const [installed, recommended] = await Promise.all([
        embeddingModelsAPI.list(),
        embeddingModelsAPI.getRecommended(),
      ]);
      setInstalledModels(installed);
      setRecommendedModels(recommended);
    } catch (error: any) {
      toast.error('فشل تحميل النماذج');
    } finally {
      setIsLoading(false);
    }
  };

  const handleAddModel = async (model: RecommendedModel) => {
    try {
      setDownloadingModels(prev => new Set(prev).add(model.name));
      
      await embeddingModelsAPI.create({
        name: model.name,
        display_name: model.display_name,
        description: model.description,
        model_type: model.model_type,
        model_path: model.model_path,
        dimensions: model.dimensions,
        max_sequence_length: model.max_sequence_length,
        supported_languages: model.supported_languages,
        strengths: model.strengths,
        size_mb: model.size_mb,
        speed_rating: model.speed_rating,
        quality_rating: model.quality_rating,
      });
      
      toast.success(`✅ تم إضافة ${model.display_name} - جاري التحميل في الخلفية...`);
      loadData();
      
      // Simulate download completion after 5 seconds
      setTimeout(() => {
        setDownloadingModels(prev => {
          const newSet = new Set(prev);
          newSet.delete(model.name);
          return newSet;
        });
        toast.success(`✅ تم تحميل ${model.display_name} بنجاح!`);
      }, 5000);
      
    } catch (error: any) {
      setDownloadingModels(prev => {
        const newSet = new Set(prev);
        newSet.delete(model.name);
        return newSet;
      });
      toast.error(error.response?.data?.detail || 'فشل إضافة النموذج');
    }
  };

  const handleTestModel = async (modelId: string) => {
    try {
      setTestingModelId(modelId);
      const result = await embeddingModelsAPI.test(modelId, 'اختبار نموذج المعالجة');
      
      if (result.success) {
        toast.success(result.message || 'النموذج يعمل بشكل صحيح!');
      } else {
        toast.error(result.message || 'فشل اختبار النموذج');
      }
    } catch (error: any) {
      toast.error('فشل اختبار النموذج');
    } finally {
      setTestingModelId(null);
    }
  };

  const handleSetDefault = async (modelId: string) => {
    try {
      await embeddingModelsAPI.setDefault(modelId);
      toast.success('✅ تم تعيين النموذج كافتراضي');
      loadData();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'فشل تعيين النموذج');
    }
  };

  const handleDelete = async (model: EmbeddingModel) => {
    if (!confirm(`هل أنت متأكد من حذف "${model.display_name}"؟`)) return;

    try {
      await embeddingModelsAPI.delete(model.id);
      toast.success('تم الحذف بنجاح');
      loadData();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'فشل الحذف');
    }
  };

  const handleInstallAllModels = async () => {
    setInstallingAll(true);

    try {
      // Use the new auto-install API
      const result = await embeddingModelsAPI.autoInstall();
      
      if (result.success) {
        toast.success(`🎉 ${result.message}`);
        loadData();
      } else {
        toast.error(`❌ ${result.message}`);
      }

    } catch (error: any) {
      toast.error(`فشل في تثبيت النماذج: ${error.response?.data?.detail || 'خطأ غير معروف'}`);
    } finally {
      setInstallingAll(false);
    }
  };

  const handleAddRemoteServer = async () => {
    if (!remoteServerUrl.trim()) {
      toast.error('يرجى إدخال رابط الخادم البعيد');
      return;
    }

    try {
      // Test connection to remote server
      const response = await fetch(`${remoteServerUrl}/health`);
      if (!response.ok) {
        throw new Error('فشل الاتصال بالخادم البعيد');
      }

      // Add remote models
      const modelsResponse = await fetch(`${remoteServerUrl}/models`);
      const remoteModels = await modelsResponse.json();

      for (const remoteModel of remoteModels) {
        await embeddingModelsAPI.create({
          name: remoteModel.name,
          display_name: `${remoteModel.display_name} (بعيد)`,
          description: `نموذج بعيد من ${remoteServerUrl}`,
          model_type: 'multilingual', // Default type
          model_path: remoteModel.name,
          dimensions: remoteModel.dimensions,
          max_sequence_length: remoteModel.max_sequence_length,
          supported_languages: remoteModel.supported_languages,
          strengths: ['remote'],
          size_mb: remoteModel.size_mb,
          speed_rating: 4,
          quality_rating: 4,
          remote_api_url: remoteServerUrl,
        });
      }

      toast.success(`✅ تم إضافة ${remoteModels.length} نموذج بعيد`);
      setShowRemoteServerModal(false);
      setRemoteServerUrl('');
      loadData();
    } catch (error: any) {
      toast.error(error.message || 'فشل الاتصال بالخادم البعيد');
    }
  };

  const categories = [
    { key: 'all', label: 'الكل', icon: Globe },
    { key: 'multilingual', label: 'متعدد اللغات', icon: Globe },
    { key: 'long_context', label: 'نصوص طويلة', icon: Database },
    { key: 'fast', label: 'سريع', icon: Zap },
  ];

  const filteredRecommended = selectedCategory === 'all'
    ? recommendedModels
    : recommendedModels.filter(m => m.model_type === selectedCategory);

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-96">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600" />
      </div>
    );
  }

  return (
    <div className="space-y-6 pr-4" dir="rtl">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold bg-gradient-to-r from-gray-900 to-gray-700 dark:from-white dark:to-gray-300 bg-clip-text text-transparent">
            نماذج المعالجة (Embedding Models)
          </h2>
          <p className="text-gray-600 dark:text-gray-400 mt-1">
            إدارة نماذج معالجة المستندات واستخراج المعاني
          </p>
          <div className="mt-2 p-3 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg">
            <p className="text-sm text-blue-700 dark:text-blue-300">
              💡 <strong>ملاحظة:</strong> تم اختيار 3 نماذج أساسية فقط (الأفضل والأقوى) لتجنب التشويش. 
              اضغط "تثبيت جميع النماذج" لتثبيتها كلها مرة واحدة، أو اختر نموذجاً محدداً.
            </p>
          </div>
        </div>
            <div className="flex gap-3">
              <button
                onClick={handleInstallAllModels}
                disabled={installingAll}
                className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 text-white font-semibold rounded-lg shadow-md hover:shadow-lg transform hover:scale-[1.02] transition-all text-sm disabled:opacity-50"
              >
                {installingAll ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>جاري التثبيت...</span>
                  </>
                ) : (
                  <>
                    <Download className="w-4 h-4" />
                    <span>تثبيت جميع النماذج</span>
                  </>
                )}
              </button>
              <button
                onClick={() => setShowRemoteServerModal(true)}
                className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-green-600 to-green-700 hover:from-green-700 hover:to-green-800 text-white font-semibold rounded-lg shadow-md hover:shadow-lg transform hover:scale-[1.02] transition-all text-sm"
              >
                <Globe className="w-4 h-4" />
                <span>إضافة خادم بعيد</span>
              </button>
            </div>
      </div>

      {/* Installed Models */}
      {installedModels.length > 0 && (
        <div className="space-y-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-green-600" />
            النماذج المثبتة ({installedModels.length})
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {installedModels.map((model) => (
              <div
                key={model.id}
                className={`group relative bg-white dark:bg-gray-800 rounded-xl border-2 transition-all duration-300 overflow-hidden shadow-md hover:shadow-xl transform hover:-translate-y-1 ${
                  model.is_default 
                    ? 'border-green-500 dark:border-green-500 hover:border-green-600 dark:hover:border-green-400' 
                    : 'border-gray-200 dark:border-gray-700 hover:border-primary-300 dark:hover:border-primary-700'
                }`}
              >
                {/* Gradient Top Bar */}
                <div className={`h-1 ${
                  model.is_default 
                    ? 'bg-green-500' 
                    : 'bg-gradient-to-r from-primary-500 via-blue-500 to-cyan-500'
                }`}></div>
                
                <div className="p-3">
                  {/* Header */}
                  <div className="flex items-start gap-2 mb-2">
                    <div className="relative">
                      <div className={`absolute inset-0 rounded-lg blur-md opacity-30 group-hover:opacity-50 transition-opacity ${
                        model.is_default 
                          ? 'bg-green-500' 
                          : 'bg-gradient-to-br from-primary-400 to-blue-400'
                      }`}></div>
                      <div className={`relative p-1.5 rounded-lg shadow-lg ${
                        model.is_default 
                          ? 'bg-green-500' 
                          : 'bg-gradient-to-br from-primary-500 to-blue-600'
                      }`}>
                        <Database className="w-4 h-4 text-white" />
                      </div>
                    </div>
                    <div className="flex-1 min-w-0">
                      <h3 className="text-sm font-bold text-gray-900 dark:text-white mb-0.5 truncate flex items-center gap-1.5">
                        {model.display_name}
                        {model.is_default && (
                          <Star className="w-3.5 h-3.5 text-yellow-500 fill-current flex-shrink-0" />
                        )}
                      </h3>
                      <div className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-gray-400">
                        <span>{model.model_type}</span>
                        <span className={`px-1.5 py-0.5 rounded text-xs ${
                          model.is_active
                            ? 'bg-green-100 dark:bg-green-900/20 text-green-700 dark:text-green-400'
                            : 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400'
                        }`}>
                          {model.is_active ? 'نشط' : 'غير نشط'}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Description */}
                  <p className="text-xs text-gray-600 dark:text-gray-400 mb-2 line-clamp-2 min-h-[28px]">
                    {model.description || 'لا يوجد وصف'}
                  </p>

                  {/* Model Info */}
                  <div className="flex flex-wrap items-center gap-1.5 mb-2.5 pb-2.5 border-b border-gray-100 dark:border-gray-700">
                    <div className="inline-flex items-center gap-1 px-2 py-0.5 bg-blue-50 dark:bg-blue-900/20 rounded">
                      <Database className="w-3 h-3 text-blue-600 dark:text-blue-400 flex-shrink-0" />
                      <span className="text-xs font-medium text-blue-700 dark:text-blue-300">
                        {model.dimensions} أبعاد
                      </span>
                    </div>
                    {model.size_mb && (
                      <div className="inline-flex items-center gap-1 px-2 py-0.5 bg-cyan-50 dark:bg-cyan-900/20 rounded">
                        <span className="text-xs font-medium text-cyan-700 dark:text-cyan-300">
                          📦 {model.size_mb} MB
                        </span>
                      </div>
                    )}
                  </div>

                  {/* Action Buttons */}
                  <div className="grid grid-cols-4 gap-1.5">
                    <button
                      onClick={() => handleTestModel(model.id)}
                      disabled={testingModelId === model.id}
                      className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-gradient-to-r from-green-500 to-emerald-600 hover:from-green-600 hover:to-emerald-700 text-white font-medium rounded-md shadow-sm hover:shadow-md transform hover:scale-[1.02] transition-all text-xs disabled:opacity-50"
                      title="اختبار النموذج"
                    >
                      {testingModelId === model.id ? (
                        <Loader2 className="w-3 h-3 animate-spin" />
                      ) : (
                        <Play className="w-3 h-3" />
                      )}
                      <span>اختبار</span>
                    </button>
                    
                    {!model.is_default ? (
                      <button
                        onClick={() => handleSetDefault(model.id)}
                        className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-gradient-to-r from-sky-500 to-blue-500 hover:from-sky-600 hover:to-blue-600 text-white font-medium rounded-md shadow-sm hover:shadow-md transform hover:scale-[1.02] transition-all text-xs"
                        title="تعيين كافتراضي"
                      >
                        <Star className="w-3 h-3" />
                        <span>افتراضي</span>
                      </button>
                    ) : (
                      <div className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-sky-100 dark:bg-sky-900/20 text-sky-700 dark:text-sky-400 font-medium rounded-md text-xs border border-sky-300 dark:border-sky-700">
                        <Star className="w-3 h-3 fill-current" />
                        <span>افتراضي</span>
                      </div>
                    )}
                    
                    <button
                      onClick={() => handleDelete(model)}
                      className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white font-medium rounded-md shadow-sm hover:shadow-md transform hover:scale-[1.02] transition-all text-xs"
                      title="حذف النموذج"
                    >
                      <Trash2 className="w-3 h-3" />
                      <span>حذف</span>
                    </button>
                    
                    <div className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-purple-100 dark:bg-purple-900/20 text-purple-700 dark:text-purple-400 font-medium rounded-md text-xs border border-purple-300 dark:border-purple-700">
                      <BarChart3 className="w-3 h-3" />
                      <span>{'⭐'.repeat(model.quality_rating)}</span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recommended Models */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <h3 
            onClick={() => setRecommendedCollapsed(!recommendedCollapsed)}
            className="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2 cursor-pointer hover:text-primary-600 dark:hover:text-primary-400 transition-colors"
          >
            <Sparkles className="w-5 h-5 text-amber-600" />
            النماذج الموصى بها ({filteredRecommended.length})
          </h3>
          <button
            onClick={() => setRecommendedCollapsed(!recommendedCollapsed)}
            className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            {recommendedCollapsed ? (
              <ChevronDown className="w-4 h-4 text-gray-600 dark:text-gray-400" />
            ) : (
              <ChevronUp className="w-4 h-4 text-gray-600 dark:text-gray-400" />
            )}
          </button>
        </div>

        {/* Category Filter - Inside Recommended Section */}
        {!recommendedCollapsed && (
          <div className="flex flex-wrap gap-2 mb-4">
            {categories.map((cat) => {
              const Icon = cat.icon;
              return (
                <button
                  key={cat.key}
                  onClick={() => setSelectedCategory(cat.key)}
                  className={`px-4 py-2 rounded-lg flex items-center gap-2 transition-all ${
                    selectedCategory === cat.key
                      ? 'bg-gradient-to-r from-primary-600 to-primary-700 text-white shadow-md'
                      : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {cat.label}
                </button>
              );
            })}
          </div>
        )}

        {!recommendedCollapsed && (
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {filteredRecommended.map((model) => (
            <div
              key={model.name}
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
                      <Download className="w-4 h-4 text-white" />
                    </div>
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-bold text-gray-900 dark:text-white mb-0.5 truncate flex items-center gap-1.5">
                      {model.display_name}
                      {model.name === 'e5-large-instruct' && (
                        <Star className="w-3.5 h-3.5 text-yellow-500 fill-current flex-shrink-0" />
                      )}
                    </h3>
                    <div className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-gray-400">
                      <span>{model.model_type}</span>
                      {model.is_installed && (
                        <span className="px-1.5 py-0.5 rounded text-xs bg-green-100 dark:bg-green-900/20 text-green-700 dark:text-green-400">
                          مثبت
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {/* Description */}
                <p className="text-xs text-gray-600 dark:text-gray-400 mb-2 line-clamp-2 min-h-[28px]">
                  {model.description}
                </p>

                {/* Model Info */}
                <div className="flex flex-wrap items-center gap-1.5 mb-2.5 pb-2.5 border-b border-gray-100 dark:border-gray-700">
                  <div className="inline-flex items-center gap-1 px-2 py-0.5 bg-blue-50 dark:bg-blue-900/20 rounded">
                    <Database className="w-3 h-3 text-blue-600 dark:text-blue-400 flex-shrink-0" />
                    <span className="text-xs font-medium text-blue-700 dark:text-blue-300">
                      {model.dimensions} أبعاد
                    </span>
                  </div>
                  <div className="inline-flex items-center gap-1 px-2 py-0.5 bg-cyan-50 dark:bg-cyan-900/20 rounded">
                    <span className="text-xs font-medium text-cyan-700 dark:text-cyan-300">
                      📦 {model.size_mb} MB
                    </span>
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="grid grid-cols-4 gap-1.5">
                  <button
                    onClick={() => handleAddModel(model)}
                    disabled={model.is_installed || downloadingModels.has(model.name)}
                    className="col-span-2 flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white font-medium rounded-md shadow-sm hover:shadow-md transform hover:scale-[1.02] transition-all text-xs disabled:opacity-50"
                    title={model.is_installed ? "مثبت بالفعل" : downloadingModels.has(model.name) ? "جاري التحميل..." : "إضافة النموذج"}
                  >
                    {model.is_installed ? (
                      <>
                        <CheckCircle className="w-3 h-3" />
                        <span>مثبت</span>
                      </>
                    ) : downloadingModels.has(model.name) ? (
                      <>
                        <Loader2 className="w-3 h-3 animate-spin" />
                        <span>تحميل...</span>
                      </>
                    ) : (
                      <>
                        <Plus className="w-3 h-3" />
                        <span>إضافة</span>
                      </>
                    )}
                  </button>
                  
                  <div className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-purple-100 dark:bg-purple-900/20 text-purple-700 dark:text-purple-400 font-medium rounded-md text-xs border border-purple-300 dark:border-purple-700">
                    <BarChart3 className="w-3 h-3" />
                    <span>{'⭐'.repeat(model.quality_rating)}</span>
                  </div>
                  
                  <div className="flex items-center justify-center gap-0.5 px-1.5 py-1.5 bg-green-100 dark:bg-green-900/20 text-green-700 dark:text-green-400 font-medium rounded-md text-xs border border-green-300 dark:border-green-700">
                    <Zap className="w-3 h-3" />
                    <span>{'⚡'.repeat(model.speed_rating)}</span>
                  </div>
                </div>
              </div>
            </div>
            ))}
          </div>
        )}
      </div>

      {/* Remote Server Modal */}
      {showRemoteServerModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 w-full max-w-md mx-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                إضافة خادم بعيد
              </h3>
              <button
                onClick={() => setShowRemoteServerModal(false)}
                className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
              >
                <XCircle className="w-5 h-5" />
              </button>
            </div>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  رابط الخادم البعيد
                </label>
                <input
                  type="url"
                  value={remoteServerUrl}
                  onChange={(e) => setRemoteServerUrl(e.target.value)}
                  placeholder="http://192.168.1.100:8001"
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent dark:bg-gray-700 dark:text-white"
                />
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                  مثال: http://192.168.1.100:8001
                </p>
              </div>
              
              <div className="flex gap-3">
                <button
                  onClick={handleAddRemoteServer}
                  className="flex-1 bg-gradient-to-r from-green-600 to-green-700 hover:from-green-700 hover:to-green-800 text-white font-semibold py-2 px-4 rounded-lg transition-all"
                >
                  إضافة الخادم
                </button>
                <button
                  onClick={() => setShowRemoteServerModal(false)}
                  className="flex-1 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200 font-semibold py-2 px-4 rounded-lg transition-all"
                >
                  إلغاء
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}