export const formatBytes = (bytes: number): string => {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
};

export const formatDate = (date: string | Date): string => {
  return new Date(date).toLocaleDateString('ar-SA', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
};

export const getFileIcon = (fileType: string) => {
  const type = fileType.toLowerCase();
  
  if (type.includes('pdf')) return '📄';
  if (type.includes('doc') || type.includes('word')) return '📝';
  if (type.includes('xls') || type.includes('excel') || type.includes('sheet')) return '📊';
  if (type.includes('ppt') || type.includes('presentation')) return '📽️';
  if (type.includes('txt') || type.includes('text')) return '📃';
  if (type.includes('csv')) return '📈';
  if (type.includes('md') || type.includes('markdown')) return '📋';
  if (type.includes('json')) return '📦';
  if (type.includes('xml')) return '📰';
  if (type.includes('image') || type.includes('jpg') || type.includes('png')) return '🖼️';
  
  return '📄';
};

export const getFileColor = (fileType: string) => {
  const type = fileType.toLowerCase();
  
  if (type.includes('pdf')) return 'from-red-500 to-red-600';
  if (type.includes('doc') || type.includes('word')) return 'from-blue-500 to-blue-600';
  if (type.includes('xls') || type.includes('excel')) return 'from-green-500 to-green-600';
  if (type.includes('ppt') || type.includes('presentation')) return 'from-orange-500 to-orange-600';
  if (type.includes('txt')) return 'from-gray-500 to-gray-600';
  if (type.includes('csv')) return 'from-teal-500 to-teal-600';
  if (type.includes('md')) return 'from-indigo-500 to-indigo-600';
  
  return 'from-gray-500 to-gray-600';
};
