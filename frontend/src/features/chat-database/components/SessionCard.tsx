import React from 'react';
import { DatabaseSession } from '../api';
import { Database, Clock, Activity, Trash2, Edit } from 'lucide-react';

interface SessionCardProps {
  session: DatabaseSession;
  onSelect: (session: DatabaseSession) => void;
  onEdit: (session: DatabaseSession) => void;
  onDelete: (sessionId: string) => void;
  isSelected?: boolean;
}

export const SessionCard: React.FC<SessionCardProps> = ({
  session,
  onSelect,
  onEdit,
  onDelete,
  isSelected = false,
}) => {
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div
      className={`p-4 border rounded-lg cursor-pointer transition-all duration-200 ${
        isSelected
          ? 'border-blue-500 bg-blue-50 shadow-md'
          : 'border-gray-200 hover:border-gray-300 hover:shadow-sm'
      }`}
      onClick={() => onSelect(session)}
    >
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <Database className="w-5 h-5 text-blue-600" />
            <h3 className="font-semibold text-gray-900">{session.title}</h3>
            {session.is_active ? (
              <span className="px-2 py-1 text-xs bg-green-100 text-green-800 rounded-full">
                Active
              </span>
            ) : (
              <span className="px-2 py-1 text-xs bg-gray-100 text-gray-600 rounded-full">
                Inactive
              </span>
            )}
          </div>
          
          {session.description && (
            <p className="text-sm text-gray-600 mb-2">{session.description}</p>
          )}
          
          <div className="flex items-center gap-4 text-sm text-gray-500">
            <div className="flex items-center gap-1">
              <Database className="w-4 h-4" />
              <span className="capitalize">{session.database_type}</span>
            </div>
            
            <div className="flex items-center gap-1">
              <Activity className="w-4 h-4" />
              <span>{session.query_count || 0} queries</span>
            </div>
            
            <div className="flex items-center gap-1">
              <Clock className="w-4 h-4" />
              <span>{formatDate(session.created_at)}</span>
            </div>
          </div>
        </div>
        
        <div className="flex items-center gap-2 ml-4">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onEdit(session);
            }}
            className="p-1 text-gray-400 hover:text-blue-600 transition-colors"
            title="Edit session"
          >
            <Edit className="w-4 h-4" />
          </button>
          
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete(session.id);
            }}
            className="p-1 text-gray-400 hover:text-red-600 transition-colors"
            title="Delete session"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
