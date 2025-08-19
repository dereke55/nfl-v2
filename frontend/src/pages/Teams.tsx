import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Shield, Plus, Search } from 'lucide-react';
import { Card, CardHeader, CardBody } from '@/components/common/Card';
import { Button } from '@/components/common/Button';
import { Input } from '@/components/common/Input';
import { Badge } from '@/components/common/Badge';
import { apiClient } from '@/api/client';
import { Team } from '@/api/types';

export const Teams: React.FC = () => {
  const { data: teams, isLoading } = useQuery<Team[]>({
    queryKey: ['teams'],
    queryFn: () => apiClient.get('/api/v1/teams'),
  });

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Teams</h1>
          <p className="text-text-secondary mt-1">Manage NFL teams and their information</p>
        </div>
        <Button variant="primary" icon={<Plus className="w-4 h-4" />}>
          Add Team
        </Button>
      </div>

      {/* Search and Filters */}
      <Card>
        <CardBody>
          <div className="flex gap-4">
            <Input
              placeholder="Search teams..."
              icon={<Search className="w-4 h-4" />}
              className="flex-1"
            />
            <Button variant="secondary">AFC</Button>
            <Button variant="secondary">NFC</Button>
          </div>
        </CardBody>
      </Card>

      {/* Teams Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
        {isLoading ? (
          <div className="col-span-full text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-accent-primary mx-auto"></div>
          </div>
        ) : teams?.map((team) => (
          <Card key={team.id} hoverable>
            <CardBody>
              <div className="flex items-start justify-between mb-4">
                <div className="w-12 h-12 bg-accent-primary/20 rounded-lg flex items-center justify-center">
                  <Shield className="w-6 h-6 text-accent-primary" />
                </div>
                <Badge variant={team.conference === 'AFC' ? 'primary' : 'warning'}>
                  {team.conference}
                </Badge>
              </div>
              <h3 className="font-semibold text-text-primary">{team.name}</h3>
              <p className="text-sm text-text-secondary">{team.city}</p>
              <div className="mt-3 flex items-center justify-between">
                <span className="text-xs text-text-tertiary">{team.division} Division</span>
                <span className="text-lg font-bold text-text-primary">{team.abbreviation}</span>
              </div>
            </CardBody>
          </Card>
        ))}
      </div>
    </div>
  );
};