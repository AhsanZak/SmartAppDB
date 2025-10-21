import React, { useState } from 'react';
import { CreateDatabaseSessionRequest } from '../api';
import { Database, X, Eye, EyeOff, CheckCircle, XCircle, Loader2 } from 'lucide-react';

interface SessionFormProps {
  onSubmit: (data: CreateDatabaseSessionRequest) => void;
  onCancel: () => void;
  initialData?: Partial<CreateDatabaseSessionRequest>;
  loading?: boolean;
  onTestConnection?: (data: CreateDatabaseSessionRequest) => Promise<any>;
}

export const SessionForm: React.FC<SessionFormProps> = ({
  onSubmit,
  onCancel,
  initialData,
  loading = false,
  onTestConnection,
}) => {
  const [formData, setFormData] = useState<CreateDatabaseSessionRequest>({
    title: initialData?.title || '',
    description: initialData?.description || '',
    database_type: initialData?.database_type || 'postgresql',
    connection_config: {
      host: initialData?.connection_config?.host || 'localhost',
      port: initialData?.connection_config?.port || 5432,
      database: initialData?.connection_config?.database || '',
      username: initialData?.connection_config?.username || '',
      password: initialData?.connection_config?.password || '',
      ssl_mode: initialData?.connection_config?.ssl_mode || 'prefer',
      connection_timeout: initialData?.connection_config?.connection_timeout || 30,
    },
  });

  const [showPassword, setShowPassword] = useState(false);
  const [testingConnection, setTestingConnection] = useState(false);
  const [connectionTestResult, setConnectionTestResult] = useState<{
    success: boolean;
    message: string;
  } | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  const handleTestConnection = async () => {
    if (!onTestConnection) return;
    
    setTestingConnection(true);
    setConnectionTestResult(null);
    
    try {
      const result = await onTestConnection(formData);
      setConnectionTestResult({
        success: true,
        message: result.message || 'Connection successful!'
      });
    } catch (error: any) {
      setConnectionTestResult({
        success: false,
        message: error.response?.data?.detail || error.message || 'Connection failed'
      });
    } finally {
      setTestingConnection(false);
    }
  };

  const handleInputChange = (field: string, value: any) => {
    if (field.startsWith('connection_config.')) {
      const configField = field.replace('connection_config.', '');
      setFormData(prev => ({
        ...prev,
        connection_config: {
          ...prev.connection_config,
          [configField]: value,
        },
      }));
    } else {
      setFormData(prev => ({
        ...prev,
        [field]: value,
      }));
    }
  };

  const getDefaultPort = (dbType: string) => {
    switch (dbType) {
      case 'postgresql': return 5432;
      case 'mysql': return 3306;
      case 'sqlserver': return 1433;
      case 'oracle': return 1521;
      default: return 5432;
    }
  };

  const handleDatabaseTypeChange = (dbType: string) => {
    setFormData(prev => ({
      ...prev,
      database_type: dbType as any,
      connection_config: {
        ...prev.connection_config,
        port: getDefaultPort(dbType),
      },
    }));
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-3">
              <Database className="w-6 h-6 text-blue-600" />
              <h2 className="text-xl font-semibold text-gray-900">
                {initialData ? 'Edit Database Session' : 'Create Database Session'}
              </h2>
            </div>
            <button
              onClick={onCancel}
              className="p-2 text-gray-400 hover:text-gray-600 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Session Details */}
            <div className="space-y-4">
              <h3 className="text-lg font-medium text-gray-900">Session Details</h3>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Session Title *
                </label>
                <input
                  type="text"
                  value={formData.title}
                  onChange={(e) => handleInputChange('title', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="My Database Session"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Description
                </label>
                <textarea
                  value={formData.description}
                  onChange={(e) => handleInputChange('description', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="Optional description for this session"
                  rows={3}
                />
              </div>
            </div>

            {/* Database Configuration */}
            <div className="space-y-4">
              <h3 className="text-lg font-medium text-gray-900">Database Configuration</h3>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Database Type *
                </label>
                <select
                  value={formData.database_type}
                  onChange={(e) => handleDatabaseTypeChange(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="postgresql">PostgreSQL</option>
                  <option value="mysql">MySQL</option>
                  <option value="sqlite">SQLite</option>
                  <option value="sqlserver">SQL Server</option>
                  <option value="oracle">Oracle</option>
                </select>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Host *
                  </label>
                  <input
                    type="text"
                    value={formData.connection_config.host}
                    onChange={(e) => handleInputChange('connection_config.host', e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="localhost"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Port *
                  </label>
                  <input
                    type="number"
                    value={formData.connection_config.port}
                    onChange={(e) => handleInputChange('connection_config.port', parseInt(e.target.value))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Database Name *
                </label>
                <input
                  type="text"
                  value={formData.connection_config.database}
                  onChange={(e) => handleInputChange('connection_config.database', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="my_database"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Username *
                  </label>
                  <input
                    type="text"
                    value={formData.connection_config.username}
                    onChange={(e) => handleInputChange('connection_config.username', e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="username"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Password *
                  </label>
                  <div className="relative">
                    <input
                      type={showPassword ? 'text' : 'password'}
                      value={formData.connection_config.password}
                      onChange={(e) => handleInputChange('connection_config.password', e.target.value)}
                      className="w-full px-3 py-2 pr-10 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      placeholder="password"
                      required
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600"
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>
              </div>

              {formData.database_type === 'postgresql' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    SSL Mode
                  </label>
                  <select
                    value={formData.connection_config.ssl_mode}
                    onChange={(e) => handleInputChange('connection_config.ssl_mode', e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  >
                    <option value="disable">Disable</option>
                    <option value="allow">Allow</option>
                    <option value="prefer">Prefer</option>
                    <option value="require">Require</option>
                    <option value="verify-ca">Verify CA</option>
                    <option value="verify-full">Verify Full</option>
                  </select>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Connection Timeout (seconds)
                </label>
                <input
                  type="number"
                  value={formData.connection_config.connection_timeout}
                  onChange={(e) => handleInputChange('connection_config.connection_timeout', parseInt(e.target.value))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  min="1"
                  max="300"
                />
              </div>

              {/* Test Connection Section */}
              {onTestConnection && (
                <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
                  <div className="flex items-center justify-between mb-3">
                    <h4 className="text-sm font-medium text-gray-900">Test Connection</h4>
                    <button
                      type="button"
                      onClick={handleTestConnection}
                      disabled={testingConnection || !formData.connection_config.host || !formData.connection_config.database || !formData.connection_config.username || !formData.connection_config.password}
                      className="px-3 py-1.5 text-sm bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
                    >
                      {testingConnection ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Testing...
                        </>
                      ) : (
                        'Test Connection'
                      )}
                    </button>
                  </div>
                  
                  {connectionTestResult && (
                    <div className={`flex items-center gap-2 p-3 rounded-md ${
                      connectionTestResult.success 
                        ? 'bg-green-50 border border-green-200' 
                        : 'bg-red-50 border border-red-200'
                    }`}>
                      {connectionTestResult.success ? (
                        <CheckCircle className="w-5 h-5 text-green-600" />
                      ) : (
                        <XCircle className="w-5 h-5 text-red-600" />
                      )}
                      <span className={`text-sm ${
                        connectionTestResult.success ? 'text-green-800' : 'text-red-800'
                      }`}>
                        {connectionTestResult.message}
                      </span>
                    </div>
                  )}
                  
                  <p className="text-xs text-gray-500 mt-2">
                    Test your database connection before creating the session to ensure all settings are correct.
                  </p>
                </div>
              )}
            </div>

            {/* Actions */}
            <div className="flex justify-end gap-3 pt-4 border-t">
              <button
                type="button"
                onClick={onCancel}
                className="px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors"
                disabled={loading}
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {loading ? 'Creating...' : (initialData ? 'Update Session' : 'Create Session')}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};
