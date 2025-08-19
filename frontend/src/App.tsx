import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import { Layout } from '@/components/layout/Layout';
import { Dashboard } from '@/pages/Dashboard';
import { Fetcher } from '@/pages/Fetcher';

// Create a client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5, // 5 minutes
      gcTime: 1000 * 60 * 10, // 10 minutes
      retry: 3,
      refetchOnWindowFocus: false,
    },
  },
});

// Lazy load other pages
const Teams = React.lazy(() => import('@/pages/Teams').then(m => ({ default: m.Teams })));
const Players = React.lazy(() => import('@/pages/Players').then(m => ({ default: m.Players })));
const Games = React.lazy(() => import('@/pages/Games').then(m => ({ default: m.Games })));
const Audit = React.lazy(() => import('@/pages/Audit').then(m => ({ default: m.Audit })));
const Analytics = React.lazy(() => import('@/pages/Analytics').then(m => ({ default: m.Analytics })));
const Settings = React.lazy(() => import('@/pages/Settings').then(m => ({ default: m.Settings })));
const Admin = React.lazy(() => import('@/pages/Admin').then(m => ({ default: m.Admin })));
const AllUrls = React.lazy(() => import('@/pages/AllUrls'));

const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="fetcher" element={<Fetcher />} />
            <Route 
              path="all-urls" 
              element={
                <React.Suspense fallback={<PageLoader />}>
                  <AllUrls />
                </React.Suspense>
              } 
            />
            <Route 
              path="teams" 
              element={
                <React.Suspense fallback={<PageLoader />}>
                  <Teams />
                </React.Suspense>
              } 
            />
            <Route 
              path="players" 
              element={
                <React.Suspense fallback={<PageLoader />}>
                  <Players />
                </React.Suspense>
              } 
            />
            <Route 
              path="games" 
              element={
                <React.Suspense fallback={<PageLoader />}>
                  <Games />
                </React.Suspense>
              } 
            />
            <Route 
              path="audit" 
              element={
                <React.Suspense fallback={<PageLoader />}>
                  <Audit />
                </React.Suspense>
              } 
            />
            <Route 
              path="analytics" 
              element={
                <React.Suspense fallback={<PageLoader />}>
                  <Analytics />
                </React.Suspense>
              } 
            />
            <Route 
              path="settings" 
              element={
                <React.Suspense fallback={<PageLoader />}>
                  <Settings />
                </React.Suspense>
              } 
            />
            <Route 
              path="admin" 
              element={
                <React.Suspense fallback={<PageLoader />}>
                  <Admin />
                </React.Suspense>
              } 
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
      <ReactQueryDevtools initialIsOpen={false} />
    </QueryClientProvider>
  );
};

const PageLoader: React.FC = () => {
  return (
    <div className="flex items-center justify-center min-h-[60vh]">
      <div className="text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-accent-primary mx-auto"></div>
        <p className="mt-4 text-text-secondary">Loading...</p>
      </div>
    </div>
  );
};

export default App;