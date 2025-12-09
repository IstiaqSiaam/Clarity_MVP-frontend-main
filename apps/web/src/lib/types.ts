export type UserType = 'individual' | 'therapist' | 'coach' | 'team';

export interface AuthUser {
  id: number;
  name: string;
  email: string;
  type: UserType;
  plan: string;
}

export interface AnalysisData {
  sentiment: number;
  themes: string[];
  summary?: string;
  analyzed_at?: string;
}

export interface JournalEntry {
  id: string;
  user_id?: string;
  text: string;
  created_at: string;
  updated_at: string;
  enc_blob?: string | null;
  analysis?: AnalysisData | null;
}

export interface JournalEntryList {
  entries: JournalEntry[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface MoodTrendPoint {
  date: string;
  average_sentiment: number;
  entry_count: number;
  mood_label: string;
}

export interface MoodTrendResponse {
  period: {
    start_date: string;
    end_date: string;
    days: number;
  };
  overall_statistics: {
    average_sentiment: number;
    total_entries: number;
    entries_with_analysis: number;
    mood_label: string;
  };
  daily_trend: MoodTrendPoint[];
}

export interface ThemeCount {
  theme: string;
  count: number;
  percentage?: number;
}

export interface ThemeAnalysisResponse {
  period: {
    start_date: string;
    end_date: string;
    days: number;
  };
  statistics: {
    total_entries: number;
    total_themes: number;
    unique_themes: number;
  };
  top_themes: ThemeCount[];
  positive_themes: ThemeCount[];
  negative_themes: ThemeCount[];
  theme_distribution: {
    positive: number;
    negative: number;
    neutral: number;
  };
}

export interface SuggestionItem {
  category: string;
  priority: 'low' | 'medium' | 'high';
  title: string;
  description: string;
  action?: string;
}

export interface InsightItem {
  type: string;
  insight: string;
}

export interface SuggestionsResponse {
  analysis_period: {
    start_date: string;
    end_date: string;
    days: number;
  };
  mood_summary: {
    average_sentiment: number;
    mood_label: string;
    trend: 'improving' | 'declining' | 'stable';
    trend_change: number;
    total_entries: number;
  } | null;
  suggestions: SuggestionItem[];
  insights: InsightItem[];
  top_themes: ThemeCount[];
  message?: string;
}

export interface TherapistPermissions {
  read_journals: boolean;
  view_analytics: boolean;
  add_notes: boolean;
}

export interface TherapistInfo {
  id: number;
  name: string;
  email: string;
  user_type: UserType;
  status: string;
  since: string;
  permissions: TherapistPermissions;
}

export interface TherapistListResponse {
  therapists: TherapistInfo[];
  total: number;
  active: number;
  pending: number;
}

export interface ClientInfo {
  id: number;
  name: string;
  email: string;
  status: string;
  since: string;
  permissions: TherapistPermissions;
  last_journal_entry?: string | null;
  recent_mood?: string | null;
  entry_count: number;
}

export interface ClientListResponse {
  clients: ClientInfo[];
  total: number;
  active: number;
  pending: number;
}

export interface SessionNote {
  id: string;
  therapist_id: number;
  client_id: number;
  session_date: string;
  content: string;
  mood_observation?: string | null;
  tags: string[];
  created_at: string;
  updated_at?: string | null;
}

export interface SessionNoteListResponse {
  notes: SessionNote[];
  total: number;
  page: number;
  pages: number;
}

export interface ClientMoodTrendPoint {
  date: string;
  sentiment: number;
  mood: string;
}

export interface ClientMoodTrendResponse {
  period: { start: string; end: string; days: number };
  data_points: ClientMoodTrendPoint[];
  statistics: {
    count: number;
    average: number;
    trend: string;
  };
}

export interface ClientThemeBreakdownResponse {
  period: { start: string; end: string; days: number };
  total_entries: number;
  themes: { theme: string; count: number; percentage: number }[];
}
