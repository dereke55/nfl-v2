import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { History, GitBranch, CheckCircle, XCircle, AlertCircle, Loader2 } from 'lucide-react';
import { Card, CardHeader, CardBody } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { apiClient } from '@/api/client';

export const Audit: React.FC = () => {
  const [entityFilter, setEntityFilter] = useState<string>('');
  const [operationFilter, setOperationFilter] = useState<string>('');
  const [hoursFilter, setHoursFilter] = useState<number>(24);

  // Fetch audit trail data
  const { data: auditData, isLoading, refetch } = useQuery({
    queryKey: ['audit-trail', entityFilter, operationFilter, hoursFilter],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (entityFilter) params.append('entity_type', entityFilter);
      if (operationFilter) params.append('operation', operationFilter);
      params.append('hours', hoursFilter.toString());
      params.append('limit', '100');
      
      const response = await apiClient.get(`/api/v1/audit/trail?${params}`);
      return response.data;
    },
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  // Fetch audit statistics
  const { data: statistics } = useQuery({
    queryKey: ['audit-statistics'],
    queryFn: async () => {
      const response = await apiClient.get('/api/v1/audit/statistics?days=7');
      return response.data;
    },
  });

  // Fetch conflicts
  const { data: conflicts } = useQuery({
    queryKey: ['audit-conflicts'],
    queryFn: async () => {
      const response = await apiClient.get('/api/v1/audit/conflicts');
      return response.data;
    },
  });

  const getOperationIcon = (operation: string, hasConflict: boolean) => {
    if (hasConflict) {
      return <AlertCircle className="w-5 h-5 text-accent-warning" />;
    }
    switch (operation) {
      case 'create':
        return <CheckCircle className="w-5 h-5 text-accent-success" />;
      case 'update':
        return <GitBranch className="w-5 h-5 text-accent-primary" />;
      case 'delete':
        return <XCircle className="w-5 h-5 text-accent-danger" />;
      default:
        return <History className="w-5 h-5 text-text-secondary" />;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Audit Trail</h1>
          <p className="text-text-secondary mt-1">Track data changes and resolve conflicts</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => refetch()}>
            Refresh
          </Button>
          {conflicts && conflicts.length > 0 && (
            <Button variant="primary">
              Resolve Conflicts ({conflicts.length})
            </Button>
          )}
        </div>
      </div>

      {/* Statistics Summary */}
      {statistics && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardBody>
              <div className="text-center">
                <p className="text-2xl font-semibold text-text-primary">
                  {statistics.total_changes || 0}
                </p>
                <p className="text-sm text-text-secondary mt-1">
                  Total Changes (7 days)
                </p>
              </div>
            </CardBody>
          </Card>
          <Card>
            <CardBody>
              <div className="text-center">
                <p className="text-2xl font-semibold text-accent-success">
                  {(statistics.by_entity?.teams?.created || 0) + 
                   (statistics.by_entity?.players?.created || 0) + 
                   (statistics.by_entity?.games?.created || 0)}
                </p>
                <p className="text-sm text-text-secondary mt-1">
                  Records Created
                </p>
              </div>
            </CardBody>
          </Card>
          <Card>
            <CardBody>
              <div className="text-center">
                <p className="text-2xl font-semibold text-accent-primary">
                  {(statistics.by_entity?.teams?.updated || 0) + 
                   (statistics.by_entity?.players?.updated || 0) + 
                   (statistics.by_entity?.games?.updated || 0)}
                </p>
                <p className="text-sm text-text-secondary mt-1">
                  Records Updated
                </p>
              </div>
            </CardBody>
          </Card>
          <Card>
            <CardBody>
              <div className="text-center">
                <p className="text-2xl font-semibold text-accent-warning">
                  {statistics.conflicts?.pending || 0}
                </p>
                <p className="text-sm text-text-secondary mt-1">
                  Pending Conflicts
                </p>
              </div>
            </CardBody>
          </Card>
        </div>
      )}

      {/* Filters */}
      <Card>
        <CardBody>
          <div className="flex gap-4">
            <select 
              className="px-4 py-2 bg-bg-primary border border-border-primary rounded-md text-text-primary"
              value={entityFilter}
              onChange={(e) => setEntityFilter(e.target.value)}
            >
              <option value="">All Entities</option>
              <option value="Team">Teams</option>
              <option value="Player">Players</option>
              <option value="Game">Games</option>
            </select>
            <select 
              className="px-4 py-2 bg-bg-primary border border-border-primary rounded-md text-text-primary"
              value={operationFilter}
              onChange={(e) => setOperationFilter(e.target.value)}
            >
              <option value="">All Operations</option>
              <option value="create">Create</option>
              <option value="update">Update</option>
              <option value="delete">Delete</option>
            </select>
            <select 
              className="px-4 py-2 bg-bg-primary border border-border-primary rounded-md text-text-primary"
              value={hoursFilter}
              onChange={(e) => setHoursFilter(Number(e.target.value))}
            >
              <option value="24">Last 24 Hours</option>
              <option value="168">Last 7 Days</option>
              <option value="720">Last 30 Days</option>
              <option value="8760">All Time</option>
            </select>
          </div>
        </CardBody>
      </Card>

      {/* Audit Timeline */}
      <Card>
        <CardHeader title="Change History" subtitle="Data modifications from the database" />
        <CardBody>
          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <div className="text-center">
                <Loader2 className="w-8 h-8 animate-spin text-accent-primary mx-auto mb-2" />
                <p className="text-text-secondary">Loading audit trail...</p>
              </div>
            </div>
          ) : auditData && auditData.length > 0 ? (
            <div className="space-y-4">
              {auditData.map((audit: any) => (
                <div key={audit.id} className="flex items-start gap-4 p-4 bg-bg-primary rounded-lg">
                  <div className="mt-1">
                    {getOperationIcon(audit.operation, audit.conflict)}
                  </div>
                  
                  <div className="flex-1">
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-text-primary">{audit.entity_name}</span>
                          <Badge variant="default" size="sm">{audit.entity}</Badge>
                          {audit.conflict && <Badge variant="warning" size="sm">Conflict</Badge>}
                        </div>
                        <p className="text-sm text-text-secondary mt-1">
                          {audit.field ? (
                            <>Field <span className="font-mono text-accent-primary">{audit.field}</span> {audit.operation}d</>
                          ) : (
                            <>Record {audit.operation}d</>
                          )}
                        </p>
                        {audit.old_value !== audit.new_value && audit.old_value && audit.new_value && (
                          <div className="mt-2 p-2 bg-bg-secondary rounded text-sm">
                            <span className="text-accent-danger line-through">{audit.old_value}</span>
                            {' → '}
                            <span className="text-accent-success">{audit.new_value}</span>
                          </div>
                        )}
                      </div>
                      
                      <div className="text-right">
                        <p className="text-xs text-text-tertiary">
                          {new Date(audit.timestamp).toLocaleString()}
                        </p>
                        <p className="text-xs text-text-tertiary mt-1">
                          Source: {audit.source}
                        </p>
                        <p className="text-xs text-text-tertiary">
                          Confidence: {(audit.confidence * 100).toFixed(0)}%
                        </p>
                      </div>
                    </div>
                    
                    {audit.conflict && (
                      <div className="mt-3 flex gap-2">
                        <Button size="sm" variant="primary">Accept This</Button>
                        <Button size="sm" variant="secondary">Keep Current</Button>
                        <Button size="sm" variant="ghost">View Details</Button>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12 text-text-secondary">
              <History className="w-12 h-12 mx-auto mb-3 opacity-30" />
              <p>No audit trail entries found</p>
              <p className="text-sm mt-2">
                {entityFilter || operationFilter ? 
                  'Try adjusting your filters' : 
                  'Data changes will appear here when records are created or modified'}
              </p>
            </div>
          )}
        </CardBody>
      </Card>
    </div>
  );
};