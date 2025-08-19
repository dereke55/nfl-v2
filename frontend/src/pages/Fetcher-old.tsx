import React, { useState, useEffect } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { 
  Globe, 
  Plus, 
  Play, 
  Pause, 
  Trash2, 
  Eye,
  Download,
  AlertCircle,
  CheckCircle,
  Clock,
  Link2
} from 'lucide-react';
import { Card, CardHeader, CardBody, CardFooter } from '@/components/common/Card';
import { Button } from '@/components/common/Button';
import { Input, Textarea } from '@/components/common/Input';
import { Badge } from '@/components/common/Badge';
import { useFetcherStore } from '@/stores/fetcherStore';
import { useUIStore } from '@/stores/uiStore';
import { apiClient } from '@/api/client';
import { FetchRequest, FetchResult } from '@/api/types';
import { cn } from '@/utils/cn';

const UrlInput: React.FC = () => {
  const [url, setUrl] = useState('');
  const [bulkUrls, setBulkUrls] = useState('');
  const [mode, setMode] = useState<'single' | 'bulk'>('single');
  const { addToQueue } = useFetcherStore();
  const { addNotification } = useUIStore();

  const addToQueueMutation = useMutation({
    mutationFn: async (urls: string[]) => {
      const response = await apiClient.post('/api/v1/queue/add', {
        urls,
        type: 'url_fetch',
        priority: 5,
      });
      return response;
    },
    onSuccess: (data) => {
      addNotification({
        type: 'success',
        title: 'URLs added to queue',
        message: `Added ${data.added} URL(s) to the fetch queue`,
      });
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Failed to add URLs',
        message: error.message || 'An error occurred',
      });
    },
  });

  const handleAddToQueue = () => {
    const urls = mode === 'single' 
      ? [url].filter(Boolean)
      : bulkUrls.split('\n').map(u => u.trim()).filter(Boolean);

    if (urls.length === 0) {
      addNotification({
        type: 'error',
        title: 'No URLs provided',
        message: 'Please enter at least one URL',
      });
      return;
    }

    // Add to queue via API
    addToQueueMutation.mutate(urls);

    // Add to local store for immediate UI update
    addToQueue(urls);

    // Clear inputs
    setUrl('');
    setBulkUrls('');
  };

  return (
    <Card>
      <CardHeader title="Add URLs" subtitle="Enter URLs to fetch and analyze" />
      <CardBody>
        <div className="space-y-4">
          {/* Mode Selector */}
          <div className="flex gap-2 p-1 bg-bg-primary rounded-lg">
            <button
              onClick={() => setMode('single')}
              className={cn(
                'flex-1 py-2 px-4 rounded-md transition-all',
                mode === 'single' 
                  ? 'bg-accent-primary text-white' 
                  : 'text-text-secondary hover:text-text-primary'
              )}
            >
              Single URL
            </button>
            <button
              onClick={() => setMode('bulk')}
              className={cn(
                'flex-1 py-2 px-4 rounded-md transition-all',
                mode === 'bulk' 
                  ? 'bg-accent-primary text-white' 
                  : 'text-text-secondary hover:text-text-primary'
              )}
            >
              Bulk URLs
            </button>
          </div>

          {/* Input Fields */}
          {mode === 'single' ? (
            <Input
              placeholder="https://example.com/page"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              icon={<Globe className="w-4 h-4" />}
            />
          ) : (
            <Textarea
              placeholder="Enter multiple URLs, one per line..."
              value={bulkUrls}
              onChange={(e) => setBulkUrls(e.target.value)}
              rows={6}
            />
          )}
        </div>
      </CardBody>
      <CardFooter>
        <div className="flex justify-between items-center">
          <p className="text-sm text-text-tertiary">
            {mode === 'single' ? 'Enter a single URL' : 'Enter multiple URLs separated by new lines'}
          </p>
          <Button
            variant="primary"
            icon={<Plus className="w-4 h-4" />}
            onClick={handleAddToQueue}
          >
            Add to Queue
          </Button>
        </div>
      </CardFooter>
    </Card>
  );
};

