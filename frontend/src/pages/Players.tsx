import React from 'react';
import { Users } from 'lucide-react';

export const Players: React.FC = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">Players</h1>
        <p className="text-text-secondary mt-1">Manage player rosters and statistics</p>
      </div>
      
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <Users className="w-16 h-16 text-text-tertiary mx-auto mb-4" />
          <p className="text-text-secondary">Player management coming soon</p>
        </div>
      </div>
    </div>
  );
};