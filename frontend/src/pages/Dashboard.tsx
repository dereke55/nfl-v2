import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { 
  Users, 
  Shield, 
  Calendar, 
  TrendingUp,
  Clock,
  AlertCircle,
  CheckCircle,
  Activity
} from 'lucide-react';
import { Card, CardHeader, CardBody } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { apiClient } from '@/api/client';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';


const StatCard: React.FC<{
  title: string;
  value: string | number;
  icon: React.ReactNode;
  trend?: number;
  color?: string;
}> = ({ title, value, icon, trend, color = 'text-accent-primary' }) => {
  return (
    <Card>
      <CardBody>
        <div className="flex items-start justify-between">
          <div>
            <p className="text-sm text-text-secondary">{title}</p>
            <p className="text-2xl font-semibold text-text-primary mt-1">{value}</p>
            {trend !== undefined && (
              <p className={`text-sm mt-2 ${trend > 0 ? 'text-accent-success' : 'text-accent-danger'}`}>
                {trend > 0 ? '↑' : '↓'} {Math.abs(trend)}%
              </p>
            )}
          </div>
          <div className={`p-3 rounded-lg bg-bg-tertiary ${color}`}>
            {icon}
          </div>
        </div>
      </CardBody>
    </Card>
  );
};

export const Dashboard: React.FC = () => {
  const { data: stats, isLoading, error: statsError } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: async () => {
      const data = await apiClient.get('/api/v1/stats/overview');
      console.log('Dashboard stats:', data);
      return data;
    },
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  const { data: activityData } = useQuery({
    queryKey: ['activity-stats'],
    queryFn: async () => {
      const data = await apiClient.get('/api/v1/stats/activity');
      console.log('Activity data:', data);
      return data;
    },
    refetchInterval: 60000, // Refresh every minute
  });

  const { data: healthData } = useQuery({
    queryKey: ['health-stats'],
    queryFn: async () => {
      const data = await apiClient.get('/api/v1/stats/health');
      console.log('Health data:', data);
      return data;
    },
    refetchInterval: 30000,
  });

  const { data: recentActivity } = useQuery({
    queryKey: ['recent-activity'],
    queryFn: async () => {
      const data = await apiClient.get('/api/v1/stats/recent-activity');
      console.log('Recent activity:', data);
      return data;
    },
    refetchInterval: 30000,
  });

  // Debug logging
  console.log('Dashboard render - stats:', stats);
  console.log('Dashboard render - activityData:', activityData);
  console.log('Dashboard render - healthData:', healthData);
  console.log('Dashboard render - recentActivity:', recentActivity);

  if (statsError) {
    console.error('Stats error:', statsError);
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Dashboard</h1>
          <p className="text-text-secondary mt-1">System overview and analytics</p>
        </div>
        <Button variant="primary" icon={<Activity className="w-4 h-4" />}>
          View Live Feed
        </Button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="Total Teams"
          value={stats?.totalTeams || 0}
          icon={<Shield className="w-5 h-5" />}
          color="text-blue-500"
        />
        <StatCard
          title="Total Players"
          value={stats?.totalPlayers || 0}
          icon={<Users className="w-5 h-5" />}
          trend={5.2}
          color="text-green-500"
        />
        <StatCard
          title="Total Games"
          value={stats?.totalGames || 0}
          icon={<Calendar className="w-5 h-5" />}
          color="text-purple-500"
        />
        <StatCard
          title="Fetch Queue"
          value={stats?.fetchQueueSize || 0}
          icon={<Clock className="w-5 h-5" />}
          color="text-orange-500"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Fetch Trend Chart */}
        <Card>
          <CardHeader title="Fetch Activity" subtitle="Last 24 hours" />
          <CardBody>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={activityData?.data || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#262626" />
                <XAxis dataKey="time" stroke="#6b6b6b" />
                <YAxis stroke="#6b6b6b" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#141414',
                    border: '1px solid #262626',
                    borderRadius: '8px',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="games"
                  stackId="1"
                  stroke="#10b981"
                  fill="#10b981"
                  fillOpacity={0.3}
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardBody>
        </Card>

        {/* System Health */}
        <Card>
          <CardHeader title="System Health" subtitle={healthData?.overall === 'operational' ? 'All systems operational' : 'Issues detected'} />
          <CardBody>
            <div className="space-y-4">
              {healthData?.checks?.map((check: any, index: number) => (
                <div key={index} className="flex items-center justify-between py-3 border-b border-border-primary last:border-b-0">
                  <div className="flex items-center gap-3">
                    {check.status === 'operational' ? (
                      <CheckCircle className="w-5 h-5 text-accent-success" />
                    ) : check.status === 'warning' ? (
                      <AlertCircle className="w-5 h-5 text-accent-warning" />
                    ) : (
                      <AlertCircle className="w-5 h-5 text-accent-danger" />
                    )}
                    <span className="text-text-primary">{check.component}</span>
                  </div>
                  <Badge 
                    variant={check.status === 'operational' ? 'success' : check.status === 'warning' ? 'warning' : 'danger'}
                  >
                    {check.message}
                  </Badge>
                </div>
              )) || (
                <div className="text-center text-text-secondary py-4">
                  Loading health data...
                </div>
              )}
            </div>
          </CardBody>
        </Card>
      </div>

      {/* Recent Activity */}
      <Card>
        <CardHeader 
          title="Recent Activity" 
          subtitle="Latest system events"
          action={<Button variant="ghost" size="sm">View All</Button>}
        />
        <CardBody>
          <div className="space-y-3">
            {(recentActivity || []).map((activity: any, index: number) => (
              <div key={index} className="flex items-start gap-3 py-2">
                <div className={`mt-1 w-2 h-2 rounded-full ${
                  activity.type === 'success' ? 'bg-accent-success' :
                  activity.type === 'warning' ? 'bg-accent-warning' :
                  activity.type === 'error' ? 'bg-accent-danger' :
                  'bg-accent-primary'
                }`} />
                <div className="flex-1">
                  <p className="text-text-primary">{activity.message}</p>
                  <p className="text-xs text-text-tertiary mt-1">
                    {activity.timestamp ? new Date(activity.timestamp).toLocaleString() : 'Unknown'}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </CardBody>
      </Card>
    </div>
  );
};