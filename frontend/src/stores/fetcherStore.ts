import { create } from 'zustand';
import { devtools } from 'zustand/middleware';

interface FetchQueueItem {
  id: string;
  url: string;
  priority: 'low' | 'normal' | 'high';
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress?: number;
  error?: string;
  addedAt: Date;
  startedAt?: Date;
  completedAt?: Date;
}

interface FetcherState {
  // Queue management
  queue: FetchQueueItem[];
  activeJobs: number;
  maxConcurrent: number;
  
  // Preview state
  previewUrl: string;
  previewLoading: boolean;
  previewData: {
    links?: string[];
    metadata?: Record<string, any>;
    headers?: Record<string, string>;
    content?: string;
  } | null;
  
  // Statistics
  stats: {
    totalProcessed: number;
    successCount: number;
    failureCount: number;
    averageDuration: number;
  };
  
  // Actions
  addToQueue: (urls: string[], priority?: 'low' | 'normal' | 'high') => void;
  removeFromQueue: (id: string) => void;
  clearQueue: () => void;
  updateQueueItem: (id: string, updates: Partial<FetchQueueItem>) => void;
  
  setPreviewUrl: (url: string) => void;
  setPreviewLoading: (loading: boolean) => void;
  setPreviewData: (data: any) => void;
  clearPreview: () => void;
  
  setMaxConcurrent: (max: number) => void;
  updateStats: (success: boolean, duration?: number) => void;
  resetStats: () => void;
}

export const useFetcherStore = create<FetcherState>()(
  devtools(
    (set, get) => ({
      // Initial state
      queue: [],
      activeJobs: 0,
      maxConcurrent: 5,
      previewUrl: '',
      previewLoading: false,
      previewData: null,
      stats: {
        totalProcessed: 0,
        successCount: 0,
        failureCount: 0,
        averageDuration: 0,
      },
      
      // Queue actions
      addToQueue: (urls, priority = 'normal') => {
        const newItems: FetchQueueItem[] = urls.map(url => ({
          id: Math.random().toString(36).substr(2, 9),
          url,
          priority,
          status: 'pending' as const,
          addedAt: new Date(),
        }));
        
        set((state) => ({
          queue: [...state.queue, ...newItems].sort((a, b) => {
            // Sort by priority then by time added
            const priorityOrder = { high: 0, normal: 1, low: 2 };
            if (priorityOrder[a.priority] !== priorityOrder[b.priority]) {
              return priorityOrder[a.priority] - priorityOrder[b.priority];
            }
            return a.addedAt.getTime() - b.addedAt.getTime();
          })
        }));
      },
      
      removeFromQueue: (id) => set((state) => ({
        queue: state.queue.filter(item => item.id !== id)
      })),
      
      clearQueue: () => set({ queue: [] }),
      
      updateQueueItem: (id, updates) => set((state) => ({
        queue: state.queue.map(item => 
          item.id === id ? { ...item, ...updates } : item
        )
      })),
      
      // Preview actions
      setPreviewUrl: (url) => set({ previewUrl: url }),
      
      setPreviewLoading: (loading) => set({ previewLoading: loading }),
      
      setPreviewData: (data) => set({ previewData: data }),
      
      clearPreview: () => set({
        previewUrl: '',
        previewLoading: false,
        previewData: null,
      }),
      
      // Settings actions
      setMaxConcurrent: (max) => set({ maxConcurrent: max }),
      
      // Stats actions
      updateStats: (success, duration) => {
        const currentStats = get().stats;
        const newTotal = currentStats.totalProcessed + 1;
        const newSuccess = success ? currentStats.successCount + 1 : currentStats.successCount;
        const newFailure = success ? currentStats.failureCount : currentStats.failureCount + 1;
        
        let newAverage = currentStats.averageDuration;
        if (duration && success) {
          newAverage = (currentStats.averageDuration * currentStats.successCount + duration) / newSuccess;
        }
        
        set({
          stats: {
            totalProcessed: newTotal,
            successCount: newSuccess,
            failureCount: newFailure,
            averageDuration: newAverage,
          }
        });
      },
      
      resetStats: () => set({
        stats: {
          totalProcessed: 0,
          successCount: 0,
          failureCount: 0,
          averageDuration: 0,
        }
      }),
    }),
    {
      name: 'fetcher-store',
    }
  )
);