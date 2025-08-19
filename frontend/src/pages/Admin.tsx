import React, { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { 
  Shield, 
  Database, 
  Trash2, 
  RefreshCw,
  Download,
  AlertTriangle,
  CheckCircle,
  Info,
  Loader2,
  Key
} from 'lucide-react';
import { Card, CardHeader, CardBody } from '@/components/common/Card';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { apiClient } from '@/api/client';

export const Admin: React.FC = () => {
  // Don't auto-authenticate on load to prevent issues
  const [authenticatedToken, setAuthenticatedToken] = useState('');
  const [inputToken, setInputToken] = useState('');
  const [showConfirmPurge, setShowConfirmPurge] = useState(false);
  const [showConfirmReset, setShowConfirmReset] = useState(false);
  const [authError, setAuthError] = useState('');
  
  // Check for saved token on mount
  React.useEffect(() => {
    const savedToken = localStorage.getItem('adminToken');
    if (savedToken) {
      setInputToken(savedToken);
    }
  }, []);

  // Handle token submission
  const handleTokenSubmit = async () => {
    if (!inputToken) {
      setAuthError('Please enter an admin token');
      return;
    }
    
    // Test the token with a simple request
    try {
      const response = await apiClient.get('/api/v1/admin/system-info', {
        headers: { 
          'X-Admin-Token': inputToken
        }
      });
      
      console.log('Auth successful, response:', response);
      
      // Token is valid - response is already the data from apiClient.get
      setAuthenticatedToken(inputToken);
      localStorage.setItem('adminToken', inputToken);
      setAuthError('');
      setInputToken(''); // Clear input field
    } catch (error: any) {
      console.error('Auth error:', error);
      // Check different error structures
      const errorMessage = error.response?.data?.detail || 
                          error.response?.data?.message || 
                          error.detail || 
                          error.message || 
                          'Authentication failed';
      setAuthError(errorMessage);
    }
  };

  // Handle logout
  const handleLogout = () => {
    setAuthenticatedToken('');
    setInputToken('');
    localStorage.removeItem('adminToken');
  };

  // Database stats query
  const { data: dbStats, refetch: refetchStats, error: dbStatsError, isLoading: dbStatsLoading } = useQuery({
    queryKey: ['database-stats', authenticatedToken],
    queryFn: async () => {
      if (!authenticatedToken) return null;
      const data = await apiClient.get('/api/v1/admin/database-stats', {
        headers: { 
          'X-Admin-Token': authenticatedToken
        }
      });
      console.log('Database stats data:', data);
      return data;  // apiClient.get already returns the data
    },
    enabled: !!authenticatedToken,
    retry: false,
  });

  // System info query
  const { data: systemInfo, error: systemInfoError } = useQuery({
    queryKey: ['system-info', authenticatedToken],
    queryFn: async () => {
      if (!authenticatedToken) return null;
      const data = await apiClient.get('/api/v1/admin/system-info', {
        headers: { 
          'X-Admin-Token': authenticatedToken
        }
      });
      return data;  // apiClient.get already returns the data
    },
    enabled: !!authenticatedToken,
    retry: false,
  });

  // Purge database mutation
  const purgeMutation = useMutation({
    mutationFn: async () => {
      return await apiClient.post(
        '/api/v1/admin/purge-database',
        { confirm: true },
        { headers: { 'X-Admin-Token': authenticatedToken } }
      );
    },
    onSuccess: () => {
      setShowConfirmPurge(false);
      refetchStats();
    },
  });

  // Reset database mutation
  const resetMutation = useMutation({
    mutationFn: async () => {
      return await apiClient.post(
        '/api/v1/admin/reset-database',
        { confirm: true },
        { headers: { 'X-Admin-Token': authenticatedToken } }
      );
    },
    onSuccess: () => {
      setShowConfirmReset(false);
      refetchStats();
    },
  });

  // Seed sample data mutation
  const seedMutation = useMutation({
    mutationFn: async () => {
      return await apiClient.post(
        '/api/v1/admin/seed-sample-data',
        {},
        { headers: { 'X-Admin-Token': authenticatedToken } }
      );
    },
    onSuccess: () => {
      refetchStats();
    },
  });

  const formatBytes = (bytes: number | null) => {
    if (!bytes) return 'N/A';
    const mb = bytes / (1024 * 1024);
    return `${mb.toFixed(2)} MB`;
  };

  const formatNumber = (num: number | null) => {
    if (num === null || num === undefined) return '0';
    return num.toLocaleString();
  };

  if (!authenticatedToken) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Admin Panel</h1>
          <p className="text-text-secondary mt-1">System administration and database management</p>
        </div>

        <Card>
          <CardHeader 
            title="Authentication Required" 
            subtitle="Enter admin token to access admin functions"
            icon={<Key className="w-5 h-5" />}
          />
          <CardBody>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-text-secondary mb-2">
                  Admin Token
                </label>
                <div className="flex gap-2">
                  <input
                    type="password"
                    className="flex-1 px-4 py-2 bg-bg-secondary border border-border-primary rounded-lg text-text-primary focus:outline-none focus:border-accent-primary"
                    placeholder="Enter admin token"
                    value={inputToken}
                    onChange={(e) => setInputToken(e.target.value)}
                    onKeyPress={(e) => {
                      if (e.key === 'Enter') {
                        handleTokenSubmit();
                      }
                    }}
                  />
                  <Button
                    variant="primary"
                    onClick={handleTokenSubmit}
                  >
                    Authenticate
                  </Button>
                </div>
                {authError && (
                  <p className="mt-2 text-sm text-accent-danger">
                    {authError}
                  </p>
                )}
                <p className="mt-2 text-xs text-text-tertiary">
                  Default token: <code className="bg-bg-secondary px-1 py-0.5 rounded">nfl-admin-2024</code>
                </p>
              </div>
            </div>
          </CardBody>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Admin Panel</h1>
          <p className="text-text-secondary mt-1">System administration and database management</p>
        </div>
        <Button 
          variant="ghost" 
          size="sm"
          onClick={handleLogout}
        >
          Logout
        </Button>
      </div>

      {/* Database Statistics */}
      <Card>
        <CardHeader 
          title="Database Statistics" 
          subtitle="Current database state and record counts"
          icon={<Database className="w-5 h-5" />}
        />
        <CardBody>
          {dbStatsError ? (
            <div className="text-center py-8 text-accent-danger">
              <AlertTriangle className="w-8 h-8 mx-auto mb-2" />
              <p>Failed to load database statistics</p>
              <p className="text-sm mt-1">{(dbStatsError as any)?.message || 'Unknown error'}</p>
              <Button variant="secondary" size="sm" onClick={() => refetchStats()} className="mt-4">
                Retry
              </Button>
            </div>
          ) : dbStatsLoading ? (
            <div className="text-center py-8 text-text-secondary">
              <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2" />
              Loading database statistics...
            </div>
          ) : dbStats ? (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
              {Object.entries(dbStats.tables || {}).filter(([table]) => table !== 'database_size_bytes' && table !== 'database_size_mb').map(([table, stats]: [string, any]) => (
                <div key={table} className="text-center p-3 bg-bg-secondary rounded-lg">
                  <p className="text-2xl font-semibold text-text-primary">
                    {formatNumber(stats.count)}
                  </p>
                  <p className="text-xs text-text-secondary mt-1">
                    {table.replace(/_/g, ' ')}
                  </p>
                </div>
              ))}
              {dbStats.database_size_mb && (
                <div className="text-center p-3 bg-bg-secondary rounded-lg">
                  <p className="text-2xl font-semibold text-text-primary">
                    {dbStats.database_size_mb} MB
                  </p>
                  <p className="text-xs text-text-secondary mt-1">
                    Database Size
                  </p>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-8 text-text-secondary">
              <Database className="w-8 h-8 mx-auto mb-2 opacity-30" />
              <p>No statistics available</p>
            </div>
          )}
        </CardBody>
      </Card>

      {/* Danger Zone */}
      <Card className="border-accent-danger">
        <CardHeader 
          title="Danger Zone" 
          subtitle="Destructive database operations - use with caution"
          icon={<AlertTriangle className="w-5 h-5 text-accent-danger" />}
        />
        <CardBody>
          <div className="space-y-4">
            {/* Purge Database */}
            <div className="flex items-center justify-between p-4 bg-bg-secondary rounded-lg">
              <div>
                <h3 className="font-medium text-text-primary">Purge Database</h3>
                <p className="text-sm text-text-secondary mt-1">
                  Delete all data from all tables but keep the schema
                </p>
              </div>
              {showConfirmPurge ? (
                <div className="flex gap-2">
                  <Button
                    variant="danger"
                    size="sm"
                    onClick={() => purgeMutation.mutate()}
                    disabled={purgeMutation.isPending}
                    icon={purgeMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
                  >
                    {purgeMutation.isPending ? 'Purging...' : 'Confirm Purge'}
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setShowConfirmPurge(false)}
                    disabled={purgeMutation.isPending}
                  >
                    Cancel
                  </Button>
                </div>
              ) : (
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => setShowConfirmPurge(true)}
                  icon={<Trash2 className="w-4 h-4" />}
                >
                  Purge Data
                </Button>
              )}
            </div>

            {/* Reset Database */}
            <div className="flex items-center justify-between p-4 bg-bg-secondary rounded-lg">
              <div>
                <h3 className="font-medium text-text-primary">Reset Database</h3>
                <p className="text-sm text-text-secondary mt-1">
                  Drop and recreate all tables (complete reset)
                </p>
              </div>
              {showConfirmReset ? (
                <div className="flex gap-2">
                  <Button
                    variant="danger"
                    size="sm"
                    onClick={() => resetMutation.mutate()}
                    disabled={resetMutation.isPending}
                    icon={resetMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
                  >
                    {resetMutation.isPending ? 'Resetting...' : 'Confirm Reset'}
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setShowConfirmReset(false)}
                    disabled={resetMutation.isPending}
                  >
                    Cancel
                  </Button>
                </div>
              ) : (
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => setShowConfirmReset(true)}
                  icon={<RefreshCw className="w-4 h-4" />}
                >
                  Reset Database
                </Button>
              )}
            </div>
          </div>
        </CardBody>
      </Card>

      {/* Data Management */}
      <Card>
        <CardHeader 
          title="Data Management" 
          subtitle="Import and export operations"
          icon={<Download className="w-5 h-5" />}
        />
        <CardBody>
          <div className="space-y-4">
            {/* Seed Sample Data */}
            <div className="flex items-center justify-between p-4 bg-bg-secondary rounded-lg">
              <div>
                <h3 className="font-medium text-text-primary">Seed Sample Data</h3>
                <p className="text-sm text-text-secondary mt-1">
                  Populate database with sample teams, players, and games for testing
                </p>
              </div>
              <Button
                variant="primary"
                size="sm"
                onClick={() => seedMutation.mutate()}
                disabled={seedMutation.isPending}
                icon={seedMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
              >
                {seedMutation.isPending ? 'Seeding...' : 'Seed Data'}
              </Button>
            </div>
          </div>
        </CardBody>
      </Card>

      {/* System Information */}
      {systemInfo && (
        <Card>
          <CardHeader 
            title="System Information" 
            subtitle="Configuration and environment details"
            icon={<Info className="w-5 h-5" />}
          />
          <CardBody>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <h3 className="font-medium text-text-primary mb-3">Configuration</h3>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-text-secondary">API Host</span>
                    <span className="text-text-primary font-mono">
                      {systemInfo.configuration?.api_host}:{systemInfo.configuration?.api_port}
                    </span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-text-secondary">Log Level</span>
                    <span className="text-text-primary">{systemInfo.configuration?.log_level}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-text-secondary">Default Season</span>
                    <span className="text-text-primary">{systemInfo.configuration?.default_season}</span>
                  </div>
                </div>
              </div>
              <div>
                <h3 className="font-medium text-text-primary mb-3">Features</h3>
                <div className="space-y-2">
                  {Object.entries(systemInfo.features || {}).map(([feature, enabled]) => (
                    <div key={feature} className="flex justify-between text-sm">
                      <span className="text-text-secondary">
                        {feature.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                      </span>
                      <Badge variant={enabled ? 'success' : 'default'} size="sm">
                        {enabled ? 'Enabled' : 'Disabled'}
                      </Badge>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </CardBody>
        </Card>
      )}

      {/* Status Messages */}
      {purgeMutation.isSuccess && (
        <div className="flex items-center gap-2 p-4 bg-accent-success/10 border border-accent-success/30 rounded-lg">
          <CheckCircle className="w-5 h-5 text-accent-success" />
          <span className="text-text-primary">Database purged successfully</span>
        </div>
      )}
      {resetMutation.isSuccess && (
        <div className="flex items-center gap-2 p-4 bg-accent-success/10 border border-accent-success/30 rounded-lg">
          <CheckCircle className="w-5 h-5 text-accent-success" />
          <span className="text-text-primary">Database reset successfully</span>
        </div>
      )}
      {seedMutation.isSuccess && (
        <div className="flex items-center gap-2 p-4 bg-accent-success/10 border border-accent-success/30 rounded-lg">
          <CheckCircle className="w-5 h-5 text-accent-success" />
          <span className="text-text-primary">Sample data seeded successfully</span>
        </div>
      )}
    </div>
  );
};