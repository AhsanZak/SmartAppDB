import { useState } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { useAuthStore } from '@/features/auth/store/authStore';
import { Database, Home, LogOut, Brain, ChevronLeft, ChevronRight, Users, MessageSquare } from 'lucide-react';

export default function DashboardLayout() {
  const { user, logout } = useAuthStore();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [isHovered, setIsHovered] = useState(false);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });
  const [activeTooltip, setActiveTooltip] = useState<string | null>(null);

  const handleMouseMove = (e: React.MouseEvent, label: string) => {
    setTooltipPos({ x: e.clientX, y: e.clientY });
    setActiveTooltip(label);
  };

  const handleMouseLeave = () => {
    setActiveTooltip(null);
  };

  const navItems = [
    { to: '/', icon: Home, label: 'الرئيسية' },
    { to: '/knowledge-bases', icon: Database, label: 'القواعد المعرفية' },
    { to: '/chat-database', icon: MessageSquare, label: 'محادثة قاعدة البيانات' },
    { to: '/models', icon: Brain, label: 'نماذج AI' },
    ...(user?.role === 'ADMIN' ? [
      { to: '/admin/users', icon: Users, label: 'المستخدمون' },
    ] : []),
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 via-white to-gray-50 dark:from-gray-900 dark:via-gray-900 dark:to-gray-800" dir="rtl">
      {/* Global Tooltip */}
      {activeTooltip && (
        <div
          className="fixed pointer-events-none z-[9999] whitespace-nowrap"
          style={{
            right: `${window.innerWidth - tooltipPos.x + 15}px`,
            top: `${tooltipPos.y - 10}px`,
          }}
        >
          <div className="bg-gray-900 dark:bg-gray-800 text-white text-xs px-2 py-1 rounded shadow-lg">
            {activeTooltip}
          </div>
        </div>
      )}

      {/* Sidebar - Collapsible with gradient background */}
      <aside 
        className={`fixed inset-y-0 right-0 z-50 ${collapsed ? 'w-20' : 'w-64'} bg-gradient-to-b from-primary-50 via-white to-blue-50 dark:from-gray-800 dark:via-gray-800 dark:to-gray-900 border-l border-primary-100 dark:border-gray-700 transition-all duration-300 shadow-2xl`}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
      >
        <div className="flex flex-col h-full relative">
          {/* Collapse/Expand Button - Fixed on border */}
          {isHovered && (
            <button
              onClick={() => setCollapsed(!collapsed)}
              onMouseMove={(e) => handleMouseMove(e, collapsed ? 'فتح القائمة' : 'طي القائمة')}
              onMouseLeave={handleMouseLeave}
              className="absolute top-6 -left-3 z-50 w-6 h-6 rounded-full bg-white dark:bg-gray-800 shadow-md border border-gray-300 dark:border-gray-600 flex items-center justify-center hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
            >
              {collapsed ? (
                <ChevronLeft className="w-3 h-3" />
              ) : (
                <ChevronRight className="w-3 h-3" />
              )}
            </button>
          )}

          {/* Logo */}
          <div className="p-4 border-b border-primary-100 dark:border-gray-700 flex items-center justify-center bg-white/50 dark:bg-gray-800/50 relative">
            {collapsed ? (
              <img src="/logo.svg" alt="Smart Mijharr" className="w-13 h-13" />
            ) : (
              <div className="flex items-center gap-5">
                <img src="/logo.svg" alt="Smart Mijharr" className="w-12 h-12" />
                <div>
                  <h1 className="text-lg font-bold bg-gradient-to-r from-primary-600 to-blue-600 bg-clip-text text-transparent">
                    Smart Mijharr
                  </h1>
                  <p className="text-xs text-gray-600 dark:text-gray-400 mt-0.5">نظام إدارة المعرفة الذكي</p>
                </div>
              </div>
            )}
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-4 py-3 space-y-1">
            {navItems.map((item) => {
              const isActive = item.to === '/' 
                ? location.pathname === '/' 
                : location.pathname === item.to || location.pathname.startsWith(item.to + '/');
              
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  onMouseMove={collapsed ? (e) => handleMouseMove(e, item.label) : undefined}
                  onMouseLeave={collapsed ? handleMouseLeave : undefined}
                  className={`flex items-center ${collapsed ? 'justify-center' : 'gap-3'} px-4 py-2.5 rounded-xl transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-primary-50 to-primary-100 dark:from-primary-900/30 dark:to-primary-800/20 text-primary-700 dark:text-primary-300 shadow-md'
                      : 'text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-700/50'
                  }`}
                >
                  <div className={`${
                    isActive
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-400 hover:bg-primary-600 hover:text-white'
                  } p-2 rounded-lg transition-colors`}>
                    <item.icon className="w-5 h-5" />
                  </div>
                  {!collapsed && <span className="font-medium">{item.label}</span>}
                </Link>
              );
            })}
          </nav>

          {/* User */}
          <div className="p-4 border-t border-primary-100 dark:border-gray-700 flex items-center justify-between bg-white/50 dark:bg-gray-800/50">
            {collapsed ? (
              <button
                onClick={logout}
                onMouseMove={(e) => handleMouseMove(e, 'تسجيل الخروج')}
                onMouseLeave={handleMouseLeave}
                className="w-full p-2 text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-xl transition-colors flex items-center justify-center"
              >
                <LogOut className="w-5 h-5" />
              </button>
            ) : (
              <>
                <div className="flex items-center gap-2.5 flex-1 min-w-0">
                  <div className="w-9 h-9 rounded-full bg-gradient-to-br from-primary-500 to-blue-600 flex items-center justify-center text-white font-bold shadow-lg text-sm">
                    {user?.first_name?.[0]}{user?.last_name?.[0]}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-semibold text-gray-900 dark:text-white truncate">
                      {user?.first_name} {user?.last_name}
                    </p>
                    <p className="text-xs text-gray-600 dark:text-gray-400 truncate">{user?.email}</p>
                  </div>
                </div>
                <button
                  onClick={logout}
                  onMouseMove={(e) => handleMouseMove(e, 'تسجيل الخروج')}
                  onMouseLeave={handleMouseLeave}
                  className="p-2 text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors flex-shrink-0"
                >
                  <LogOut className="w-5 h-5" />
                </button>
              </>
            )}
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className={`${collapsed ? 'mr-20' : 'mr-64'} min-h-screen transition-all duration-300`}>
        <div className="p-4 pr-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
