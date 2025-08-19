import React, { useState, useEffect, useMemo } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { 
  Globe, 
  Plus, 
  Eye, 
  Trash2, 
  Clock, 
  CheckCircle, 
  AlertCircle,
  Play,
  Pause,
  RefreshCw,
  Loader2,
  Link2,
  ExternalLink,
  X,
  Filter,
  Check
} from 'lucide-react';
import { Card, CardHeader, CardBody, CardFooter } from '@/components/common/Card';
import { Button } from '@/components/common/Button';
import { Input } from '@/components/common/Input';
import { Textarea } from '@/components/common/Textarea';
import { Badge } from '@/components/common/Badge';
import { useFetcherStore } from '@/stores/fetcherStore';
import { useUIStore } from '@/stores/uiStore';
import { apiClient } from '@/api/client';
import { FetchResult } from '@/api/types';
import { cn } from '@/utils/cn';

interface ExtractedUrl {
  url: string;
  fetch_type: string;
  source: string;
  text?: string;
}

interface ExtractedUrlsData {
  url: string;
  fetch_type: string;
  status_code?: number;
  content_type?: string;
  from_cache: boolean;
  relative_urls: ExtractedUrl[];
  absolute_urls: ExtractedUrl[];
  same_domain_urls: ExtractedUrl[];
  external_urls: ExtractedUrl[];
  total_links: number;
  content_preview?: string;
}

