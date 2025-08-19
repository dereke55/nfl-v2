import React from 'react';
import { Menu, Bell, Search, RefreshCw, User } from 'lucide-react';
import { useUIStore } from '@/stores/uiStore';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { cn } from '@/utils/cn';

export const Header: React.FC = () => {
  const { toggleSidebar, notifications } = useUIStore();
  const unreadCount = notifications.length;

  return (
    <header className="h-16 bg-bg-secondary border-b border-border-primary flex items-center justify-between px-6">
      <div className="flex items-center gap-4">
        <button
          onClick={toggleSidebar}
          className="p-2 hover:bg-bg-tertiary rounded-md transition-colors lg:hidden"
        >
          <Menu className="w-5 h-5 text-text-secondary" />
        </button>
        
        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-tertiary" />
          <input
            type="text"
            placeholder="Search..."
            className={cn(
              'w-64 pl-10 pr-4 py-2 bg-bg-primary border border-border-primary rounded-md',
              'text-text-primary placeholder-text-tertiary',
              'focus:outline-none focus:ring-2 focus:ring-accent-primary focus:border-transparent',
              'hidden sm:block'
            )}
          />
        </div>
      </div>

      <div className="flex items-center gap-3">
        {/* Sync Status */}
        <Button
          variant="ghost"
          size="sm"
          icon={<RefreshCw className="w-4 h-4" />}
        >
          <span className="hidden sm:inline">Sync</span>
        </Button>

        {/* Notifications */}
        <button className="relative p-2 hover:bg-bg-tertiary rounded-md transition-colors">
          <Bell className="w-5 h-5 text-text-secondary" />
          {unreadCount > 0 && (
            <span className="absolute top-1 right-1 w-2 h-2 bg-accent-danger rounded-full" />
          )}
        </button>

        {/* User Menu */}
        <div className="flex items-center gap-2 pl-3 border-l border-border-primary">
          <button className="flex items-center gap-2 p-2 hover:bg-bg-tertiary rounded-md transition-colors">
            <div className="w-8 h-8 bg-accent-primary/20 rounded-full flex items-center justify-center">
              <User className="w-4 h-4 text-accent-primary" />
            </div>
            <span className="text-sm text-text-primary hidden sm:inline">Admin</span>
          </button>
        </div>
      </div>
    </header>
  );
};