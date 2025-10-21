import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from '@/features/auth/store/authStore';

// Auth Pages
import LoginPage from '@/features/auth/pages/LoginPage';

// Main Pages
import DashboardLayout from '@/features/dashboard/components/DashboardLayout';
import DashboardPage from '@/features/dashboard/pages/DashboardPage';

// Knowledge Bases Pages
import KnowledgeBasesPage from '@/features/knowledge-bases/pages/KnowledgeBasesPage';
import KnowledgeBaseDetailPage from '@/features/knowledge-bases/pages/KnowledgeBaseDetailPage';

// Chat Pages
import ChatPage from '@/features/chat/pages/ChatPage';

// Models Pages
import ModelsPage from '@/features/models/pages/ModelsPage';
import UsersAdminPage from '@/features/users/pages/UsersAdminPage';

// Chat Database Pages
import { DatabaseChatPage } from '@/features/chat-database';

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuthStore();
  
  // Show loading while checking auth
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }
  
  return isAuthenticated ? <>{children}</> : <Navigate to="/login" />;
}

function AppRoutes() {
  return (
    <Routes>
      {/* Public Routes */}
      <Route path="/login" element={<LoginPage />} />
      {/* Registration disabled - admin only */}

      {/* Private Routes */}
      <Route
        path="/"
        element={
          <PrivateRoute>
            <DashboardLayout />
          </PrivateRoute>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="knowledge-bases" element={<KnowledgeBasesPage />} />
        <Route path="knowledge-bases/:id" element={<KnowledgeBaseDetailPage />} />
        <Route path="knowledge-bases/:id/chat" element={<ChatPage />} />
        <Route path="chat-database" element={<DatabaseChatPage />} />
        <Route path="models" element={<ModelsPage />} />
        <Route path="admin/users" element={<UsersAdminPage />} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" />} />
    </Routes>
  );
}

export default AppRoutes;