const UrlInput: React.FC = () => {
  const [url, setUrl] = useState('');
  const [bulkUrls, setBulkUrls] = useState('');
  const [mode, setMode] = useState<'single' | 'bulk'>('single');
  const [extractedUrls, setExtractedUrls] = useState<ExtractedUrlsData | null>(null);
  const [selectedUrls, setSelectedUrls] = useState<Set<string>>(new Set());
  const [showExtractedUrls, setShowExtractedUrls] = useState(false);
  const [forceRefresh, setForceRefresh] = useState(false);
  const [fetchMethod, setFetchMethod] = useState<'simple' | 'advanced' | 'auto'>('auto');
  const [includeFilter, setIncludeFilter] = useState('');
  const [excludeFilter, setExcludeFilter] = useState('');
  const [showFilters, setShowFilters] = useState(false);
  const { addToQueue } = useFetcherStore();
  const { addNotification } = useUIStore();

  // Filter URLs based on include/exclude patterns
  const filterUrls = (urls: ExtractedUrl[]): ExtractedUrl[] => {
    let filtered = [...urls];
    
    // Apply include filters (if any)
    if (includeFilter.trim()) {
      const includePatterns = includeFilter.split(',').map(p => p.trim()).filter(Boolean);
      if (includePatterns.length > 0) {
        filtered = filtered.filter(urlItem => {
          return includePatterns.some(pattern => {
            // Support wildcards: * matches any characters
            const regex = new RegExp(pattern.replace(/\*/g, '.*'), 'i');
            return regex.test(urlItem.url);
          });
        });
      }
    }
    
    // Apply exclude filters (if any)
    if (excludeFilter.trim()) {
      const excludePatterns = excludeFilter.split(',').map(p => p.trim()).filter(Boolean);
      if (excludePatterns.length > 0) {
        filtered = filtered.filter(urlItem => {
          return !excludePatterns.some(pattern => {
            // Support wildcards: * matches any characters
            const regex = new RegExp(pattern.replace(/\*/g, '.*'), 'i');
            return regex.test(urlItem.url);
          });
        });
      }
    }
    
    return filtered;
  };

  // Get filtered URLs for display
  const getFilteredUrls = (urls: ExtractedUrl[]): ExtractedUrl[] => {
    if (!showFilters) return urls;
    return filterUrls(urls);
  };

  // Remove selected URLs that are filtered out
  useEffect(() => {
    if (!extractedUrls || !showFilters) return;
    
    // Get all currently visible URLs after filtering
    const visibleUrls = new Set<string>();
    const filteredSameDomain = getFilteredUrls(extractedUrls.same_domain_urls);
    const filteredExternal = getFilteredUrls(extractedUrls.external_urls);
    
    filteredSameDomain.forEach(u => visibleUrls.add(u.url));
    filteredExternal.forEach(u => visibleUrls.add(u.url));
    
    // Remove any selected URLs that are no longer visible
    const newSelected = new Set<string>();
    selectedUrls.forEach(url => {
      if (visibleUrls.has(url)) {
        newSelected.add(url);
      }
    });
    
    if (newSelected.size !== selectedUrls.size) {
      setSelectedUrls(newSelected);
    }
  }, [includeFilter, excludeFilter, showFilters]);

  const addToQueueMutation = useMutation({
    mutationFn: async (urls: { url: string; fetch_type: string }[]) => {
      // Add URLs one by one with their fetch types
      const promises = urls.map(({ url, fetch_type }) => 
        apiClient.post('/api/v1/queue/add', {
          url,
          fetch_type,
          priority: 5,
        })
      );
      return Promise.all(promises);
    },
    onSuccess: (data) => {
      addNotification({
        type: 'success',
        title: 'URLs added to queue',
        message: `Added ${(data as any).added || 'some'} URL(s) to the fetch queue`,
      });
      // Clear inputs
      setUrl('');
      setBulkUrls('');
      setExtractedUrls(null);
      setSelectedUrls(new Set());
      setShowExtractedUrls(false);
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Failed to add URLs',
        message: error.message || 'An error occurred',
      });
    },
  });

  const fetchAndExtractMutation = useMutation({
    mutationFn: async (url: string) => {
      const response = await apiClient.post<ExtractedUrlsData>('/api/v1/fetch/fetch-and-extract', {
        url,
        force_refresh: forceRefresh,
        method: fetchMethod,
      });
      return response;
    },
    onSuccess: (data) => {
      setExtractedUrls(data);
      setShowExtractedUrls(true);
      // Start with no URLs selected by default
      setSelectedUrls(new Set());
      addNotification({
        type: 'success',
        title: 'URL fetched and analyzed',
        message: `Found ${data.total_links} links (${data.same_domain_urls.length} same domain)`,
      });
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Failed to fetch URL',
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

    // Convert to the expected format with fetch_type
    const urlItems = urls.map(url => ({
      url,
      fetch_type: fetchMethod === 'auto' ? 'auto' : fetchMethod
    }));

    // Add to queue via API
    addToQueueMutation.mutate(urlItems);

    // Add to local store for immediate UI update
    addToQueue(urls);
  };

  const handleFetchAndExtract = () => {
    if (!url) {
      addNotification({
        type: 'error',
        title: 'No URL provided',
        message: 'Please enter a URL to fetch and analyze',
      });
      return;
    }
    fetchAndExtractMutation.mutate(url);
  };

  const handleAddSelectedUrls = () => {
    console.log('[DEBUG] handleAddSelectedUrls called with', selectedUrls.size, 'URLs');
    const urlItems: { url: string; fetch_type: string }[] = [];
    
    // Collect selected URLs with their fetch types
    selectedUrls.forEach(url => {
      // Find the URL in extracted data to get its fetch type
      let fetchType = 'auto';
      if (extractedUrls) {
        const allUrls = [
          ...extractedUrls.relative_urls,
          ...extractedUrls.absolute_urls,
          ...extractedUrls.same_domain_urls,
          ...extractedUrls.external_urls
        ];
        const urlData = allUrls.find(u => u.url === url);
        if (urlData) {
          fetchType = urlData.fetch_type;
        }
      }
      urlItems.push({ url, fetch_type: fetchType });
    });
    
    if (urlItems.length === 0) {
      addNotification({
        type: 'error',
        title: 'No URLs selected',
        message: 'Please select at least one URL to add',
      });
      return;
    }
    
    console.log('[DEBUG] Adding to queue:', urlItems);
    addToQueueMutation.mutate(urlItems);
    addToQueue(urlItems.map(item => item.url));
    console.log('[DEBUG] Called addToQueueMutation and addToQueue');
  };

  const toggleUrlSelection = (url: string) => {
    const newSelected = new Set(selectedUrls);
    if (newSelected.has(url)) {
      newSelected.delete(url);
    } else {
      newSelected.add(url);
    }
    setSelectedUrls(newSelected);
  };

  const selectAllUrls = () => {
    if (extractedUrls) {
      // If filters are active, only select visible URLs
      if (showFilters && (includeFilter || excludeFilter)) {
        const filteredSameDomain = getFilteredUrls(extractedUrls.same_domain_urls);
        const filteredExternal = getFilteredUrls(extractedUrls.external_urls);
        const urls = [
          ...filteredSameDomain.map(u => u.url),
          ...filteredExternal.map(u => u.url)
        ];
        setSelectedUrls(new Set(urls));
      } else {
        // No filters, select all URLs
        const urls = [
          ...extractedUrls.same_domain_urls.map(u => u.url),
          ...extractedUrls.external_urls.map(u => u.url)
        ];
        setSelectedUrls(new Set(urls));
      }
    }
  };

  const deselectAllUrls = () => {
    setSelectedUrls(new Set());
  };

  // Apply filters to selected URLs
  const applyFiltersToSelection = () => {
    if (!extractedUrls) return;
    
    const allUrls = [
      ...extractedUrls.same_domain_urls,
      ...extractedUrls.external_urls
    ];
    
    const filtered = filterUrls(allUrls);
    setSelectedUrls(new Set(filtered.map(u => u.url)));
    
    addNotification({
      type: 'success',
      title: 'Filters applied',
      message: `Selected ${filtered.length} URLs matching filters`,
    });
  };

  return (
    <>
      <Card>
        <CardHeader title="Add URLs to Queue" subtitle="URLs will be queued for processing - not fetched immediately" />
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
              <>
                <Input
                  placeholder="https://example.com/page"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  icon={<Globe className="w-4 h-4" />}
                />
                
                {/* Options */}
                <div className="flex flex-col gap-3">
                  {/* Fetch Method Selector */}
                  <div className="flex items-center gap-4">
                    <span className="text-sm text-text-secondary">Fetch Method:</span>
                    <div className="flex gap-2">
                      <button
                        onClick={() => setFetchMethod('simple')}
                        className={cn(
                          'px-3 py-1 rounded-md text-sm transition-all',
                          fetchMethod === 'simple'
                            ? 'bg-accent-primary text-white'
                            : 'bg-bg-tertiary text-text-secondary hover:text-text-primary'
                        )}
                      >
                        Simple (Fast)
                      </button>
                      <button
                        onClick={() => setFetchMethod('advanced')}
                        className={cn(
                          'px-3 py-1 rounded-md text-sm transition-all',
                          fetchMethod === 'advanced'
                            ? 'bg-accent-primary text-white'
                            : 'bg-bg-tertiary text-text-secondary hover:text-text-primary'
                        )}
                      >
                        Advanced (Browser)
                      </button>
                      <button
                        onClick={() => setFetchMethod('auto')}
                        className={cn(
                          'px-3 py-1 rounded-md text-sm transition-all',
                          fetchMethod === 'auto'
                            ? 'bg-accent-primary text-white'
                            : 'bg-bg-tertiary text-text-secondary hover:text-text-primary'
                        )}
                      >
                        Auto
                      </button>
                    </div>
                  </div>
                  
                  {/* Force refresh checkbox */}
                  <div className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      id="force-refresh"
                      checked={forceRefresh}
                      onChange={(e) => setForceRefresh(e.target.checked)}
                      className="rounded border-border-primary text-accent-primary focus:ring-accent-primary"
                    />
                    <label htmlFor="force-refresh" className="text-sm text-text-secondary">
                      Force refresh (ignore cache)
                    </label>
                  </div>
                </div>
              </>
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
            <div className="text-sm text-text-tertiary">
              {mode === 'single' ? (
                <div className="space-y-1">
                  <p>• <strong>Add to Queue</strong>: Adds URL for later processing</p>
                  <p>• <strong>Extract URLs</strong>: Fetches page now & shows links</p>
                </div>
              ) : (
                <p>Enter multiple URLs separated by new lines</p>
              )}
            </div>
            <div className="flex gap-2">
              <Button
                variant="primary"
                icon={<Plus className="w-4 h-4" />}
                onClick={handleAddToQueue}
                disabled={addToQueueMutation.isPending}
              >
                {addToQueueMutation.isPending ? 'Adding...' : 'Add to Queue (Without Fetching)'}
              </Button>
              {mode === 'single' && (
                <Button
                  variant="outline"
                  icon={<Link2 className="w-4 h-4" />}
                  onClick={handleFetchAndExtract}
                  disabled={fetchAndExtractMutation.isPending || !url}
                  title="Fetch the page and extract all URLs from it (processes immediately)"
                >
                  {fetchAndExtractMutation.isPending ? 'Fetching...' : 'Extract URLs (Fetch Now)'}
                </Button>
              )}
            </div>
          </div>
        </CardFooter>
      </Card>

      {/* Extracted URLs Panel */}
      {showExtractedUrls && extractedUrls && (
        <Card className="mt-6">
          <CardHeader 
            title="Extracted URLs" 
            subtitle={`Found ${extractedUrls.total_links} links from ${extractedUrls.url}`}
            action={
              <div className="flex gap-2">
                <Button
                  variant={showFilters ? 'secondary' : 'ghost'}
                  size="sm"
                  icon={<Filter className="w-4 h-4" />}
                  onClick={() => setShowFilters(!showFilters)}
                >
                  Filters
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={selectAllUrls}
                >
                  Select All
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={deselectAllUrls}
                >
                  Deselect All
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  icon={<X className="w-4 h-4" />}
                  onClick={() => setShowExtractedUrls(false)}
                >
                  Close
                </Button>
              </div>
            }
          />
          <CardBody>
            <div className="space-y-4">
              {/* Cache Status */}
              <div className="flex items-center gap-2 text-sm">
                {extractedUrls.from_cache ? (
                  <Badge variant="success">Served from cache</Badge>
                ) : (
                  <Badge variant="default">Fetched from source</Badge>
                )}
                {extractedUrls.status_code && (
                  <Badge variant={extractedUrls.status_code < 400 ? 'success' : 'danger'}>
                    Status: {extractedUrls.status_code}
                  </Badge>
                )}
              </div>

              {/* Filter Section */}
              {showFilters && (
                <div className="bg-bg-primary rounded-lg p-4 space-y-3 border border-border-primary">
                  <h4 className="text-sm font-medium text-text-primary flex items-center gap-2">
                    <Filter className="w-4 h-4" />
                    URL Filters
                  </h4>
                  
                  <div className="space-y-3">
                    {/* Include Filter */}
                    <div>
                      <label className="text-xs text-text-secondary mb-1 block">
                        Include patterns (comma-separated, use * for wildcards)
                      </label>
                      <Input
                        placeholder="*boxscore*, *game*, /years/2024/*"
                        value={includeFilter}
                        onChange={(e) => setIncludeFilter(e.target.value)}
                        className="text-sm"
                      />
                    </div>
                    
                    {/* Exclude Filter */}
                    <div>
                      <label className="text-xs text-text-secondary mb-1 block">
                        Exclude patterns (comma-separated, use * for wildcards)
                      </label>
                      <Input
                        placeholder="*.cgi, *draft*, *injuries*"
                        value={excludeFilter}
                        onChange={(e) => setExcludeFilter(e.target.value)}
                        className="text-sm"
                      />
                    </div>
                    
                    {/* Quick Presets */}
                    <div>
                      <label className="text-xs text-text-secondary mb-2 block">Quick Presets:</label>
                      <div className="flex flex-wrap gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => {
                            setIncludeFilter('*boxscore*');
                            setExcludeFilter('');
                          }}
                        >
                          Box Scores Only
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => {
                            setIncludeFilter('*game*, *boxscore*');
                            setExcludeFilter('');
                          }}
                        >
                          Games & Scores
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => {
                            setIncludeFilter('*player*, *roster*');
                            setExcludeFilter('');
                          }}
                        >
                          Players & Rosters
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => {
                            setIncludeFilter('');
                            setExcludeFilter('*.cgi, *.php, *draft*, *fantasy*');
                          }}
                        >
                          No CGI/Draft/Fantasy
                        </Button>
                      </div>
                    </div>
                    
                    {/* Apply Button */}
                    <div className="flex justify-between items-center pt-2">
                      <p className="text-xs text-text-tertiary">
                        {includeFilter || excludeFilter ? 
                          `Filtering ${getFilteredUrls([...extractedUrls.same_domain_urls, ...extractedUrls.external_urls]).length} of ${extractedUrls.total_links} URLs` : 
                          'No filters applied'}
                      </p>
                      <Button
                        variant="primary"
                        size="sm"
                        icon={<Check className="w-4 h-4" />}
                        onClick={applyFiltersToSelection}
                        disabled={!includeFilter && !excludeFilter}
                      >
                        Apply to Selection
                      </Button>
                    </div>
                  </div>
                </div>
              )}

              {/* URL Categories */}
              <div className="space-y-3">
                {/* Same Domain URLs */}
                {(() => {
                  const filteredSameDomain = getFilteredUrls(extractedUrls.same_domain_urls);
                  return filteredSameDomain.length > 0 && (
                    <div>
                      <h4 className="text-sm font-medium text-text-primary mb-2 flex items-center gap-2">
                        <Globe className="w-4 h-4" />
                        Same Domain URLs ({filteredSameDomain.length}
                        {showFilters && (includeFilter || excludeFilter) && ` of ${extractedUrls.same_domain_urls.length}`})
                      </h4>
                      <div className="bg-bg-primary rounded-md p-2 max-h-60 overflow-y-auto space-y-1">
                        {filteredSameDomain.map((urlItem, idx) => (
                        <div 
                          key={idx}
                          className="flex items-center gap-2 p-1 hover:bg-bg-secondary rounded cursor-pointer"
                          onClick={() => toggleUrlSelection(urlItem.url)}
                        >
                          <input
                            type="checkbox"
                            checked={selectedUrls.has(urlItem.url)}
                            onChange={() => toggleUrlSelection(urlItem.url)}
                            className="rounded border-border-primary text-accent-primary"
                            onClick={(e) => e.stopPropagation()}
                          />
                          <Badge variant={urlItem.fetch_type === 'advanced' ? 'warning' : urlItem.fetch_type === 'simple' ? 'success' : 'secondary'} size="sm">
                            {urlItem.fetch_type}
                          </Badge>
                          <span className="text-xs text-text-secondary truncate flex-1" title={urlItem.url}>{urlItem.url}</span>
                        </div>
                        ))}
                      </div>
                    </div>
                  );
                })()}

                {/* External URLs */}
                {(() => {
                  const filteredExternal = getFilteredUrls(extractedUrls.external_urls);
                  return filteredExternal.length > 0 && (
                    <div>
                      <h4 className="text-sm font-medium text-text-primary mb-2 flex items-center gap-2">
                        <ExternalLink className="w-4 h-4" />
                        External URLs ({filteredExternal.length}
                        {showFilters && (includeFilter || excludeFilter) && ` of ${extractedUrls.external_urls.length}`})
                      </h4>
                      <div className="bg-bg-primary rounded-md p-2 max-h-40 overflow-y-auto space-y-1">
                        {filteredExternal.map((urlItem, idx) => (
                        <div 
                          key={idx}
                          className="flex items-center gap-2 p-1 hover:bg-bg-secondary rounded cursor-pointer"
                          onClick={() => toggleUrlSelection(urlItem.url)}
                        >
                          <input
                            type="checkbox"
                            checked={selectedUrls.has(urlItem.url)}
                            onChange={() => toggleUrlSelection(urlItem.url)}
                            className="rounded border-border-primary text-accent-primary"
                            onClick={(e) => e.stopPropagation()}
                          />
                          <Badge variant={urlItem.fetch_type === 'advanced' ? 'warning' : urlItem.fetch_type === 'simple' ? 'success' : 'secondary'} size="sm">
                            {urlItem.fetch_type}
                          </Badge>
                          <span className="text-xs text-text-secondary truncate flex-1" title={urlItem.url}>{urlItem.url}</span>
                        </div>
                        ))}
                      </div>
                    </div>
                  );
                })()}

                {/* Relative URLs (for reference) */}
                {extractedUrls.relative_urls.length > 0 && (
                  <div>
                    <h4 className="text-sm font-medium text-text-primary mb-2">
                      Relative URLs ({extractedUrls.relative_urls.length})
                    </h4>
                    <div className="bg-bg-primary rounded-md p-2 max-h-32 overflow-y-auto space-y-1">
                      {extractedUrls.relative_urls.slice(0, 10).map((urlItem, idx) => (
                        <div key={idx} className="flex items-center gap-2">
                          <Badge variant={urlItem.fetch_type === 'advanced' ? 'warning' : urlItem.fetch_type === 'simple' ? 'success' : 'secondary'} size="sm">
                            {urlItem.fetch_type}
                          </Badge>
                          <span className="text-xs text-text-tertiary truncate">{urlItem.url}</span>
                        </div>
                      ))}
                      {extractedUrls.relative_urls.length > 10 && (
                        <p className="text-xs text-text-tertiary">...and {extractedUrls.relative_urls.length - 10} more</p>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </CardBody>
          <CardFooter>
            <div className="flex justify-between items-center">
              <p className="text-sm text-text-tertiary">
                {selectedUrls.size} URL(s) selected
              </p>
              <Button
                variant="primary"
                icon={<Plus className="w-4 h-4" />}
                onClick={handleAddSelectedUrls}
                disabled={selectedUrls.size === 0 || addToQueueMutation.isPending}
              >
                Add Selected to Queue
              </Button>
            </div>
          </CardFooter>
        </Card>
      )}
    </>
  );
};

