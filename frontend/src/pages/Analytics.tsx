import React from 'react';
import { BarChart3 } from 'lucide-react';

export const Analytics: React.FC = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">Analytics</h1>
        <p className="text-text-secondary mt-1">Advanced statistics and insights</p>
      </div>
      
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <BarChart3 className="w-16 h-16 text-text-tertiary mx-auto mb-4" />
          <p className="text-text-secondary">Analytics dashboard coming soon</p>
        </div>
      </div>
    </div>
  );
};