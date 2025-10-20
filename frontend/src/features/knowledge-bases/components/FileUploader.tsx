import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, File, X, CheckCircle, AlertCircle } from 'lucide-react';

interface FileUploaderProps {
  kbId: string;
  onUpload: (file: File) => Promise<void>;
}

export default function FileUploader({ kbId, onUpload }: FileUploaderProps) {
  const [uploading, setUploading] = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState<Array<{ name: string; status: 'success' | 'error' }>>([]);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    setUploading(true);

    for (const file of acceptedFiles) {
      try {
        await onUpload(file);
        setUploadedFiles((prev) => [...prev, { name: file.name, status: 'success' }]);
      } catch (error) {
        setUploadedFiles((prev) => [...prev, { name: file.name, status: 'error' }]);
      }
    }

    setUploading(false);
  }, [onUpload]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      // PDF formats
      'application/pdf': ['.pdf'],
      
      // Microsoft Office formats
      'application/msword': ['.doc'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/vnd.ms-powerpoint': ['.ppt'],
      'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx'],
      'application/vnd.ms-excel': ['.xls'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      
      // Text formats
      'text/plain': ['.txt'],
      'text/markdown': ['.md'],
      'text/rtf': ['.rtf'],
      'text/csv': ['.csv'],
      'text/html': ['.html', '.htm'],
      'text/xml': ['.xml'],
      
      // Data formats
      'application/json': ['.json'],
      
      // Image formats (OCR)
      'image/png': ['.png'],
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/tiff': ['.tiff'],
      'image/bmp': ['.bmp'],
    },
    multiple: true,
    disabled: uploading,
  });

  return (
    <div className="space-y-4">
      <div
        {...getRootProps()}
        className={`
          border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-all
          ${isDragActive 
            ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20' 
            : 'border-gray-300 dark:border-gray-600 hover:border-primary-400'
          }
          ${uploading ? 'opacity-50 cursor-not-allowed' : ''}
        `}
      >
        <input {...getInputProps()} />
        <Upload className="w-16 h-16 mx-auto mb-4 text-gray-400" />
        {isDragActive ? (
          <p className="text-lg text-primary-600 dark:text-primary-400 font-semibold">
            ✨ أفلت الملفات هنا...
          </p>
        ) : (
          <div>
            <p className="text-lg text-gray-700 dark:text-gray-300 mb-2 font-semibold">
              📁 اسحب وأفلت الملفات هنا
            </p>
            <p className="text-sm text-gray-500 dark:text-gray-400 mb-3">
              أو انقر للاختيار من جهازك
            </p>
            <div className="bg-gray-100 dark:bg-gray-700 rounded-lg p-3 inline-block">
              <p className="text-xs text-gray-600 dark:text-gray-400 font-medium">
                ✅ الصيغ المدعومة: PDF • DOCX • DOC • TXT • MD • CSV • XLSX
              </p>
              <p className="text-xs text-gray-600 dark:text-gray-400 mt-1">
                📦 الحد الأقصى: 50 ميجابايت لكل ملف
              </p>
            </div>
          </div>
        )}
      </div>

      {uploadedFiles.length > 0 && (
        <div className="space-y-2">
          {uploadedFiles.map((file, index) => (
            <div
              key={index}
              className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700 rounded-lg"
            >
              <div className="flex items-center gap-3">
                <File className="w-5 h-5 text-gray-600 dark:text-gray-400" />
                <span className="text-sm text-gray-900 dark:text-white">{file.name}</span>
              </div>
              {file.status === 'success' ? (
                <CheckCircle className="w-5 h-5 text-green-600" />
              ) : (
                <AlertCircle className="w-5 h-5 text-red-600" />
              )}
            </div>
          ))}
        </div>
      )}

      {uploading && (
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
          <p className="text-sm text-gray-600 dark:text-gray-400 mt-2">
            جاري رفع ومعالجة الملفات...
          </p>
        </div>
      )}
    </div>
  );
}