const PreviewPanel: React.FC = () => {
  const { previewData, previewLoading, setPreviewUrl, setPreviewData, setPreviewLoading } = useFetcherStore();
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
      setPreviewLoading(false);
    },
    onError: () => {
      setPreviewLoading(false);
    }
  });

  const handlePreview = () => {
    if (!inputUrl) return;
    setPreviewUrl(inputUrl);
    setPreviewLoading(true);
    previewMutation.mutate(inputUrl);
  };

  return (
    <Card>
      <CardHeader title="URL Preview" subtitle="Preview content before adding to queue" />
      <CardBody>
        <div className="space-y-4">
          <div className="flex gap-2">
            <Input
              placeholder="Enter URL to preview"
              value={inputUrl}
              onChange={(e) => setInputUrl(e.target.value)}
              icon={<Globe className="w-4 h-4" />}
            />
            <Button 
              variant="secondary" 
              icon={<Eye className="w-4 h-4" />}
              onClick={handlePreview}
              disabled={previewMutation.isPending}
            >
              Preview
            </Button>
          </div>

          {previewLoading && (
            <div className="text-center py-8">
              <Loader2 className="w-8 h-8 animate-spin mx-auto text-accent-primary mb-2" />
              <p className="text-text-secondary">Loading preview...</p>
            </div>
          )}

          {previewData && !previewLoading && (
            <div className="space-y-4">
              {/* Metadata */}
              {previewData.metadata && (
                <div>
                  <h4 className="text-sm font-medium text-text-primary mb-2">Metadata</h4>
                  <div className="bg-bg-primary rounded-md p-3 space-y-1">
                    <p className="text-xs text-text-secondary">
                      <span className="font-medium">Content-Type:</span> {previewData.metadata['content-type']}
                    </p>
                    {previewData.metadata['content-length'] && (
                      <p className="text-xs text-text-secondary">
                        <span className="font-medium">Size:</span> {parseInt(previewData.metadata['content-length']).toLocaleString()} bytes
                      </p>
                    )}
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
  const navigate = useNavigate();
  const { removeFromQueue, clearQueue } = useFetcherStore();
  const { addNotification } = useUIStore();
  const [isQueueRunning, setIsQueueRunning] = useState(false);
  const [selectedItems, setSelectedItems] = useState<Set<string>>(new Set());
  const [filterStatus, setFilterStatus] = useState<string>('all');
  const [filterPriority, setFilterPriority] = useState<string>('all');
  const [sortBy, setSortBy] = useState<'priority' | 'created_at' | 'depth'>('priority');
  const [throttleMs, setThrottleMs] = useState<number>(1000);
  const [isEditingThrottle, setIsEditingThrottle] = useState(false);

  // Fetch queue items from API
  const { data: queueItems = [], refetch: refetchQueue } = useQuery<any[]>({
    queryKey: ['queue-items'],
    queryFn: async () => {
      const response = await apiClient.get('/api/v1/queue/items');
      return response;
    },
    refetchInterval: 2000, // Poll every 2 seconds
  });

  // Fetch queue status
  const { data: queueStatus } = useQuery<any>({
    queryKey: ['queue-status'],
    queryFn: async () => {
      const response = await apiClient.get('/api/v1/queue/status');
      return response;
    },
    refetchInterval: 2000,
  });

  useEffect(() => {
    if (queueStatus) {
      if (queueStatus.running !== undefined) {
        setIsQueueRunning(queueStatus.running);
      }
      if (queueStatus.throttle_ms !== undefined) {
        setThrottleMs(queueStatus.throttle_ms);
      }
    }
  }, [queueStatus]);

  const startQueueMutation = useMutation({
    mutationFn: async () => {
      const response = await apiClient.post('/api/v1/queue/start', { throttle_ms: throttleMs });
      return response;
    },
    onSuccess: () => {
      setIsQueueRunning(true);
      addNotification({
        type: 'success',
        title: 'Queue started',
        message: `Processing queue items with ${throttleMs}ms throttle...`,
      });
    },
  });

  const stopQueueMutation = useMutation({
    mutationFn: async () => {
      const response = await apiClient.post('/api/v1/queue/stop', {});
      return response;
    },
    onSuccess: () => {
      setIsQueueRunning(false);
      addNotification({
        type: 'info',
        title: 'Queue stopped',
        message: 'Queue processing paused',
      });
    },
  });

  const clearQueueMutation = useMutation({
    mutationFn: async () => {
      const response = await apiClient.post('/api/v1/queue/clear', {});
      return response;
    },
    onSuccess: () => {
      clearQueue();
      refetchQueue();
      addNotification({
        type: 'success',
        title: 'Queue cleared',
        message: 'All items removed from queue',
      });
    },
  });

  const updateThrottleMutation = useMutation({
    mutationFn: async (newThrottle: number) => {
      const response = await apiClient.post('/api/v1/queue/throttle', { throttle_ms: newThrottle });
      return response;
    },
    onSuccess: (data: any) => {
      setThrottleMs(data.throttle_ms);
      addNotification({
        type: 'success',
        title: 'Throttle updated',
        message: `Queue throttle set to ${data.throttle_ms}ms`,
      });
      setIsEditingThrottle(false);
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Failed to update throttle',
        message: error.message || 'Could not update throttle value',
      });
    },
  });

  const removeItemMutation = useMutation({
    mutationFn: async (itemId: string | number) => {
      const response = await apiClient.delete(`/api/v1/queue/${itemId}`);
      return response;
    },
    onSuccess: () => {
      refetchQueue();
    },
  });

  const fetchSingleUrlMutation = useMutation({
    mutationFn: async (url: string) => {
      const response = await apiClient.post('/api/v1/fetch/single', { url });
      return response;
    },
    onSuccess: () => {
      addNotification({
        type: 'success',
        title: 'URL fetched',
        message: 'URL has been fetched successfully',
      });
      refetchQueue();
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Fetch failed',
        message: error.message || 'Failed to fetch URL',
      });
    },
  });

  const refetchUrlsMutation = useMutation({
    mutationFn: async (urls: string[]) => {
      const response = await apiClient.post('/api/v1/fetch/refetch', urls, {
        params: { force: true }
      });
      return response;
    },
    onSuccess: (data) => {
      refetchQueue();
      addNotification({
        type: 'success',
        title: 'URLs refetched',
        message: `Successfully refetched ${(data as any).length || 'some'} URL(s)`,
      });
      setSelectedItems(new Set());
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Refetch failed',
        message: error.message || 'Failed to refetch URLs',
      });
    },
  });

  const handleRefetchSelected = () => {
    if (selectedItems.size === 0) {
      addNotification({
        type: 'warning',
        title: 'No items selected',
        message: 'Please select items to refetch',
      });
      return;
    }
    
    const urls = queue
      .filter((item: any) => selectedItems.has(item.id))
      .map((item: any) => item.url);
    
    refetchUrlsMutation.mutate(urls);
  };

  const toggleItemSelection = (itemId: string) => {
    const newSelected = new Set(selectedItems);
    if (newSelected.has(itemId)) {
      newSelected.delete(itemId);
    } else {
      newSelected.add(itemId);
    }
    setSelectedItems(newSelected);
  };

  // Apply filters and sorting to queue items
  const filteredQueue = useMemo(() => {
    let filtered = Array.isArray(queueItems) ? [...queueItems] : [];
    
    // Apply status filter
    if (filterStatus !== 'all') {
      filtered = filtered.filter(item => item.status === filterStatus);
    }
    
    // Apply priority filter
    if (filterPriority !== 'all') {
      filtered = filtered.filter(item => {
        const priority = item.priority || 0;
        if (filterPriority === 'high') return priority >= 7;
        if (filterPriority === 'medium') return priority >= 4 && priority < 7;
        if (filterPriority === 'low') return priority < 4;
        return true;
      });
    }
    
    // Apply sorting
    filtered.sort((a, b) => {
      if (sortBy === 'priority') {
        return (b.priority || 0) - (a.priority || 0);
      } else if (sortBy === 'created_at') {
        return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
      } else if (sortBy === 'depth') {
        return (b.depth || 0) - (a.depth || 0);
      }
      return 0;
    });
    
    return filtered;
  }, [queueItems, filterStatus, filterPriority, sortBy]);
  
  const queue = filteredQueue;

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
        subtitle={`${queue.length} items in queue${isQueueRunning ? ' - Processing' : ' - Paused'}`}
        action={
          <div className="flex gap-2">
            {!isQueueRunning ? (
              <Button 
                variant="ghost" 
                size="sm" 
                icon={<Play className="w-4 h-4" />}
                onClick={() => startQueueMutation.mutate()}
                disabled={startQueueMutation.isPending || queue.length === 0}
              >
                Start
              </Button>
            ) : (
              <Button 
                variant="ghost" 
                size="sm" 
                icon={<Pause className="w-4 h-4" />}
                onClick={() => stopQueueMutation.mutate()}
                disabled={stopQueueMutation.isPending}
              >
                Pause
              </Button>
            )}
            <Button 
              variant="ghost" 
              size="sm" 
              icon={<RefreshCw className="w-4 h-4" />}
              onClick={handleRefetchSelected}
              disabled={refetchUrlsMutation.isPending || selectedItems.size === 0}
            >
              Refetch Selected
            </Button>
            <Button 
              variant="ghost" 
              size="sm" 
              icon={<Trash2 className="w-4 h-4" />}
              onClick={() => clearQueueMutation.mutate()}
              disabled={clearQueueMutation.isPending}
            >
              Clear
            </Button>
            <Button 
              variant="primary" 
              size="sm" 
              icon={<Link2 className="w-4 h-4" />}
              onClick={() => navigate('/all-urls')}
            >
              View All URLs
            </Button>
          </div>
        }
      />
      
      {/* Filter Controls */}
      <div className="px-4 py-3 border-b border-border-primary bg-bg-primary">
        <div className="flex gap-2 items-center flex-wrap">
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="px-2 py-1 text-sm bg-bg-secondary border border-border-primary rounded text-text-primary"
          >
            <option value="all">All Status</option>
            <option value="pending">Pending</option>
            <option value="processing">Processing</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
          </select>
          
          <select
            value={filterPriority}
            onChange={(e) => setFilterPriority(e.target.value)}
            className="px-2 py-1 text-sm bg-bg-secondary border border-border-primary rounded text-text-primary"
          >
            <option value="all">All Priority</option>
            <option value="high">High (7-10)</option>
            <option value="medium">Medium (4-6)</option>
            <option value="low">Low (0-3)</option>
          </select>
          
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as any)}
            className="px-2 py-1 text-sm bg-bg-secondary border border-border-primary rounded text-text-primary"
          >
            <option value="priority">Sort by Priority</option>
            <option value="created_at">Sort by Date</option>
            <option value="depth">Sort by Depth</option>
          </select>
          
          {/* Throttle Control */}
          <div className="flex items-center gap-2">
            <label className="text-sm text-text-secondary">Throttle:</label>
            {isEditingThrottle ? (
              <div className="flex items-center gap-1">
                <input
                  type="number"
                  min="0"
                  max="10000"
                  step="100"
                  value={throttleMs}
                  onChange={(e) => setThrottleMs(parseInt(e.target.value) || 0)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      updateThrottleMutation.mutate(throttleMs);
                    } else if (e.key === 'Escape') {
                      setIsEditingThrottle(false);
                    }
                  }}
                  className="w-20 px-2 py-1 text-sm bg-bg-secondary border border-border-primary rounded text-text-primary"
                  autoFocus
                />
                <span className="text-sm text-text-secondary">ms</span>
                <button
                  onClick={() => updateThrottleMutation.mutate(throttleMs)}
                  className="text-xs text-accent-primary hover:underline"
                  disabled={updateThrottleMutation.isPending}
                >
                  Save
                </button>
                <button
                  onClick={() => setIsEditingThrottle(false)}
                  className="text-xs text-text-tertiary hover:underline"
                >
                  Cancel
                </button>
              </div>
            ) : (
              <button
                onClick={() => setIsEditingThrottle(true)}
                className="text-sm text-accent-primary hover:underline"
              >
                {throttleMs}ms
              </button>
            )}
          </div>
          
          <button
            onClick={() => {
              setFilterStatus('all');
              setFilterPriority('all');
              setSortBy('priority');
            }}
            className="ml-auto text-sm text-accent-primary hover:underline"
          >
            Reset Filters
          </button>
        </div>
      </div>
      
      <CardBody>
        <div className="space-y-2 max-h-96 overflow-y-auto">
          {queue.length === 0 ? (
            <div className="text-center py-8 text-text-tertiary">
              <Globe className="w-12 h-12 mx-auto mb-3 opacity-50" />
              <p>No URLs in queue</p>
            </div>
          ) : (
            queue.map((item: any) => (
              <div 
                key={item.id} 
                className="flex items-center justify-between p-3 bg-bg-primary rounded-lg hover:bg-bg-tertiary transition-colors"
              >
                <div className="flex items-center gap-3 flex-1">
                  <input
                    type="checkbox"
                    checked={selectedItems.has(item.id)}
                    onChange={() => toggleItemSelection(item.id)}
                    className="rounded border-border-primary text-accent-primary"
                    disabled={item.status === 'processing'}
                  />
                  {getStatusIcon(item.status)}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-text-primary truncate">{item.url}</p>
                    <div className="flex items-center gap-2 mt-1">
                      <Badge variant={item.fetch_type === 'advanced' ? 'warning' : item.fetch_type === 'simple' ? 'success' : 'secondary'} size="sm">
                        {item.fetch_type || 'auto'}
                      </Badge>
                      <p className="text-xs text-text-tertiary">
                        Priority: {item.priority} · Depth: {item.depth || 0} · Added {new Date(item.created_at || item.added_at).toLocaleTimeString()}
                      </p>
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {getStatusBadge(item.status)}
                  <button
                    onClick={async () => {
                      await fetchSingleUrlMutation.mutateAsync(item.url);
                      refetchQueue();
                    }}
                    className="p-1 hover:bg-bg-secondary rounded transition-colors"
                    disabled={item.status === 'processing' || fetchSingleUrlMutation.isPending}
                    title="Fetch this URL now"
                  >
                    <Play className="w-4 h-4 text-accent-primary" />
                  </button>
                  <button
                    onClick={async () => {
                      await removeItemMutation.mutateAsync(item.id);
                      removeFromQueue(item.id);
                      refetchQueue(); // Force UI update
                    }}
                    className="p-1 hover:bg-bg-secondary rounded transition-colors"
                    disabled={item.status === 'processing'}
                    title="Remove from queue"
                  >
                    <Trash2 className="w-4 h-4 text-text-tertiary" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Queue Statistics */}
        {queueStatus && queue.length > 0 && queueStatus.status_counts && (
          <div className="mt-4 pt-4 border-t border-border-primary">
            <div className="grid grid-cols-4 gap-2 text-center">
              <div>
                <p className="text-lg font-semibold text-text-primary">
                  {queueStatus.status_counts?.pending || 0}
                </p>
                <p className="text-xs text-text-tertiary">Pending</p>
              </div>
              <div>
                <p className="text-lg font-semibold text-accent-warning">
                  {queueStatus.status_counts?.processing || 0}
                </p>
                <p className="text-xs text-text-tertiary">Processing</p>
              </div>
              <div>
                <p className="text-lg font-semibold text-accent-success">
                  {queueStatus.status_counts?.completed || 0}
                </p>
                <p className="text-xs text-text-tertiary">Completed</p>
              </div>
              <div>
                <p className="text-lg font-semibold text-accent-danger">
                  {queueStatus.status_counts?.failed || 0}
                </p>
                <p className="text-xs text-text-tertiary">Failed</p>
              </div>
            </div>
          </div>
        )}
      </CardBody>
    </Card>
  );
};

export const Fetcher: React.FC = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">URL Fetcher</h1>
        <p className="text-text-secondary mt-1">Fetch and analyze web content from multiple sources</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <UrlInput />
        <PreviewPanel />
      </div>

      <FetchQueue />
    </div>
  );
};