// API Type Definitions

export interface Team {
  id: string;
  name: string;
  city: string;
  abbreviation: string;
  conference: 'AFC' | 'NFC';
  division: 'North' | 'South' | 'East' | 'West';
  logo_url?: string;
  primary_color?: string;
  secondary_color?: string;
  stadium?: string;
  head_coach?: string;
  created_at: string;
  updated_at: string;
}

export interface Player {
  id: string;
  name: string;
  team_id: string;
  position: string;
  jersey_number?: number;
  height?: string;
  weight?: number;
  age?: number;
  experience?: number;
  college?: string;
  status: 'active' | 'injured' | 'inactive';
  created_at: string;
  updated_at: string;
}

export interface Game {
  id: string;
  home_team_id: string;
  away_team_id: string;
  home_score?: number;
  away_score?: number;
  week: number;
  season: number;
  game_date: string;
  status: 'scheduled' | 'in_progress' | 'completed' | 'postponed';
  stadium?: string;
  weather?: string;
  created_at: string;
  updated_at: string;
}

export interface FetchHistoryRecord {
  id: number;
  url: string;
  domain: string;
  path?: string;
  status: 'success' | 'failed' | 'cached' | 'pending';
  status_code?: number;
  content_type?: string;
  content_length?: number;
  fetch_duration_ms?: number;
  error_message?: string;
  source_module?: string;
  created_at: string;
  fetched_at?: string;
  from_cache: boolean;
}

export interface AuditRecord {
  id: number;
  entity_type: 'team' | 'player' | 'game';
  entity_id: string;
  operation: 'create' | 'update' | 'delete';
  field_name?: string;
  old_value?: any;
  new_value?: any;
  source: string;
  confidence_score?: number;
  conflict_resolved?: boolean;
  timestamp: string;
  user_id?: string;
}

export interface DashboardStats {
  totalTeams: number;
  totalPlayers: number;
  totalGames: number;
  lastFetchTime?: string;
  fetchQueueSize: number;
  failedFetches: number;
  successRate: number;
  cacheHitRate: number;
}

export interface FetchStats {
  total_fetches: number;
  successful_fetches: number;
  failed_fetches: number;
  cached_hits: number;
  success_rate: number;
  cache_hit_rate: number;
  average_duration_ms: number;
  total_bytes: number;
  total_size_mb: number;
  domains: Record<string, number>;
  status_codes: Record<string, number>;
  recent_errors: string[];
}

export interface FetchRequest {
  url: string;
  force_refresh?: boolean;
  headers?: Record<string, string>;
  source_module?: string;
}

export interface BulkFetchRequest {
  urls: string[];
  force_refresh?: boolean;
  max_concurrent?: number;
  source_module?: string;
}

export interface FetchResult {
  url: string;
  success: boolean;
  status_code?: number;
  content_type?: string;
  content_length?: number;
  from_cache?: boolean;
  elapsed_ms?: number;
  text?: string;
  headers?: Record<string, string>;
  error?: string;
}

export interface ApiError {
  message: string;
  code?: string;
  details?: any;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

export interface QueryParams {
  page?: number;
  per_page?: number;
  sort?: string;
  order?: 'asc' | 'desc';
  search?: string;
  [key: string]: any;
}