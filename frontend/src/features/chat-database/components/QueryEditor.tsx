import React, { useState } from 'react';
import { Play, FileText, Zap, Shield, Clock } from 'lucide-react';

interface QueryEditorProps {
  onExecute: (query: string, options: QueryOptions) => void;
  onNaturalLanguage: (query: string) => void;
  loading?: boolean;
  lastQuery?: string;
}

interface QueryOptions {
  explainOnly: boolean;
  safeMode: boolean;
  maxRows: number;
}

export const QueryEditor: React.FC<QueryEditorProps> = ({
  onExecute,
  onNaturalLanguage,
  loading = false,
  lastQuery = '',
}) => {
  const [query, setQuery] = useState(lastQuery);
  const [options, setOptions] = useState<QueryOptions>({
    explainOnly: false,
    safeMode: true,
    maxRows: 1000,
  });

  const handleExecute = () => {
    if (query.trim()) {
      onExecute(query.trim(), options);
    }
  };

  const handleNaturalLanguage = () => {
    if (query.trim()) {
      onNaturalLanguage(query.trim());
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      handleExecute();
    }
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
          onClick={() => setQuery('')}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          <FileText className="w-4 h-4" />
          Clear
        </button>
      </div>

      {/* Query Tips */}
      <div className="p-3 bg-blue-50 rounded-lg">
        <div className="flex items-start gap-2">
          <Shield className="w-4 h-4 text-blue-600 mt-0.5" />
          <div className="text-sm text-blue-800">
            <p className="font-medium mb-1">Query Tips:</p>
            <ul className="space-y-1 text-xs">
              <li>• Use natural language like "show me all users" or "count orders by status"</li>
              <li>• Safe mode prevents destructive operations (DROP, DELETE without WHERE, etc.)</li>
              <li>• Use EXPLAIN to see query execution plan without running it</li>
              <li>• Results are limited to prevent overwhelming responses</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};
