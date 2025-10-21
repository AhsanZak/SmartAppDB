import React, { useState, useEffect } from 'react';
import { Play, FileText, Zap, Shield, Clock, Database, Lightbulb, Search } from 'lucide-react';

interface SchemaContext {
  relevant_tables: string[];
  relevant_columns: string[];
  context_summary: string;
  confidence_score: number;
}

interface EnhancedQueryEditorProps {
  onExecute: (query: string, options: QueryOptions) => void;
  onNaturalLanguage: (query: string, includeSchema: boolean) => void;
  loading?: boolean;
  lastQuery?: string;
  sessionId?: string;
  schemaContext?: SchemaContext;
}

interface QueryOptions {
  explainOnly: boolean;
  safeMode: boolean;
  maxRows: number;
  includeSchemaContext: boolean;
  confidenceThreshold: number;
}

export const EnhancedQueryEditor: React.FC<EnhancedQueryEditorProps> = ({
  onExecute,
  onNaturalLanguage,
  loading = false,
  lastQuery = '',
  sessionId,
  schemaContext
}) => {
  const [query, setQuery] = useState(lastQuery);
  const [options, setOptions] = useState<QueryOptions>({
    explainOnly: false,
    safeMode: true,
    maxRows: 1000,
    includeSchemaContext: true,
    confidenceThreshold: 70
  });
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [showSuggestions, setShowSuggestions] = useState(false);

  useEffect(() => {
    if (schemaContext?.relevant_tables) {
      setSuggestions(schemaContext.relevant_tables);
    }
  }, [schemaContext]);

  const handleExecute = () => {
    if (query.trim()) {
      onExecute(query.trim(), options);
    }
  };

  const handleNaturalLanguage = () => {
    if (query.trim()) {
      onNaturalLanguage(query.trim(), options.includeSchemaContext);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      handleExecute();
    }
  };

  const handleSuggestionClick = (suggestion: string) => {
    setQuery(prev => prev + (prev ? ', ' : '') + suggestion);
    setShowSuggestions(false);
  };

  const getSchemaContextInfo = () => {
    if (!schemaContext) return null;
    
    return (
      <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg">
        <div className="flex items-start gap-2">
          <Database className="w-4 h-4 text-blue-600 mt-0.5" />
          <div className="text-sm text-blue-800">
            <p className="font-medium mb-1">Schema Context Available</p>
            <p className="text-xs mb-2">Confidence: {schemaContext.confidence_score}%</p>
            {schemaContext.relevant_tables.length > 0 && (
              <p className="text-xs">
                <strong>Tables:</strong> {schemaContext.relevant_tables.join(', ')}
              </p>
            )}
            {schemaContext.relevant_columns.length > 0 && (
              <p className="text-xs">
                <strong>Columns:</strong> {schemaContext.relevant_columns.slice(0, 5).join(', ')}
                {schemaContext.relevant_columns.length > 5 && '...'}
              </p>
            )}
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-4">
      {/* Query Input */}
      <div className="relative">
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Enter your SQL query or natural language question..."
          className="w-full h-32 p-4 border border-gray-300 rounded-lg resize-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          disabled={loading}
        />
        
        <div className="absolute bottom-2 right-2 text-xs text-gray-500">
          Ctrl+Enter to execute
        </div>
      </div>

      {/* Schema Context Info */}
      {getSchemaContextInfo()}

      {/* Suggestions */}
      {showSuggestions && suggestions.length > 0 && (
        <div className="border border-gray-200 rounded-lg bg-white shadow-lg">
          <div className="p-2 border-b border-gray-200">
            <div className="flex items-center gap-2">
              <Lightbulb className="w-4 h-4 text-yellow-600" />
              <span className="text-sm font-medium text-gray-700">Schema Suggestions</span>
            </div>
          </div>
          <div className="p-2">
            <div className="flex flex-wrap gap-2">
              {suggestions.map((suggestion, index) => (
                <button
                  key={index}
                  onClick={() => handleSuggestionClick(suggestion)}
                  className="px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded hover:bg-blue-200 transition-colors"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Options */}
      <div className="flex flex-wrap gap-4 p-4 bg-gray-50 rounded-lg">
        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={options.explainOnly}
            onChange={(e) => setOptions(prev => ({ ...prev, explainOnly: e.target.checked }))}
            className="rounded"
          />
          <span className="text-sm font-medium">Explain only</span>
        </label>

        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={options.safeMode}
            onChange={(e) => setOptions(prev => ({ ...prev, safeMode: e.target.checked }))}
            className="rounded"
          />
          <span className="text-sm font-medium">Safe mode</span>
        </label>

        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={options.includeSchemaContext}
            onChange={(e) => setOptions(prev => ({ ...prev, includeSchemaContext: e.target.checked }))}
            className="rounded"
          />
          <span className="text-sm font-medium">Use schema context</span>
        </label>

        <div className="flex items-center gap-2">
          <label className="text-sm font-medium">Max rows:</label>
          <input
            type="number"
            value={options.maxRows}
            onChange={(e) => setOptions(prev => ({ ...prev, maxRows: parseInt(e.target.value) || 1000 }))}
            className="w-20 px-2 py-1 text-sm border border-gray-300 rounded"
            min="1"
            max="10000"
          />
        </div>

        <div className="flex items-center gap-2">
          <label className="text-sm font-medium">Confidence:</label>
          <input
            type="number"
            value={options.confidenceThreshold}
            onChange={(e) => setOptions(prev => ({ ...prev, confidenceThreshold: parseInt(e.target.value) || 70 }))}
            className="w-16 px-2 py-1 text-sm border border-gray-300 rounded"
            min="0"
            max="100"
          />
          <span className="text-xs text-gray-500">%</span>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex gap-3">
        <button
          onClick={handleExecute}
          disabled={!query.trim() || loading}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          <Play className="w-4 h-4" />
          {loading ? 'Executing...' : 'Execute SQL'}
        </button>

        <button
          onClick={handleNaturalLanguage}
          disabled={!query.trim() || loading}
          className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          <Zap className="w-4 h-4" />
          {loading ? 'Processing...' : 'Natural Language'}
        </button>

        <button
          onClick={() => setShowSuggestions(!showSuggestions)}
          disabled={loading || suggestions.length === 0}
          className="flex items-center gap-2 px-4 py-2 bg-yellow-600 text-white rounded-lg hover:bg-yellow-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          <Search className="w-4 h-4" />
          Suggestions
        </button>

        <button
          onClick={() => setQuery('')}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          <FileText className="w-4 h-4" />
          Clear
        </button>
      </div>

      {/* Enhanced Query Tips */}
      <div className="p-3 bg-green-50 rounded-lg">
        <div className="flex items-start gap-2">
          <Shield className="w-4 h-4 text-green-600 mt-0.5" />
          <div className="text-sm text-green-800">
            <p className="font-medium mb-1">Enhanced Query Tips:</p>
            <ul className="space-y-1 text-xs">
              <li>• Use natural language like "show me all users" or "count orders by status"</li>
              <li>• Schema context provides relevant tables and columns automatically</li>
              <li>• Higher confidence threshold requires more precise queries</li>
              <li>• Use suggestions to discover available tables and columns</li>
              <li>• Safe mode prevents destructive operations (DROP, DELETE without WHERE, etc.)</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};
