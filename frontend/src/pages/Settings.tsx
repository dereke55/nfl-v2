import React from 'react';
import { Settings as SettingsIcon } from 'lucide-react';

export const Settings: React.FC = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">Settings</h1>
        <p className="text-text-secondary mt-1">Configure application preferences</p>
      </div>
      
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <SettingsIcon className="w-16 h-16 text-text-tertiary mx-auto mb-4" />
          <p className="text-text-secondary">Settings page coming soon</p>
        </div>
      </div>
    </div>
  );
};