import React, { useState, useEffect } from 'react';
import { useChatDatabaseStore } from '../store/chatDatabaseStore';
import { SessionCard } from '../components/SessionCard';
import { SessionForm } from '../components/SessionForm';
import { QueryEditor } from '../components/QueryEditor';
import { QueryResult } from '../components/QueryResult';
import { SchemaManager } from '../components/SchemaManager';
import { EnhancedQueryEditor } from '../components/EnhancedQueryEditor';
import { DatabaseSession, CreateDatabaseSessionRequest } from '../api';
import { Plus, Database, BarChart3, Settings, History, Brain, X } from 'lucide-react';

export const DatabaseChatPage: React.FC = () => {
  const {
    sessions,
    currentSession,
    queries,
    currentQuery,
    loading,
    error,
    fetchSessions,
    setCurrentSession,
    createSession,
    updateSession,
    deleteSession,
    executeQuery,
    processNaturalLanguage,
    fetchSessionQueries,
    testConnection,
    extractSchemaManually,
    extractTableSchemaManually,
  } = useChatDatabaseStore();

  const [showSessionForm, setShowSessionForm] = useState(false);
  const [editingSession, setEditingSession] = useState<DatabaseSession | null>(null);
  const [activeTab, setActiveTab] = useState<'query' | 'history' | 'schema' | 'enhanced'>('query');
  const [schemaContext] = useState(null);
  const [extractionResults, setExtractionResults] = useState<any>(null);
  const [showExtractionResults, setShowExtractionResults] = useState(false);
  const [showToast, setShowToast] = useState(false);
  const [toastMessage, setToastMessage] = useState('');

  useEffect(() => {
    fetchSessions();
  }, [fetchSessions]);

  useEffect(() => {
    if (currentSession) {
      fetchSessionQueries(currentSession.id);
    }
  }, [currentSession, fetchSessionQueries]);

  const handleTestConnection = async (data: CreateDatabaseSessionRequest) => {
    try {
      const result = await testConnection(data);
      return result;
    } catch (error) {
      console.error('Failed to test connection:', error);
      throw error;
    }
  };

  const handleCreateSession = async (data: CreateDatabaseSessionRequest) => {
    try {
      await createSession(data);
      setShowSessionForm(false);
    } catch (error) {
      console.error('Failed to create session:', error);
    }
  };

  const handleUpdateSession = async (data: CreateDatabaseSessionRequest) => {
    if (!editingSession) return;
    
    try {
      await updateSession(editingSession.id, data);
      setEditingSession(null);
    } catch (error) {
      console.error('Failed to update session:', error);
    }
  };

  const handleDeleteSession = async (sessionId: string) => {
    if (window.confirm('Are you sure you want to delete this session? This action cannot be undone.')) {
      try {
        await deleteSession(sessionId);
        if (currentSession?.id === sessionId) {
          setCurrentSession(null);
        }
      } catch (error) {
        console.error('Failed to delete session:', error);
      }
    }
  };

  const handleManualSchemaExtraction = async () => {
    if (!currentSession) return;
    
    try {
      const result = await extractSchemaManually(currentSession.id);
      console.log('Manual schema extraction result:', result);
      
      // Store the results and show them
      setExtractionResults(result);
      setShowExtractionResults(true);
      
      // Show success toast
      setToastMessage('Schema extracted successfully using Ollama!');
      setShowToast(true);
      setTimeout(() => setShowToast(false), 3000);
      
      // Don't reload the page - just update the state
      // The extraction results will be displayed in the UI
      
    } catch (error) {
      console.error('Failed to extract schema manually:', error);
      
      // Show more specific error message
      let errorMessage = 'Failed to extract schema. Please try again.';
      if (error instanceof Error) {
        if (error.message.includes('No connection found')) {
          errorMessage = 'Database connection not found. Please check your database session configuration.';
        } else if (error.message.includes('Failed to query Ollama')) {
          errorMessage = 'AI model is not available. Please check your Ollama configuration.';
        } else if (error.message.includes('timeout')) {
          errorMessage = 'Request timed out. Please try again.';
        }
      }
      
      alert(errorMessage);
    }
  };

  const handleTableSchemaExtraction = async (tableName: string) => {
    if (!currentSession) return;
    
    try {
      const result = await extractTableSchemaManually(currentSession.id, tableName);
      console.log('Table schema extraction result:', result);
      alert(`Schema extracted successfully for table: ${tableName}`);
    } catch (error) {
      console.error('Failed to extract table schema:', error);
      alert('Failed to extract table schema. Please try again.');
    }
  };

  const handleExecuteQuery = async (query: string, options: any) => {
    if (!currentSession) return;
    
    try {
      await executeQuery({
        session_id: currentSession.id,
        query,
        ...options,
      });
    } catch (error) {
      console.error('Failed to execute query:', error);
    }
  };

  const handleNaturalLanguage = async (query: string) => {
    if (!currentSession) return;
    
    try {
      await processNaturalLanguage({
        session_id: currentSession.id,
        natural_language: query,
      });
    } catch (error) {
      console.error('Failed to process natural language:', error);
    }
  };

  const handleEnhancedNaturalLanguage = async (query: string, includeSchema: boolean) => {
    if (!currentSession) return;
    
    try {
      // This would call the enhanced natural language API
      console.log('Enhanced natural language processing:', { query, includeSchema });
      // For now, fall back to regular processing
      await processNaturalLanguage({
        session_id: currentSession.id,
        natural_language: query,
      });
    } catch (error) {
      console.error('Failed to process enhanced natural language:', error);
    }
  };

  return (
    <div className="h-screen flex bg-gray-50">
      {/* Toast Notification */}
      {showToast && (
        <div className="fixed top-4 right-4 z-50 bg-green-500 text-white px-6 py-3 rounded-lg shadow-lg flex items-center gap-2">
          <Brain className="w-5 h-5" />
          <span>{toastMessage}</span>
          <button
            onClick={() => setShowToast(false)}
            className="ml-2 text-white hover:text-gray-200"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Sidebar */}
      <div className="w-80 bg-white border-r border-gray-200 flex flex-col">
        <div className="p-4 border-b border-gray-200">
          <div className="flex items-center justify-between mb-4">
            <h1 className="text-xl font-semibold text-gray-900 flex items-center gap-2">
              <Database className="w-6 h-6 text-blue-600" />
              Database Chat
            </h1>
            <button
              onClick={() => setShowSessionForm(true)}
              className="p-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              title="Create new session"
            >
              <Plus className="w-4 h-4" />
            </button>
          </div>
          
          <div className="text-sm text-gray-600">
            {sessions.length} session{sessions.length !== 1 ? 's' : ''}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {sessions.map((session) => (
            <SessionCard
              key={session.id}
              session={session}
              isSelected={currentSession?.id === session.id}
              onSelect={setCurrentSession}
              onEdit={setEditingSession}
              onDelete={handleDeleteSession}
            />
          ))}
          
          {sessions.length === 0 && (
            <div className="text-center py-8">
              <Database className="w-12 h-12 text-gray-400 mx-auto mb-3" />
              <p className="text-gray-500 mb-4">No database sessions yet</p>
              <button
                onClick={() => setShowSessionForm(true)}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                Create Your First Session
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col">
        {currentSession ? (
          <>
            {/* Session Header */}
            <div className="bg-white border-b border-gray-200 p-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    {currentSession.title}
                  </h2>
                  <p className="text-sm text-gray-600">
                    {currentSession.database_type} • {queries.length} queries
                  </p>
                </div>
                
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setEditingSession(currentSession)}
                    className="p-2 text-gray-400 hover:text-blue-600 transition-colors"
                    title="Edit session"
                  >
                    <Settings className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>

            {/* Tabs */}
            <div className="bg-white border-b border-gray-200">
              <div className="flex">
                <button
                  onClick={() => setActiveTab('query')}
                  className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'query'
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  Query Editor
                </button>
                <button
                  onClick={() => setActiveTab('history')}
                  className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'history'
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <History className="w-4 h-4" />
                    Query History
                  </div>
                </button>
                <button
                  onClick={() => setActiveTab('schema')}
                  className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'schema'
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <BarChart3 className="w-4 h-4" />
                    Schema
                  </div>
                </button>
                <button
                  onClick={() => setActiveTab('enhanced')}
                  className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'enhanced'
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <Database className="w-4 h-4" />
                    Enhanced
                  </div>
                </button>
              </div>
            </div>

            {/* Tab Content */}
            <div className="flex-1 overflow-y-auto p-6">
              {activeTab === 'query' && (
                <div className="space-y-6">
                  <QueryEditor
                    onExecute={handleExecuteQuery}
                    onNaturalLanguage={handleNaturalLanguage}
                    loading={loading}
                  />
                  
                  {currentQuery && (
                    <QueryResult result={currentQuery} />
                  )}
                </div>
              )}

              {activeTab === 'history' && (
                <div className="space-y-4">
                  <h3 className="text-lg font-semibold text-gray-900">Query History</h3>
                  
                  {queries.length > 0 ? (
                    <div className="space-y-3">
                      {queries.map((query) => (
                        <div
                          key={query.id}
                          className="p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
                        >
                          <div className="flex items-start justify-between mb-2">
                            <code className="text-sm bg-gray-100 px-2 py-1 rounded flex-1 mr-4">
                              {query.query_text}
                            </code>
                            <div className="flex items-center gap-2 text-xs text-gray-500">
                              <span>{query.execution_time_ms}ms</span>
                              <span className={`px-2 py-1 rounded ${
                                query.success
                                  ? 'bg-green-100 text-green-800'
                                  : 'bg-red-100 text-red-800'
                              }`}>
                                {query.success ? 'Success' : 'Failed'}
                              </span>
                            </div>
                          </div>
                          
                          {query.error_message && (
                            <p className="text-sm text-red-600 mt-2">{query.error_message}</p>
                          )}
                          
                          <p className="text-xs text-gray-500 mt-2">
                            {new Date(query.created_at).toLocaleString()}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-center py-8">
                      <History className="w-12 h-12 text-gray-400 mx-auto mb-3" />
                      <p className="text-gray-500">No queries yet</p>
                    </div>
                  )}
                </div>
              )}

                     {activeTab === 'schema' && (
                       <div className="space-y-4">
                         <SchemaManager 
                           sessionId={currentSession.id}
                           onSchemaUpdate={() => {
                             // Refresh schema context
                             console.log('Schema updated');
                           }}
                           onManualExtraction={handleManualSchemaExtraction}
                           onTableExtraction={handleTableSchemaExtraction}
                         />
                         
                         {/* Extraction Results Display */}
                         {showExtractionResults && extractionResults && (
                           <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg">
                             <div className="flex items-center justify-between mb-4">
                               <h3 className="text-lg font-semibold text-green-800 flex items-center gap-2">
                                 <Brain className="w-5 h-5" />
                                 Ollama Schema Extraction Results
                               </h3>
                               <button
                                 onClick={() => setShowExtractionResults(false)}
                                 className="text-green-600 hover:text-green-800"
                               >
                                 <X className="w-5 h-5" />
                               </button>
                             </div>
                             
                             <div className="space-y-4">
                               <div className="bg-white p-4 rounded border">
                                 <h4 className="font-medium text-gray-900 mb-2">Database Overview</h4>
                                 <p className="text-gray-700 text-sm">
                                   {extractionResults.schema_data?.database_overview || 'No overview available'}
                                 </p>
                               </div>
                               
                               {extractionResults.schema_data?.tables && (
                                 <div className="bg-white p-4 rounded border">
                                   <h4 className="font-medium text-gray-900 mb-2">Tables Analysis</h4>
                                   <div className="space-y-2">
                                     {Object.entries(extractionResults.schema_data.tables).map(([tableName, tableInfo]: [string, any]) => (
                                       <div key={tableName} className="border-l-4 border-blue-200 pl-3">
                                         <h5 className="font-medium text-blue-900">{tableName}</h5>
                                         <p className="text-sm text-gray-600">{tableInfo.description || 'No description'}</p>
                                         <p className="text-xs text-gray-500">{tableInfo.business_purpose || 'No business purpose'}</p>
                                       </div>
                                     ))}
                                   </div>
                                 </div>
                               )}
                               
                               {extractionResults.schema_data?.relationships && (
                                 <div className="bg-white p-4 rounded border">
                                   <h4 className="font-medium text-gray-900 mb-2">Relationships</h4>
                                   <div className="text-sm text-gray-700">
                                     {extractionResults.schema_data.relationships.length > 0 
                                       ? extractionResults.schema_data.relationships.map((rel: any, index: number) => (
                                           <div key={index} className="mb-1">{rel}</div>
                                         ))
                                       : 'No relationships identified'
                                     }
                                   </div>
                                 </div>
                               )}
                               
                               <div className="text-xs text-gray-500">
                                 Extraction method: {extractionResults.extraction_method || 'ollama_manual'}
                               </div>
                               
                               {/* Debug Information */}
                               <details className="mt-4">
                                 <summary className="cursor-pointer text-sm font-medium text-gray-600 hover:text-gray-800">
                                   Debug Information
                                 </summary>
                                 <div className="mt-2 p-3 bg-gray-100 rounded text-xs">
                                   <pre className="whitespace-pre-wrap overflow-auto max-h-40">
                                     {JSON.stringify(extractionResults, null, 2)}
                                   </pre>
                                 </div>
                               </details>
                             </div>
                           </div>
                         )}
                       </div>
                     )}

              {activeTab === 'enhanced' && (
                <div className="space-y-6">
                  <EnhancedQueryEditor
                    onExecute={handleExecuteQuery}
                    onNaturalLanguage={handleEnhancedNaturalLanguage}
                    loading={loading}
                    sessionId={currentSession.id}
                    schemaContext={schemaContext || undefined}
                  />
                  
                  {currentQuery && (
                    <QueryResult result={currentQuery} />
                  )}
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center">
              <Database className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                Select a Database Session
              </h3>
              <p className="text-gray-600 mb-4">
                Choose a session from the sidebar to start querying your database
              </p>
              <button
                onClick={() => setShowSessionForm(true)}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                Create Session
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Modals */}
      {showSessionForm && (
        <SessionForm
          onSubmit={handleCreateSession}
          onCancel={() => setShowSessionForm(false)}
          loading={loading}
          onTestConnection={handleTestConnection}
        />
      )}

      {editingSession && (
        <SessionForm
          onSubmit={handleUpdateSession}
          onCancel={() => setEditingSession(null)}
          initialData={{
            title: editingSession.title,
            database_type: editingSession.database_type as "postgresql" | "mysql" | "sqlite" | "sqlserver" | "oracle",
            description: editingSession.description || '',
            connection_config: {
              host: 'localhost',
              port: 5432,
              database: 'default',
              username: 'user',
              password: 'password'
            }
          }}
          loading={loading}
          onTestConnection={handleTestConnection}
        />
      )}

      {/* Error Display */}
      {error && (
        <div className="fixed bottom-4 right-4 bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-lg shadow-lg">
          <p className="font-medium">Error:</p>
          <p>{error}</p>
        </div>
      )}
    </div>
  );
};
