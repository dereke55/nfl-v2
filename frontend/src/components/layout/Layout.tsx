import React from 'react';
import { Outlet } from 'react-router-dom';
import { Header } from './Header';
import { Sidebar } from './Sidebar';
import { useUIStore } from '@/stores/uiStore';
import { cn } from '@/utils/cn';

export const Layout: React.FC = () => {
  const { sidebarOpen, sidebarCollapsed } = useUIStore();

  return (
    <div className="min-h-screen bg-bg-primary">
      <Sidebar />
      
      <div 
        className={cn(
          'transition-all duration-300',
          sidebarOpen ? (sidebarCollapsed ? 'ml-16' : 'ml-64') : 'ml-0'
        )}
      >
        <Header />
        
        <main className="p-6 min-h-[calc(100vh-4rem)]">
          <Outlet />
        </main>
      </div>

      {/* Notifications Container */}
      <NotificationContainer />
    </div>
  );
};

const NotificationContainer: React.FC = () => {
  const { notifications, removeNotification } = useUIStore();

  return (
    <div className="fixed top-20 right-4 z-50 space-y-2 max-w-sm">
      {notifications.map((notification) => (
        <div
          key={notification.id}
          className={cn(
            'p-4 rounded-lg shadow-lg border animate-in slide-in-from-right',
            'bg-bg-secondary border-border-primary',
            {
              'border-l-4 border-l-accent-success': notification.type === 'success',
              'border-l-4 border-l-accent-danger': notification.type === 'error',
              'border-l-4 border-l-accent-warning': notification.type === 'warning',
              'border-l-4 border-l-accent-primary': notification.type === 'info',
            }
          )}
        >
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <h4 className="font-medium text-text-primary">{notification.title}</h4>
              {notification.message && (
                <p className="text-sm text-text-secondary mt-1">{notification.message}</p>
              )}
            </div>
            <button
              onClick={() => removeNotification(notification.id)}
              className="ml-4 text-text-tertiary hover:text-text-primary"
            >
              ×
            </button>
          </div>
        </div>
      ))}
    </div>
  );
};