import React from 'react';
import { Calendar } from 'lucide-react';

export const Games: React.FC = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">Games</h1>
        <p className="text-text-secondary mt-1">View and manage game schedules and results</p>
      </div>
      
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <Calendar className="w-16 h-16 text-text-tertiary mx-auto mb-4" />
          <p className="text-text-secondary">Game schedule coming soon</p>
        </div>
      </div>
    </div>
  );
};