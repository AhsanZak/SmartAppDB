import React, { useState, useEffect } from 'react';
import { Database, Table, Columns, Search, ToggleLeft, ToggleRight, Edit, Save, X, Brain } from 'lucide-react';

interface TableInfo {
  table_name: string;
  description?: string;
  purpose?: string;
  is_active: boolean;
  columns: ColumnInfo[];
}

interface ColumnInfo {
  column_name: string;
  data_type: string;
  description?: string;
  business_purpose?: string;
  is_active: boolean;
  is_primary_key: boolean;
  is_foreign_key: boolean;
}

interface SchemaManagerProps {
  sessionId: string;
  onSchemaUpdate?: () => void;
  onManualExtraction?: () => void;
  onTableExtraction?: (tableName: string) => void;
}

export const SchemaManager: React.FC<SchemaManagerProps> = ({
  sessionId,
  onSchemaUpdate,
  onManualExtraction,
  onTableExtraction
}) => {
  const [tables, setTables] = useState<TableInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [editingTable, setEditingTable] = useState<string | null>(null);
  const [editingColumn, setEditingColumn] = useState<{table: string, column: string} | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [editForm, setEditForm] = useState({
    description: '',
    purpose: '',
    business_purpose: ''
  });

  useEffect(() => {
    loadSchema();
  }, [sessionId]);

  const loadSchema = async () => {
    setLoading(true);
    try {
      // Use the existing API client instead of direct fetch
      const { api } = await import('../../../shared/api');
      
      const response = await api.get(`/chat-database/schema?session_id=${sessionId}`);
      const schemaData = response.data;
      
      // Transform API response to component format
      const tables: TableInfo[] = (schemaData.tables || []).map((table: any) => ({
        table_name: table.table_name,
        description: table.description || `Table ${table.table_name}`,
        purpose: table.purpose || 'Database table',
        is_active: table.is_active !== false, // Default to true
        columns: (table.columns || []).map((col: any) => ({
          column_name: col.column_name,
          data_type: col.data_type,
          description: col.description || `Column ${col.column_name}`,
          business_purpose: col.business_purpose || col.description || `Column ${col.column_name}`,
          is_active: col.is_active !== false, // Default to true
          is_primary_key: col.is_primary_key || false,
          is_foreign_key: col.is_foreign_key || false
        }))
      }));
      
      setTables(tables);
      
    } catch (error) {
      console.error('Failed to load schema:', error);
      
      // Show user-friendly error message
      if (error instanceof Error) {
        if (error.message.includes('No authentication token found')) {
          console.error('Please log in to access database schema');
        } else if (error.message.includes('Failed to fetch schema')) {
          console.error('Failed to connect to database. Please check your session.');
        } else {
          console.error('Schema loading failed:', error.message);
        }
      }
      
      // Show empty state instead of mock data
      setTables([]);
    } finally {
      setLoading(false);
    }
  };

  const handleTableToggle = async (tableName: string, isActive: boolean) => {
    try {
      // Use the existing API client
      const { api } = await import('../../../shared/api');
      
      await api.put(`/chat-database/sessions/${sessionId}/tables/${tableName}/status?is_active=${isActive}`);
      
      setTables(prev => prev.map(table => 
        table.table_name === tableName 
          ? { ...table, is_active: isActive }
          : table
      ));
      
      onSchemaUpdate?.();
    } catch (error) {
      console.error('Failed to update table status:', error);
    }
  };

  const handleColumnToggle = async (tableName: string, columnName: string, isActive: boolean) => {
    try {
      // Use the existing API client
      const { api } = await import('../../../shared/api');
      
      await api.put(`/chat-database/sessions/${sessionId}/tables/${tableName}/columns/${columnName}/status?is_active=${isActive}`);
      
      setTables(prev => prev.map(table => 
        table.table_name === tableName 
          ? {
              ...table,
              columns: table.columns.map(col =>
                col.column_name === columnName
                  ? { ...col, is_active: isActive }
                  : col
              )
            }
          : table
      ));
      
      onSchemaUpdate?.();
    } catch (error) {
      console.error('Failed to update column status:', error);
    }
  };

  const handleEditTable = (table: TableInfo) => {
    setEditingTable(table.table_name);
    setEditForm({
      description: table.description || '',
      purpose: table.purpose || '',
      business_purpose: ''
    });
  };

  const handleEditColumn = (tableName: string, column: ColumnInfo) => {
    setEditingColumn({ table: tableName, column: column.column_name });
    setEditForm({
      description: column.description || '',
      purpose: '',
      business_purpose: column.business_purpose || ''
    });
  };

  const handleSaveEdit = async () => {
    try {
      if (editingTable) {
        // Update table description
        console.log(`Updating table ${editingTable}:`, editForm);
        
        setTables(prev => prev.map(table => 
          table.table_name === editingTable 
            ? {
                ...table,
                description: editForm.description,
                purpose: editForm.purpose
              }
            : table
        ));
      } else if (editingColumn) {
        // Update column description
        console.log(`Updating column ${editingColumn.column}:`, editForm);
        
        setTables(prev => prev.map(table => 
          table.table_name === editingColumn.table 
            ? {
                ...table,
                columns: table.columns.map(col =>
                  col.column_name === editingColumn.column
                    ? {
                        ...col,
                        description: editForm.description,
                        business_purpose: editForm.business_purpose
                      }
                    : col
                )
              }
            : table
        ));
      }
      
      setEditingTable(null);
      setEditingColumn(null);
      onSchemaUpdate?.();
    } catch (error) {
      console.error('Failed to save edit:', error);
    }
  };

  const handleCancelEdit = () => {
    setEditingTable(null);
    setEditingColumn(null);
    setEditForm({ description: '', purpose: '', business_purpose: '' });
  };

  const filteredTables = tables.filter(table =>
    table.table_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    table.description?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Database className="w-6 h-6 text-blue-600" />
          <h2 className="text-xl font-semibold text-gray-900">Schema Manager</h2>
        </div>
        
        <div className="flex items-center gap-2">
          <button
            onClick={async () => {
              setExtracting(true);
              try {
                await onManualExtraction?.();
              } finally {
                setExtracting(false);
              }
            }}
            disabled={extracting}
            className={`px-4 py-2 rounded-lg transition-colors flex items-center gap-2 ${
              extracting 
                ? 'bg-gray-400 cursor-not-allowed' 
                : 'bg-blue-600 hover:bg-blue-700'
            } text-white`}
          >
            <Brain className={`w-4 h-4 ${extracting ? 'animate-spin' : ''}`} />
            {extracting ? 'Extracting...' : 'Extract with Ollama'}
          </button>
        </div>
        
        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              placeholder="Search tables..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>
        </div>
      </div>

      {/* Tables */}
      <div className="space-y-4">
        {filteredTables.map((table) => (
          <div key={table.table_name} className="border border-gray-200 rounded-lg">
            {/* Table Header */}
            <div className="p-4 bg-gray-50 border-b border-gray-200">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Table className="w-5 h-5 text-gray-600" />
                  <div>
                    <h3 className="font-semibold text-gray-900">{table.table_name}</h3>
                    {table.description && (
                      <p className="text-sm text-gray-600">{table.description}</p>
                    )}
                    {table.purpose && (
                      <p className="text-xs text-blue-600">{table.purpose}</p>
                    )}
                  </div>
                </div>
                
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleEditTable(table)}
                    className="p-1 text-gray-400 hover:text-blue-600 transition-colors"
                    title="Edit table"
                  >
                    <Edit className="w-4 h-4" />
                  </button>
                  
                  <button
                    onClick={() => handleTableToggle(table.table_name, !table.is_active)}
                    className={`p-1 transition-colors ${
                      table.is_active 
                        ? 'text-green-600 hover:text-green-700' 
                        : 'text-gray-400 hover:text-gray-600'
                    }`}
                    title={table.is_active ? 'Deactivate table' : 'Activate table'}
                  >
                    {table.is_active ? (
                      <ToggleRight className="w-4 h-4" />
                    ) : (
                      <ToggleLeft className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>
            </div>

            {/* Columns */}
            <div className="p-4">
              <div className="space-y-3">
                {table.columns.map((column) => (
                  <div key={column.column_name} className="flex items-center justify-between p-3 bg-white border border-gray-100 rounded">
                    <div className="flex items-center gap-3">
                      <Columns className="w-4 h-4 text-gray-500" />
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-gray-900">{column.column_name}</span>
                          <span className="text-xs text-gray-500">{column.data_type}</span>
                          {column.is_primary_key && (
                            <span className="px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded">PK</span>
                          )}
                          {column.is_foreign_key && (
                            <span className="px-2 py-1 text-xs bg-green-100 text-green-800 rounded">FK</span>
                          )}
                        </div>
                        {column.description && (
                          <p className="text-sm text-gray-600">{column.description}</p>
                        )}
                        {column.business_purpose && (
                          <p className="text-xs text-blue-600">{column.business_purpose}</p>
                        )}
                      </div>
                    </div>
                    
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleEditColumn(table.table_name, column)}
                        className="p-1 text-gray-400 hover:text-blue-600 transition-colors"
                        title="Edit column"
                      >
                        <Edit className="w-4 h-4" />
                      </button>
                      
                      <button
                        onClick={() => handleColumnToggle(table.table_name, column.column_name, !column.is_active)}
                        className={`p-1 transition-colors ${
                          column.is_active 
                            ? 'text-green-600 hover:text-green-700' 
                            : 'text-gray-400 hover:text-gray-600'
                        }`}
                        title={column.is_active ? 'Deactivate column' : 'Activate column'}
                      >
                        {column.is_active ? (
                          <ToggleRight className="w-4 h-4" />
                        ) : (
                          <ToggleLeft className="w-4 h-4" />
                        )}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Edit Modal */}
      {(editingTable || editingColumn) && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full">
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-gray-900">
                  Edit {editingTable ? 'Table' : 'Column'} Description
                </h3>
                <button
                  onClick={handleCancelEdit}
                  className="p-1 text-gray-400 hover:text-gray-600 transition-colors"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
              
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Description
                  </label>
                  <textarea
                    value={editForm.description}
                    onChange={(e) => setEditForm(prev => ({ ...prev, description: e.target.value }))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    rows={3}
                    placeholder="Enter description..."
                  />
                </div>
                
                {editingTable && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Business Purpose
                    </label>
                    <input
                      type="text"
                      value={editForm.purpose}
                      onChange={(e) => setEditForm(prev => ({ ...prev, purpose: e.target.value }))}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      placeholder="Enter business purpose..."
                    />
                  </div>
                )}
                
                {editingColumn && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Business Purpose
                    </label>
                    <input
                      type="text"
                      value={editForm.business_purpose}
                      onChange={(e) => setEditForm(prev => ({ ...prev, business_purpose: e.target.value }))}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      placeholder="Enter business purpose..."
                    />
                  </div>
                )}
              </div>
              
              <div className="flex justify-end gap-3 mt-6">
                <button
                  onClick={handleCancelEdit}
                  className="px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSaveEdit}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                >
                  <Save className="w-4 h-4 mr-2" />
                  Save
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
