import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  Home, 
  Users, 
  Shield, 
  Calendar,
  Globe,
  History,
  ChevronLeft,
  ChevronRight,
  Settings,
  BarChart3,
  ShieldCheck,
  Link
} from 'lucide-react';
import { cn } from '@/utils/cn';
import { useUIStore } from '@/stores/uiStore';

interface NavItem {
  label: string;
  path: string;
  icon: React.ReactNode;
  badge?: number;
}

const navItems: NavItem[] = [
  { label: 'Dashboard', path: '/', icon: <Home className="w-5 h-5" /> },
  { label: 'Teams', path: '/teams', icon: <Shield className="w-5 h-5" /> },
  { label: 'Players', path: '/players', icon: <Users className="w-5 h-5" /> },
  { label: 'Games', path: '/games', icon: <Calendar className="w-5 h-5" /> },
  { label: 'Fetcher', path: '/fetcher', icon: <Globe className="w-5 h-5" /> },
  { label: 'All URLs', path: '/all-urls', icon: <Link className="w-5 h-5" /> },
  { label: 'Audit Trail', path: '/audit', icon: <History className="w-5 h-5" /> },
  { label: 'Analytics', path: '/analytics', icon: <BarChart3 className="w-5 h-5" /> },
];

export const Sidebar: React.FC = () => {
  const { sidebarOpen, sidebarCollapsed, toggleSidebarCollapsed } = useUIStore();

  if (!sidebarOpen) return null;

  return (
    <aside 
      className={cn(
        'fixed left-0 top-0 h-full bg-bg-secondary border-r border-border-primary',
        'transition-all duration-300 z-40',
        sidebarCollapsed ? 'w-16' : 'w-64'
      )}
    >
      {/* Logo */}
      <div className="h-16 flex items-center justify-between px-4 border-b border-border-primary">
        {!sidebarCollapsed && (
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-accent-primary rounded-lg flex items-center justify-center">
              <span className="text-white font-bold">N</span>
            </div>
            <span className="text-lg font-semibold text-text-primary">NFL Analyzer</span>
          </div>
        )}
        <button
          onClick={toggleSidebarCollapsed}
          className="p-1 hover:bg-bg-tertiary rounded-md transition-colors"
        >
          {sidebarCollapsed ? (
            <ChevronRight className="w-5 h-5 text-text-secondary" />
          ) : (
            <ChevronLeft className="w-5 h-5 text-text-secondary" />
          )}
        </button>
      </div>

      {/* Navigation */}
      <nav className="p-4 space-y-2">
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 px-3 py-2 rounded-md transition-all duration-200',
                'hover:bg-bg-tertiary hover:text-text-primary',
                isActive 
                  ? 'bg-accent-primary/20 text-accent-primary' 
                  : 'text-text-secondary',
                sidebarCollapsed && 'justify-center'
              )
            }
          >
            {item.icon}
            {!sidebarCollapsed && (
              <>
                <span className="flex-1">{item.label}</span>
                {item.badge && (
                  <span className="px-2 py-0.5 text-xs bg-accent-primary rounded-full text-white">
                    {item.badge}
                  </span>
                )}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Settings at bottom */}
      <div className="absolute bottom-0 w-full p-4 border-t border-border-primary space-y-2">
        <NavLink
          to="/admin"
          className={({ isActive }) =>
            cn(
              'flex items-center gap-3 px-3 py-2 rounded-md transition-all duration-200',
              'hover:bg-bg-tertiary hover:text-text-primary',
              isActive 
                ? 'bg-accent-primary/20 text-accent-primary' 
                : 'text-text-secondary',
              sidebarCollapsed && 'justify-center'
            )
          }
        >
          <ShieldCheck className="w-5 h-5" />
          {!sidebarCollapsed && <span>Admin</span>}
        </NavLink>
        <NavLink
          to="/settings"
          className={({ isActive }) =>
            cn(
              'flex items-center gap-3 px-3 py-2 rounded-md transition-all duration-200',
              'hover:bg-bg-tertiary hover:text-text-primary',
              isActive 
                ? 'bg-accent-primary/20 text-accent-primary' 
                : 'text-text-secondary',
              sidebarCollapsed && 'justify-center'
            )
          }
        >
          <Settings className="w-5 h-5" />
          {!sidebarCollapsed && <span>Settings</span>}
        </NavLink>
      </div>
    </aside>
  );
};