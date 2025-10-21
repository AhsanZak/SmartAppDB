import React from 'react';
import { QueryResult as QueryResultType } from '../api';
import { CheckCircle, XCircle, Clock, Database, AlertTriangle } from 'lucide-react';

interface QueryResultProps {
  result: QueryResultType;
}

export const QueryResult: React.FC<QueryResultProps> = ({ result }) => {
  const formatExecutionTime = (ms?: number) => {
    if (!ms) return 'N/A';
    if (ms < 1000) return `${ms}ms`;
    return `${(ms / 1000).toFixed(2)}s`;
  };

  const formatNumber = (num?: number) => {
    if (num === undefined || num === null) return 'N/A';
    return num.toLocaleString();
  };

  if (!result.success && result.error_message) {
    return (
      <div className="p-4 border border-red-200 bg-red-50 rounded-lg">
        <div className="flex items-start gap-3">
          <XCircle className="w-5 h-5 text-red-600 mt-0.5" />
          <div className="flex-1">
            <h3 className="font-semibold text-red-800 mb-2">Query Failed</h3>
            <p className="text-red-700 text-sm">{result.error_message}</p>
            {result.sql_query && (
              <div className="mt-3">
                <p className="text-xs font-medium text-red-600 mb-1">Executed SQL:</p>
                <code className="text-xs bg-red-100 text-red-800 p-2 rounded block overflow-x-auto">
                  {result.sql_query}
                </code>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Query Info */}
      <div className="p-4 border border-gray-200 bg-gray-50 rounded-lg">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-green-600" />
            <h3 className="font-semibold text-gray-900">Query Executed Successfully</h3>
          </div>
          
          <div className="flex items-center gap-4 text-sm text-gray-600">
            <div className="flex items-center gap-1">
              <Clock className="w-4 h-4" />
              <span>{formatExecutionTime(result.execution_time_ms)}</span>
            </div>
            
            <div className="flex items-center gap-1">
              <Database className="w-4 h-4" />
              <span>{formatNumber(result.row_count)} rows</span>
            </div>
            
            {result.query_type && (
              <span className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded-full">
                {result.query_type}
              </span>
            )}
          </div>
        </div>

        {result.sql_query && (
          <div className="mb-3">
            <p className="text-xs font-medium text-gray-600 mb-1">Executed SQL:</p>
            <code className="text-xs bg-white text-gray-800 p-2 rounded block overflow-x-auto border">
              {result.sql_query}
            </code>
          </div>
        )}

        {result.warnings && result.warnings.length > 0 && (
          <div className="flex items-start gap-2 p-2 bg-yellow-50 border border-yellow-200 rounded">
            <AlertTriangle className="w-4 h-4 text-yellow-600 mt-0.5" />
            <div>
              <p className="text-sm font-medium text-yellow-800">Warnings:</p>
              <ul className="text-xs text-yellow-700">
                {result.warnings.map((warning, index) => (
                  <li key={index}>• {warning}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>

      {/* Results Table */}
      {result.data && result.data.length > 0 && (
        <div className="border border-gray-200 rounded-lg overflow-hidden">
          <div className="bg-gray-50 px-4 py-2 border-b">
            <h4 className="font-medium text-gray-900">Query Results</h4>
            <p className="text-sm text-gray-600">
              Showing {result.data.length} of {formatNumber(result.row_count)} rows
            </p>
          </div>
          
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-100">
                <tr>
                  {result.columns?.map((column, index) => (
                    <th
                      key={index}
                      className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider"
                    >
                      {column}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {result.data.map((row, rowIndex) => (
                  <tr key={rowIndex} className="hover:bg-gray-50">
                    {result.columns?.map((column, colIndex) => (
                      <td
                        key={colIndex}
                        className="px-4 py-3 text-sm text-gray-900 whitespace-nowrap"
                      >
                        {row[column] !== null && row[column] !== undefined
                          ? String(row[column])
                          : <span className="text-gray-400 italic">null</span>
                        }
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          
          {result.row_count && result.data.length < result.row_count && (
            <div className="bg-gray-50 px-4 py-2 text-sm text-gray-600 text-center">
              Showing first {result.data.length} rows of {formatNumber(result.row_count)} total results
            </div>
          )}
        </div>
      )}

      {/* No Results */}
      {result.success && (!result.data || result.data.length === 0) && (
        <div className="p-8 text-center border border-gray-200 rounded-lg">
          <Database className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No Results</h3>
          <p className="text-gray-600">
            The query executed successfully but returned no data.
          </p>
        </div>
      )}
    </div>
  );
};