const PreviewPanel: React.FC = () => {
  const { previewUrl, previewData, previewLoading, setPreviewUrl, setPreviewData, setPreviewLoading } = useFetcherStore();
  const [inputUrl, setInputUrl] = useState('');

  const previewMutation = useMutation({
    mutationFn: (url: string) => 
      apiClient.post<FetchResult>('/api/v1/fetch/preview', { url }),
    onSuccess: (data) => {
      setPreviewData({
        links: data.headers?.links || [],
        metadata: data.headers,
        content: data.text,
      });
    },
  });

  const handlePreview = () => {
    if (!inputUrl) return;
    setPreviewUrl(inputUrl);
    setPreviewLoading(true);
    previewMutation.mutate(inputUrl);
  };

  return (
    <Card>
      <CardHeader title="URL Preview" subtitle="Preview content before fetching" />
      <CardBody>
        <div className="space-y-4">
          <div className="flex gap-2">
            <Input
              placeholder="Enter URL to preview"
              value={inputUrl}
              onChange={(e) => setInputUrl(e.target.value)}
              icon={<Eye className="w-4 h-4" />}
            />
            <Button
              variant="secondary"
              onClick={handlePreview}
              loading={previewMutation.isPending}
            >
              Preview
            </Button>
          </div>

          {previewData && (
            <div className="space-y-4 mt-6">
              {/* Extracted Links */}
              {previewData.links && previewData.links.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium text-text-primary mb-2">
                    Extracted Links ({previewData.links.length})
                  </h4>
                  <div className="max-h-40 overflow-y-auto space-y-1">
                    {previewData.links.slice(0, 10).map((link, index) => (
                      <div key={index} className="flex items-center gap-2 text-sm">
                        <Link2 className="w-3 h-3 text-text-tertiary" />
                        <span className="text-text-secondary truncate">{link}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Metadata */}
              {previewData.metadata && (
                <div>
                  <h4 className="text-sm font-medium text-text-primary mb-2">Metadata</h4>
                  <div className="bg-bg-primary rounded-md p-3">
                    <pre className="text-xs text-text-secondary overflow-x-auto">
                      {JSON.stringify(previewData.metadata, null, 2)}
                    </pre>
                  </div>
                </div>
              )}

              {/* Content Preview */}
              {previewData.content && (
                <div>
                  <h4 className="text-sm font-medium text-text-primary mb-2">Content Preview</h4>
                  <div className="bg-bg-primary rounded-md p-3 max-h-60 overflow-y-auto">
                    <p className="text-sm text-text-secondary whitespace-pre-wrap">
                      {previewData.content.substring(0, 500)}...
                    </p>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </CardBody>
    </Card>
  );
};

const FetchQueue: React.FC = () => {
  const { queue, removeFromQueue, clearQueue } = useFetcherStore();

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-4 h-4 text-accent-success" />;
      case 'failed':
        return <AlertCircle className="w-4 h-4 text-accent-danger" />;
      case 'processing':
        return <Clock className="w-4 h-4 text-accent-warning animate-spin" />;
      default:
        return <Clock className="w-4 h-4 text-text-tertiary" />;
    }
  };

  const getStatusBadge = (status: string) => {
    const variants: Record<string, 'success' | 'danger' | 'warning' | 'default'> = {
      completed: 'success',
      failed: 'danger',
      processing: 'warning',
      pending: 'default',
    };
    return <Badge variant={variants[status] || 'default'}>{status}</Badge>;
  };

  return (
    <Card>
      <CardHeader 
        title="Fetch Queue" 
        subtitle={`${queue.length} items in queue`}
        action={
          <div className="flex gap-2">
            <Button variant="ghost" size="sm" icon={<Play className="w-4 h-4" />}>
              Start
            </Button>
            <Button variant="ghost" size="sm" icon={<Pause className="w-4 h-4" />}>
              Pause
            </Button>
            <Button 
              variant="ghost" 
              size="sm" 
              icon={<Trash2 className="w-4 h-4" />}
              onClick={clearQueue}
            >
              Clear
            </Button>
          </div>
        }
      />
      <CardBody>
        <div className="space-y-2 max-h-96 overflow-y-auto">
          {queue.length === 0 ? (
            <div className="text-center py-8 text-text-tertiary">
              <Globe className="w-12 h-12 mx-auto mb-3 opacity-50" />
              <p>No URLs in queue</p>
            </div>
          ) : (
            queue.map((item) => (
              <div 
                key={item.id} 
                className="flex items-center justify-between p-3 bg-bg-primary rounded-lg hover:bg-bg-tertiary transition-colors"
              >
                <div className="flex items-center gap-3 flex-1">
                  {getStatusIcon(item.status)}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-text-primary truncate">{item.url}</p>
                    <p className="text-xs text-text-tertiary">
                      Priority: {item.priority} · Added {new Date(item.addedAt).toLocaleTimeString()}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {getStatusBadge(item.status)}
                  <button
                    onClick={() => removeFromQueue(item.id)}
                    className="p-1 hover:bg-bg-secondary rounded transition-colors"
                  >
                    <Trash2 className="w-4 h-4 text-text-tertiary" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </CardBody>
    </Card>
  );
};

const FetchStats: React.FC = () => {
  const { stats } = useFetcherStore();

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      <Card>
        <CardBody>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-text-secondary">Total Processed</p>
              <p className="text-2xl font-semibold text-text-primary">{stats.totalProcessed}</p>
            </div>
            <Download className="w-8 h-8 text-text-tertiary" />
          </div>
        </CardBody>
      </Card>
      
      <Card>
        <CardBody>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-text-secondary">Success Rate</p>
              <p className="text-2xl font-semibold text-accent-success">
                {stats.totalProcessed > 0 
                  ? `${((stats.successCount / stats.totalProcessed) * 100).toFixed(1)}%`
                  : '0%'}
              </p>
            </div>
            <CheckCircle className="w-8 h-8 text-accent-success" />
          </div>
        </CardBody>
      </Card>
      
      <Card>
        <CardBody>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-text-secondary">Failed</p>
              <p className="text-2xl font-semibold text-accent-danger">{stats.failureCount}</p>
            </div>
            <AlertCircle className="w-8 h-8 text-accent-danger" />
          </div>
        </CardBody>
      </Card>
      
      <Card>
        <CardBody>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-text-secondary">Avg Duration</p>
              <p className="text-2xl font-semibold text-text-primary">
                {stats.averageDuration.toFixed(0)}ms
              </p>
            </div>
            <Clock className="w-8 h-8 text-text-tertiary" />
          </div>
        </CardBody>
      </Card>
    </div>
  );
};

export const Fetcher: React.FC = () => {
  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold text-text-primary">URL Fetcher</h1>
        <p className="text-text-secondary mt-1">Fetch and analyze web content</p>
      </div>

      {/* Stats */}
      <FetchStats />

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="space-y-6">
          <UrlInput />
          <FetchQueue />
        </div>
        <div>
          <PreviewPanel />
        </div>
      </div>
    </div>
  );
};