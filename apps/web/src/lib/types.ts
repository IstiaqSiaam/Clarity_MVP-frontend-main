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
  view_goals?: boolean;
  suggest_goals?: boolean;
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

export type GoalCategory = 'mental_health' | 'behavioral' | 'social' | 'professional' | 'custom';

export type GoalStatus = 'active' | 'completed' | 'paused' | 'abandoned';

export interface GoalMilestone {
  title: string;
  completed: boolean;
  completed_at?: string | null;
}

export interface GoalSummary {
  id: string;
  user_id: number;
  title: string;
  description: string;
  category: GoalCategory | string;
  target_date?: string | null;
  status: GoalStatus | string;
  progress: number;
  milestones: GoalMilestone[];
  created_at: string;
  updated_at: string;
  created_by: string;
  completed_at?: string | null;
}

export interface GoalListResponse {
  goals: GoalSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface GoalProgressEntry {
  id: string;
  goal_id: string;
  user_id: number;
  progress: number;
  note: string;
  journal_entry_id?: string | null;
  created_at: string;
  created_by: string;
}

export interface GoalWithProgressResponse {
  goal: GoalSummary;
  progress_history: GoalProgressEntry[];
}

export interface CreateGoalPayload {
  title: string;
  description: string;
  category: GoalCategory;
  target_date?: string;
  milestones?: GoalMilestone[];
}

export interface ProgressUpdatePayload {
  progress: number;
  note: string;
  journal_entry_id?: string;
}

export interface GoalOverviewAnalytics {
  total_goals: number;
  by_status: Record<string, number>;
  by_category: Record<string, number>;
  completion_rate: number;
  average_progress: number;
  recently_completed: {
    id: string;
    title: string;
    category: string;
    completed_at: string;
    days_to_complete?: number;
  }[];
}

export interface TherapistGoalAnalytics {
  client_id: number;
  overview: {
    total_goals: number;
    by_status: Record<string, number>;
    by_category: Record<string, number>;
    completion_rate: number;
    average_progress: number;
  };
  active_goals: {
    count: number;
    average_progress: number;
    stalled_count: number;
  };
  stalled_goals: {
    id: string;
    title: string;
    days_since_update: number;
    current_progress: number;
  }[];
  therapist_suggested_goals: {
    total_suggested: number;
    completed: number;
    active: number;
    acceptance_rate: number;
  };
  recent_completions: {
    goal_id: string;
    title: string;
    category: string;
    completed_at: string;
  }[];
}
