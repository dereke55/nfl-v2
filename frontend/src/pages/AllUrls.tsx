import React, { useState, useMemo } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { 
  Globe, 
  Plus, 
  Trash2,
  CheckCircle,
  XCircle,
  AlertCircle,
  Clock,
  RefreshCw,
  Search
} from 'lucide-react';
import { Card, CardHeader, CardBody, CardFooter } from '../components/common/Card';
import { Button } from '../components/common/Button';
import { Input } from '../components/common/Input';
import { Badge } from '../components/common/Badge';
import { apiClient } from '../api/client';
import { useUIStore } from '../stores/uiStore';

interface URLItem {
  id: number;
  url: string;
  fetch_type: string;
  status: string;
  priority: number;
  depth: number;
  retry_count: number;
  parent_url?: string;
  error_message?: string;
  created_at: string;
  updated_at: string;
  fetched_at?: string;
}

const AllUrls: React.FC = () => {
  const { addNotification } = useUIStore();
  
  // Filter states
  const [searchQuery, setSearchQuery] = useState('');
  const [filterStatus, setFilterStatus] = useState<string>('all');
  const [filterFetchType, setFilterFetchType] = useState<string>('all');
  const [filterDepth, setFilterDepth] = useState<string>('all');
  const [sortBy, setSortBy] = useState<string>('updated_at');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [selectedUrls, setSelectedUrls] = useState<Set<number>>(new Set());
  const [page, setPage] = useState(1);
  const [perPage] = useState(50);

  // Fetch all URLs from API
  const { data: urlsData, isLoading, refetch } = useQuery({
    queryKey: ['all-urls', page, filterStatus, filterFetchType, sortBy, sortOrder],
    queryFn: async (): Promise<{
      items: URLItem[];
      total: number;
      page: number;
      per_page: number;
    }> => {
      const params = new URLSearchParams({
        page: page.toString(),
        per_page: perPage.toString(),
        sort_by: sortBy,
        order: sortOrder,
      });
      
      if (filterStatus !== 'all') params.append('status', filterStatus);
      if (filterFetchType !== 'all') params.append('fetch_type', filterFetchType);
      
      const response = await apiClient.get(`/api/v1/urls/all?${params}`) as {
        items: URLItem[];
        total: number;
        page: number;
        per_page: number;
      };
      return response;
    },
  });

  // Add to queue mutation
  const addToQueueMutation = useMutation({
    mutationFn: async (urlIds: number[]) => {
      const promises = urlIds.map(id => 
        apiClient.post('/api/v1/urls/add-by-id', { url_id: id })
      );
      return Promise.all(promises);
    },
    onSuccess: () => {
      addNotification({
        type: 'success',
        title: 'Added to queue',
        message: `Added ${selectedUrls.size} URL(s) to the fetch queue`,
      });
      setSelectedUrls(new Set());
      refetch();
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Failed to add to queue',
        message: error.message || 'An error occurred',
      });
    },
  });

  // Delete URLs mutation
  const deleteUrlsMutation = useMutation({
    mutationFn: async (urlIds: number[]) => {
      const promises = urlIds.map(id => 
        apiClient.delete(`/api/v1/urls/${id}`)
      );
      return Promise.all(promises);
    },
    onSuccess: () => {
      addNotification({
        type: 'success',
        title: 'URLs deleted',
        message: `Deleted ${selectedUrls.size} URL(s)`,
      });
      setSelectedUrls(new Set());
      refetch();
    },
  });

  // Filter and search logic
  const filteredUrls = useMemo(() => {
    if (!urlsData?.items) return [];
    
    let filtered = [...urlsData.items];
    
    // Apply search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(item => 
        item.url.toLowerCase().includes(query) ||
        item.parent_url?.toLowerCase().includes(query) ||
        item.error_message?.toLowerCase().includes(query)
      );
    }
    
    // Apply depth filter
    if (filterDepth !== 'all') {
      filtered = filtered.filter(item => {
        if (filterDepth === '0') return item.depth === 0;
        if (filterDepth === '1') return item.depth === 1;
        if (filterDepth === '2+') return item.depth >= 2;
        return true;
      });
    }
    
    return filtered;
  }, [urlsData, searchQuery, filterDepth]);

  const handleSelectAll = () => {
    if (selectedUrls.size === filteredUrls.length) {
      setSelectedUrls(new Set());
    } else {
      setSelectedUrls(new Set(filteredUrls.map(u => u.id)));
    }
  };

  const handleToggleSelect = (id: number) => {
    const newSelected = new Set(selectedUrls);
    if (newSelected.has(id)) {
      newSelected.delete(id);
    } else {
      newSelected.add(id);
    }
    setSelectedUrls(newSelected);
  };

  const handleAddToQueue = () => {
    if (selectedUrls.size === 0) {
      addNotification({
        type: 'error',
        title: 'No URLs selected',
        message: 'Please select at least one URL to add to queue',
      });
      return;
    }
    addToQueueMutation.mutate(Array.from(selectedUrls));
  };

  const handleDeleteSelected = () => {
    if (selectedUrls.size === 0) {
      addNotification({
        type: 'error',
        title: 'No URLs selected',
        message: 'Please select at least one URL to delete',
      });
      return;
    }
    
    if (confirm(`Are you sure you want to delete ${selectedUrls.size} URL(s)?`)) {
      deleteUrlsMutation.mutate(Array.from(selectedUrls));
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-4 h-4 text-accent-success" />;
      case 'failed':
        return <XCircle className="w-4 h-4 text-accent-danger" />;
      case 'pending':
        return <Clock className="w-4 h-4 text-accent-warning" />;
      case 'in_progress':
      case 'processing':
        return <RefreshCw className="w-4 h-4 text-accent-primary animate-spin" />;
      case 'skipped':
        return <AlertCircle className="w-4 h-4 text-text-tertiary" />;
      default:
        return <Globe className="w-4 h-4 text-text-tertiary" />;
    }
  };

  const getStatusBadge = (status: string) => {
    const variants: Record<string, any> = {
      completed: 'success',
      failed: 'danger',
      pending: 'warning',
      in_progress: 'primary',
      processing: 'primary',
      skipped: 'default',
    };
    
    return (
      <Badge variant={variants[status] || 'default'} size="sm">
        {status}
      </Badge>
    );
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader 
          title="All URLs" 
          subtitle={`${urlsData?.total || 0} total URLs in database`}
          action={
            <div className="flex gap-2">
              <Button
                variant="primary"
                size="sm"
                icon={<Plus className="w-4 h-4" />}
                onClick={handleAddToQueue}
                disabled={selectedUrls.size === 0 || addToQueueMutation.isPending}
              >
                Add to Queue ({selectedUrls.size})
              </Button>
              <Button
                variant="danger"
                size="sm"
                icon={<Trash2 className="w-4 h-4" />}
                onClick={handleDeleteSelected}
                disabled={selectedUrls.size === 0 || deleteUrlsMutation.isPending}
              >
                Delete Selected
              </Button>
            </div>
          }
        />
        
        {/* Filters */}
        <div className="px-4 py-3 border-b border-border-primary bg-bg-primary">
          <div className="flex gap-2 items-center flex-wrap">
            <div className="flex-1 min-w-[200px]">
              <Input
                type="text"
                placeholder="Search URLs..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                icon={<Search className="w-4 h-4" />}
              />
            </div>
            
            <select
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              className="px-2 py-1 text-sm bg-bg-secondary border border-border-primary rounded text-text-primary"
            >
              <option value="all">All Status</option>
              <option value="pending">Pending</option>
              <option value="in_progress">In Progress</option>
              <option value="completed">Completed</option>
              <option value="failed">Failed</option>
              <option value="skipped">Skipped</option>
            </select>
            
            <select
              value={filterFetchType}
              onChange={(e) => setFilterFetchType(e.target.value)}
              className="px-2 py-1 text-sm bg-bg-secondary border border-border-primary rounded text-text-primary"
            >
              <option value="all">All Types</option>
              <option value="simple">Simple</option>
              <option value="advanced">Advanced</option>
              <option value="auto">Auto</option>
            </select>
            
            <select
              value={filterDepth}
              onChange={(e) => setFilterDepth(e.target.value)}
              className="px-2 py-1 text-sm bg-bg-secondary border border-border-primary rounded text-text-primary"
            >
              <option value="all">All Depths</option>
              <option value="0">Depth 0</option>
              <option value="1">Depth 1</option>
              <option value="2+">Depth 2+</option>
            </select>
            
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="px-2 py-1 text-sm bg-bg-secondary border border-border-primary rounded text-text-primary"
            >
              <option value="updated_at">Last Updated</option>
              <option value="created_at">Date Added</option>
              <option value="priority">Priority</option>
              <option value="depth">Depth</option>
              <option value="retry_count">Retry Count</option>
            </select>
            
            <button
              onClick={() => setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')}
              className="px-2 py-1 text-sm bg-bg-secondary border border-border-primary rounded text-text-primary hover:bg-bg-tertiary"
            >
              {sortOrder === 'asc' ? '↑' : '↓'}
            </button>
            
            <button
              onClick={() => {
                setSearchQuery('');
                setFilterStatus('all');
                setFilterFetchType('all');
                setFilterDepth('all');
                setSortBy('updated_at');
                setSortOrder('desc');
              }}
              className="ml-auto text-sm text-accent-primary hover:underline"
            >
              Reset Filters
            </button>
          </div>
        </div>
        
        <CardBody>
          {/* Select All */}
          <div className="border-b border-border-primary pb-2 mb-2">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={selectedUrls.size > 0 && selectedUrls.size === filteredUrls.length}
                onChange={handleSelectAll}
                className="rounded border-border-primary text-accent-primary"
              />
              <span className="text-sm text-text-secondary">
                Select All ({filteredUrls.length} items)
              </span>
            </label>
          </div>
          
          {/* URLs List */}
          <div className="space-y-2 max-h-[600px] overflow-y-auto">
            {isLoading ? (
              <div className="text-center py-8 text-text-tertiary">
                <RefreshCw className="w-8 h-8 mx-auto mb-2 animate-spin" />
                <p>Loading URLs...</p>
              </div>
            ) : filteredUrls.length === 0 ? (
              <div className="text-center py-8 text-text-tertiary">
                <Globe className="w-12 h-12 mx-auto mb-3 opacity-50" />
                <p>No URLs found</p>
                <p className="text-sm mt-1">Try adjusting your filters</p>
              </div>
            ) : (
              filteredUrls.map((item) => (
                <div 
                  key={item.id} 
                  className={`flex items-center gap-3 p-3 rounded-lg border ${
                    selectedUrls.has(item.id) 
                      ? 'border-accent-primary bg-accent-primary/10' 
                      : 'border-border-primary hover:bg-bg-secondary'
                  } cursor-pointer transition-colors`}
                  onClick={() => handleToggleSelect(item.id)}
                >
                  <input
                    type="checkbox"
                    checked={selectedUrls.has(item.id)}
                    onChange={() => {}}
                    className="rounded border-border-primary text-accent-primary"
                    onClick={(e) => e.stopPropagation()}
                  />
                  
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      {getStatusIcon(item.status)}
                      <p className="text-sm font-medium text-text-primary truncate">
                        {item.url}
                      </p>
                    </div>
                    <div className="flex items-center gap-4 mt-1">
                      <span className="text-xs text-text-tertiary">
                        ID: {item.id}
                      </span>
                      <span className="text-xs text-text-tertiary">
                        Priority: {item.priority}
                      </span>
                      <span className="text-xs text-text-tertiary">
                        Depth: {item.depth}
                      </span>
                      {item.retry_count > 0 && (
                        <span className="text-xs text-accent-warning">
                          Retries: {item.retry_count}
                        </span>
                      )}
                      {item.parent_url && (
                        <span className="text-xs text-text-tertiary" title={item.parent_url}>
                          Parent: ...{item.parent_url.slice(-30)}
                        </span>
                      )}
                    </div>
                    {item.error_message && (
                      <p className="text-xs text-accent-danger mt-1">
                        Error: {item.error_message}
                      </p>
                    )}
                  </div>
                  
                  <div className="flex items-center gap-2">
                    {getStatusBadge(item.status)}
                    <Badge 
                      variant={item.fetch_type === 'advanced' ? 'warning' : item.fetch_type === 'simple' ? 'success' : 'default'} 
                      size="sm"
                    >
                      {item.fetch_type}
                    </Badge>
                  </div>
                </div>
              ))
            )}
          </div>
        </CardBody>
        
        {/* Pagination */}
        {urlsData && urlsData.total > perPage && (
          <CardFooter>
            <div className="flex items-center justify-between">
              <p className="text-sm text-text-secondary">
                Showing {((page - 1) * perPage) + 1} - {Math.min(page * perPage, urlsData.total)} of {urlsData.total}
              </p>
              <div className="flex gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setPage(p => Math.max(1, p - 1))}
                  disabled={page === 1}
                >
                  Previous
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setPage(p => p + 1)}
                  disabled={page * perPage >= urlsData.total}
                >
                  Next
                </Button>
              </div>
            </div>
          </CardFooter>
        )}
      </Card>
    </div>
  );
};

export default AllUrls;