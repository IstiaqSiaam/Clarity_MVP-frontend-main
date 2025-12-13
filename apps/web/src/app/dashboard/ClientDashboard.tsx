'use client';

import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react';
import api from '@/lib/api';
import {
  AnalysisData,
  AuthUser,
  JournalEntry,
  MoodTrendPoint,
  MoodTrendResponse,
  SessionNote,
  SessionNoteListResponse,
  SuggestionItem,
  SuggestionsResponse,
  TherapistInfo,
  TherapistListResponse,
  TherapistPermissions,
  ThemeAnalysisResponse,
  ThemeCount,
} from '@/lib/types';
import { ClientGoalsPanel } from './components/ClientGoalsPanel';

const ANALYTICS_DAY_OPTIONS = [7, 30, 90];
const SUGGESTIONS_DAY_OPTIONS = [7, 14, 30, 60, 90];

const defaultPermissions: TherapistPermissions = {
  read_journals: true,
  view_analytics: true,
  add_notes: false,
  view_goals: true,
  suggest_goals: false,
};

const getTitle = (text: string) => text.split('\n')[0];
const getContent = (text: string) => text.split('\n').slice(1).join('\n');

const getSentimentColor = (sentiment: number) => {
  if (sentiment > 0.5) return 'bg-green-500';
  if (sentiment > 0.1) return 'bg-green-200';
  if (sentiment < -0.5) return 'bg-red-500';
  if (sentiment < -0.1) return 'bg-red-200';
  return 'bg-gray-200';
};

function StatChip({ label, value, accent }: { label: string; value: string; accent?: string }) {
  return (
    <div className={`flex flex-col rounded-lg border p-3 ${accent || 'border-gray-200'}`}>
      <span className="text-xs uppercase tracking-wide text-gray-500">{label}</span>
      <span className="text-xl font-semibold">{value}</span>
    </div>
  );
}

function MoodLineChart({ points }: { points: MoodTrendPoint[] }) {
  if (!points.length) {
    return <p className="text-sm text-gray-500">No analyzed entries for this period.</p>;
  }

  const width = 600;
  const height = 200;
  const padding = 20;
  const sentiments = points.map((p) => p.average_sentiment);
  const minSentiment = Math.min(...sentiments, -1);
  const maxSentiment = Math.max(...sentiments, 1);
  const xStep = (width - padding * 2) / Math.max(points.length - 1, 1);

  const pathD = points
    .map((point, idx) => {
      const x = padding + idx * xStep;
      const normalized =
        maxSentiment === minSentiment
          ? 0.5
          : (point.average_sentiment - minSentiment) / (maxSentiment - minSentiment);
      const y = height - padding - normalized * (height - padding * 2);
      return `${idx === 0 ? 'M' : 'L'}${x},${y}`;
    })
    .join(' ');

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-48" role="img" aria-label="Mood trend line chart">
      <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} className="stroke-gray-200" />
      <line x1={padding} y1={padding} x2={padding} y2={height - padding} className="stroke-gray-200" />
      <path d={pathD} className="stroke-blue-500 fill-none" strokeWidth={2} />
      {points.map((point, idx) => {
        const x = padding + idx * xStep;
        const normalized =
          maxSentiment === minSentiment
            ? 0.5
            : (point.average_sentiment - minSentiment) / (maxSentiment - minSentiment);
        const y = height - padding - normalized * (height - padding * 2);
        return <circle key={point.date} cx={x} cy={y} r={4} className="fill-blue-500" />;
      })}
    </svg>
  );
}

function ThemeBarList({
  title,
  themes,
  highlight,
}: {
  title: string;
  themes: ThemeCount[];
  highlight: string;
}) {
  if (!themes.length) {
    return (
      <div>
        <h3 className="font-semibold mb-2">{title}</h3>
        <p className="text-sm text-gray-500">No data.</p>
      </div>
    );
  }

  const maxCount = Math.max(...themes.map((t) => t.count));

  return (
    <div>
      <h3 className="font-semibold mb-2">{title}</h3>
      <div className="space-y-2">
        {themes.map((theme) => (
          <div key={theme.theme}>
            <div className="flex justify-between text-sm">
              <span className="capitalize">{theme.theme}</span>
              <span>{theme.count}</span>
            </div>
            <div className="h-2 bg-gray-100 rounded">
              <div className={`h-full rounded ${highlight}`} style={{ width: `${(theme.count / maxCount) * 100}%` }} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

const PRIORITY_COLORS: Record<SuggestionItem['priority'], string> = {
  high: 'bg-red-100 text-red-700 border border-red-200',
  medium: 'bg-yellow-100 text-yellow-700 border border-yellow-200',
  low: 'bg-green-100 text-green-700 border border-green-200',
};

function SuggestionCard({ suggestion }: { suggestion: SuggestionItem }) {
  return (
    <div className={`p-4 rounded-lg ${PRIORITY_COLORS[suggestion.priority]}`}>
      <div className="flex justify-between items-center">
        <span className="text-xs uppercase tracking-wide">{suggestion.category.replace('_', ' ')}</span>
        <span className="text-xs font-semibold">{suggestion.priority} priority</span>
      </div>
      <h4 className="text-lg font-semibold mt-2">{suggestion.title}</h4>
      <p className="text-sm mt-1">{suggestion.description}</p>
      {suggestion.action && <p className="text-sm font-medium mt-2">Action: {suggestion.action}</p>}
    </div>
  );
}

function InsightList({ insights }: { insights: { type: string; insight: string }[] }) {
  if (!insights.length) {
    return <p className="text-sm text-gray-500">No insights generated yet.</p>;
  }
  return (
    <ul className="space-y-2">
      {insights.map((insight, idx) => (
        <li key={`${insight.type}-${idx}`} className="p-3 bg-gray-50 rounded-lg">
          <span className="text-xs uppercase tracking-wide text-gray-500">{insight.type.replace('_', ' ')}</span>
          <p className="text-sm mt-1">{insight.insight}</p>
        </li>
      ))}
    </ul>
  );
}

interface ClientDashboardProps {
  user: AuthUser;
}

export function ClientDashboard({ user }: ClientDashboardProps) {
  const [entries, setEntries] = useState<JournalEntry[]>([]);
  const [activeTab, setActiveTab] = useState<
    'journal' | 'analytics' | 'suggestions' | 'connections' | 'goals'
  >('journal');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedEntry, setSelectedEntry] = useState<JournalEntry | null>(null);
  const [newEntryContent, setNewEntryContent] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [analyticsDays, setAnalyticsDays] = useState(30);
  const [moodTrend, setMoodTrend] = useState<MoodTrendResponse | null>(null);
  const [themeAnalysis, setThemeAnalysis] = useState<ThemeAnalysisResponse | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsError, setAnalyticsError] = useState<string | null>(null);
  const [suggestionsDays, setSuggestionsDays] = useState(30);
  const [suggestionsData, setSuggestionsData] = useState<SuggestionsResponse | null>(null);
  const [suggestionsLoading, setSuggestionsLoading] = useState(false);
  const [suggestionsError, setSuggestionsError] = useState<string | null>(null);

  const [therapists, setTherapists] = useState<TherapistInfo[]>([]);
  const [therapistsLoading, setTherapistsLoading] = useState(false);
  const [therapistsError, setTherapistsError] = useState<string | null>(null);
  const [inviteEmail, setInviteEmail] = useState('');
  const [invitePermissions, setInvitePermissions] = useState<TherapistPermissions>(defaultPermissions);
  const [inviteMessage, setInviteMessage] = useState<string | null>(null);

  const [sessionNotes, setSessionNotes] = useState<SessionNote[]>([]);
  const [notesLoading, setNotesLoading] = useState(false);
  const [notesError, setNotesError] = useState<string | null>(null);

  const fetchEntries = useCallback(async () => {
    try {
      const response = (await api.get('/journal')) as { entries: JournalEntry[] };
      setEntries(response.entries);
    } catch (error) {
      console.error('Failed to fetch journal entries', error);
    }
  }, []);

  const fetchAnalytics = useCallback(async () => {
    setAnalyticsLoading(true);
    setAnalyticsError(null);
    try {
      const [mood, themes] = await Promise.all([
        api.get(`/analytics/mood-trend?days=${analyticsDays}`),
        api.get(`/analytics/themes?days=${analyticsDays}`),
      ]);
      setMoodTrend(mood as MoodTrendResponse);
      setThemeAnalysis(themes as ThemeAnalysisResponse);
    } catch (error) {
      console.error('Failed to load analytics', error);
      setAnalyticsError('Unable to load analytics right now.');
    } finally {
      setAnalyticsLoading(false);
    }
  }, [analyticsDays]);

  const fetchSuggestions = useCallback(async () => {
    setSuggestionsLoading(true);
    setSuggestionsError(null);
    try {
      const response = (await api.get(`/analytics/suggestions?days=${suggestionsDays}`)) as SuggestionsResponse;
      setSuggestionsData(response);
    } catch (error) {
      console.error('Failed to load suggestions', error);
      setSuggestionsError('Unable to load suggestions right now.');
    } finally {
      setSuggestionsLoading(false);
    }
  }, [suggestionsDays]);

  const fetchTherapists = useCallback(async () => {
    setTherapistsLoading(true);
    setTherapistsError(null);
    try {
      const response = (await api.get('/client/therapists')) as TherapistListResponse;
      setTherapists(response.therapists);
    } catch (error) {
      console.error('Failed to load therapists', error);
      setTherapistsError('Unable to load therapists');
    } finally {
      setTherapistsLoading(false);
    }
  }, []);

  const fetchSessionNotes = useCallback(async () => {
    setNotesLoading(true);
    setNotesError(null);
    try {
      const response = (await api.get('/client/session-notes')) as SessionNoteListResponse;
      setSessionNotes(response.notes);
    } catch (error) {
      console.error('Failed to load session notes', error);
      setNotesError('Unable to load session notes');
    } finally {
      setNotesLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchEntries();
  }, [fetchEntries]);

  useEffect(() => {
    if (activeTab === 'analytics') {
      fetchAnalytics();
    } else if (activeTab === 'suggestions') {
      fetchSuggestions();
    } else if (activeTab === 'connections') {
      fetchTherapists();
      fetchSessionNotes();
    }
  }, [activeTab, fetchAnalytics, fetchSuggestions, fetchTherapists, fetchSessionNotes]);

  const handleCreateNewEntry = () => {
    setSelectedEntry(null);
    setNewEntryContent('');
    setIsModalOpen(true);
  };

  const handleEditEntry = (entry: JournalEntry) => {
    setSelectedEntry(entry);
    setNewEntryContent(entry.text);
    setIsModalOpen(true);
  };

  const handleDeleteEntry = async (id: string) => {
    if (window.confirm('Are you sure you want to delete this entry?')) {
      try {
        await api.delete(`/journal/${id}`);
        fetchEntries();
      } catch (error) {
        console.error('Failed to delete journal entry', error);
      }
    }
  };

  const handleSaveEntry = async () => {
    try {
      if (selectedEntry) {
        await api.put(`/journal/${selectedEntry.id}`, { text: newEntryContent });
      } else {
        await api.post('/journal', { text: newEntryContent });
      }
      fetchEntries();
      setIsModalOpen(false);
    } catch (error) {
      console.error('Failed to save journal entry', error);
    }
  };

  const filteredEntries = useMemo(() => {
    const searchTermLower = searchTerm.toLowerCase();
    return entries.filter((entry) => {
      const textLower = entry.text.toLowerCase();
      const themesLower = entry.analysis?.themes.map((t) => t.toLowerCase()) || [];
      return textLower.includes(searchTermLower) || themesLower.some((theme) => theme.includes(searchTermLower));
    });
  }, [entries, searchTerm]);

  const handleInviteSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setInviteMessage(null);
    try {
      await api.post('/client/invite-therapist', {
        therapist_email: inviteEmail,
        permissions: invitePermissions,
      });
      setInviteMessage('Therapist invited successfully.');
      setInviteEmail('');
      setInvitePermissions(defaultPermissions);
      fetchTherapists();
    } catch (error: any) {
      console.error('Failed to invite therapist', error);
      setInviteMessage(error?.message || 'Failed to invite therapist.');
    }
  };

  const togglePermission = async (therapistId: number, permission: keyof TherapistPermissions, value: boolean) => {
    try {
      const therapist = therapists.find((t) => t.id === therapistId);
      if (!therapist) return;
      const updatedPermissions = { ...therapist.permissions, [permission]: value };
      await api.patch(`/client/therapists/${therapistId}/permissions`, { permissions: updatedPermissions });
      setTherapists((prev) => prev.map((t) => (t.id === therapistId ? { ...t, permissions: updatedPermissions } : t)));
    } catch (error) {
      console.error('Failed to update permissions', error);
      alert('Unable to update permissions.');
    }
  };

  const handleRevokeTherapist = async (therapistId: number) => {
    if (!window.confirm('Revoke access for this therapist?')) return;
    try {
      await api.delete(`/client/therapists/${therapistId}`);
      fetchTherapists();
    } catch (error) {
      console.error('Failed to revoke therapist', error);
      alert('Unable to revoke access.');
    }
  };

  const renderConnectionsTab = () => (
    <div className="space-y-6">
      <div className="p-4 border rounded-lg">
        <h3 className="text-lg font-semibold mb-4">Invite a Therapist or Coach</h3>
        <form className="space-y-4" onSubmit={handleInviteSubmit}>
          <div>
            <label className="block text-sm font-medium text-gray-700">Therapist Email</label>
            <input
              type="email"
              required
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              className="w-full border rounded-lg px-3 py-2 mt-1"
              placeholder="therapist@example.com"
            />
          </div>
          <div>
            <p className="text-sm font-medium text-gray-700 mb-2">Permissions</p>
            <div className="grid gap-2 md:grid-cols-3">
              {(
                [
                  ['read_journals', 'Read journal entries'],
                  ['view_analytics', 'View analytics'],
                  ['add_notes', 'Add session notes'],
                ] as [keyof TherapistPermissions, string][]
              ).map(([key, label]) => (
                <label key={key} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={invitePermissions[key]}
                    onChange={(e) => setInvitePermissions((prev) => ({ ...prev, [key]: e.target.checked }))}
                  />
                  {label}
                </label>
              ))}
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button type="submit" className="px-4 py-2 bg-blue-500 text-white rounded-lg">
              Send Invite
            </button>
            {inviteMessage && <span className="text-sm text-gray-600">{inviteMessage}</span>}
          </div>
        </form>
      </div>

      <div className="p-4 border rounded-lg">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold">Your Therapists</h3>
          <button onClick={fetchTherapists} className="text-sm text-blue-600 hover:underline">
            Refresh
          </button>
        </div>
        {therapistsLoading && <p>Loading therapists...</p>}
        {therapistsError && <p className="text-red-500">{therapistsError}</p>}
        {!therapistsLoading && !therapists.length && <p className="text-sm text-gray-500">No therapists added yet.</p>}
        <div className="space-y-4">
          {therapists.map((therapist) => (
            <div key={therapist.id} className="p-4 border rounded-lg">
              <div className="flex justify-between items-start">
                <div>
                  <h4 className="font-semibold">{therapist.name}</h4>
                  <p className="text-sm text-gray-500">{therapist.email}</p>
                  <p className="text-xs uppercase text-gray-400">{therapist.user_type}</p>
                </div>
                <div className="text-right">
                  <span
                    className={`px-2 py-1 text-xs rounded-full capitalize ${
                      therapist.status === 'active'
                        ? 'bg-green-100 text-green-700'
                        : therapist.status === 'pending'
                        ? 'bg-yellow-100 text-yellow-700'
                        : 'bg-red-100 text-red-700'
                    }`}
                  >
                    {therapist.status}
                  </span>
                  <button
                    className="block text-xs text-red-500 mt-2 hover:underline"
                    onClick={() => handleRevokeTherapist(therapist.id)}
                  >
                    Revoke
                  </button>
                </div>
              </div>
              <div className="mt-4">
                <p className="text-sm font-medium text-gray-700 mb-2">Permissions</p>
                <div className="flex flex-wrap gap-4 text-sm">
                  {(
                    [
                      ['read_journals', 'Read journals'],
                      ['view_analytics', 'View analytics'],
                      ['add_notes', 'Add notes'],
                    ] as [keyof TherapistPermissions, string][]
                  ).map(([key, label]) => (
                    <label key={key} className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={therapist.permissions[key]}
                        onChange={(e) => togglePermission(therapist.id, key, e.target.checked)}
                      />
                      {label}
                    </label>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="p-4 border rounded-lg">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold">Session Notes About You</h3>
          <button onClick={fetchSessionNotes} className="text-sm text-blue-600 hover:underline">
            Refresh
          </button>
        </div>
        {notesLoading && <p>Loading session notes...</p>}
        {notesError && <p className="text-red-500">{notesError}</p>}
        {!notesLoading && !sessionNotes.length && <p className="text-sm text-gray-500">No notes yet.</p>}
        <div className="space-y-4">
          {sessionNotes.map((note) => (
            <div key={note.id} className="border rounded-lg p-3">
              <div className="flex justify-between text-sm text-gray-500">
                <span>{new Date(note.session_date).toLocaleDateString()}</span>
                <span>Therapist #{note.therapist_id}</span>
              </div>
              <p className="mt-2 text-sm whitespace-pre-line">{note.content}</p>
              {note.mood_observation && (
                <p className="mt-2 text-xs text-gray-500">Mood: {note.mood_observation}</p>
              )}
              {note.tags.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {note.tags.map((tag) => (
                    <span key={tag} className="text-xs px-2 py-0.5 bg-gray-100 rounded-full">
                      {tag}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );

  return (
    <div className="container mx-auto p-4">
      <div className="flex justify-between items-center mb-4">
        <h1 className="text-2xl font-bold">Journal Dashboard</h1>
        {activeTab === 'journal' && (
          <button onClick={handleCreateNewEntry} className="px-4 py-2 bg-blue-500 text-white rounded-lg">
            New Entry
          </button>
        )}
      </div>

      <div className="flex gap-2 mb-4">
        {[
          { label: 'Journal', value: 'journal' },
          { label: 'Analytics', value: 'analytics' },
          { label: 'Suggestions', value: 'suggestions' },
          { label: 'Goals', value: 'goals' },
          { label: 'Connections', value: 'connections' },
        ].map((tab) => (
          <button
            key={tab.value}
            onClick={() => setActiveTab(tab.value as typeof activeTab)}
            className={`px-4 py-2 rounded-lg border ${
              activeTab === tab.value ? 'bg-blue-500 text-white border-blue-500' : 'bg-white text-gray-600'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === 'journal' && (
        <>
          <div className="mb-4">
            <input
              type="text"
              placeholder="Search entries..."
              className="w-full p-2 border rounded-lg"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
          <div className="grid gap-4">
            {filteredEntries.map((entry) => (
              <div key={entry.id} className="p-4 border rounded-lg">
                <h2 className="font-bold">{getTitle(entry.text)}</h2>
                <p className="text-sm text-gray-500">{new Date(entry.created_at).toLocaleDateString()}</p>
                <p className="mt-2 whitespace-pre-line">{getContent(entry.text).substring(0, 100)}...</p>
                {entry.analysis && (
                  <div className="mt-4">
                    <h3 className="font-semibold">Analysis</h3>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold">Sentiment:</span>
                      <span className={`px-2 py-1 text-xs font-semibold rounded-full ${getSentimentColor(entry.analysis.sentiment)}`}>
                        {entry.analysis.sentiment.toFixed(2)}
                      </span>
                    </div>
                    <div className="mt-2">
                      <span className="font-semibold">Themes:</span>
                      <div className="flex flex-wrap gap-2 mt-1">
                        {entry.analysis.themes.map((theme) => (
                          <span key={theme} className="px-2 py-1 bg-gray-200 text-xs rounded-full">
                            {theme}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
                <div className="mt-4 flex gap-2">
                  <button onClick={() => handleEditEntry(entry)} className="px-2 py-1 bg-yellow-500 text-white rounded-lg">
                    Edit
                  </button>
                  <button onClick={() => handleDeleteEntry(entry.id)} className="px-2 py-1 bg-red-500 text-white rounded-lg">
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {activeTab === 'suggestions' && (
        <div className="space-y-6">
          <div className="flex items-center gap-3">
            <span className="text-sm text-gray-600">Analyze last</span>
            <div className="flex flex-wrap gap-2">
              {SUGGESTIONS_DAY_OPTIONS.map((days) => (
                <button
                  key={days}
                  onClick={() => setSuggestionsDays(days)}
                  className={`px-3 py-1 rounded-full border text-sm ${
                    suggestionsDays === days ? 'bg-purple-500 text-white border-purple-500' : 'bg-white text-gray-600'
                  }`}
                >
                  {days}d
                </button>
              ))}
            </div>
          </div>

          {suggestionsLoading && <p>Loading suggestions...</p>}
          {suggestionsError && <p className="text-red-500">{suggestionsError}</p>}

          {!suggestionsLoading && !suggestionsError && suggestionsData && (
            <div className="space-y-6">
              {suggestionsData.mood_summary ? (
                <div className="p-4 border rounded-lg grid gap-4 md:grid-cols-3">
                  <div className="col-span-2 grid gap-4 md:grid-cols-2">
                    <div className="rounded-xl border border-purple-100 bg-gradient-to-br from-purple-50 to-white p-4">
                      <p className="text-sm text-gray-500">Average Sentiment</p>
                      <p className="text-4xl font-semibold">
                        {suggestionsData.mood_summary.average_sentiment.toFixed(2)}
                      </p>
                      <span className="mt-2 inline-flex w-max items-center rounded-full bg-purple-100 px-3 py-1 text-sm font-semibold capitalize text-purple-700">
                        {suggestionsData.mood_summary.mood_label.replace('_', ' ')}
                      </span>
                    </div>
                    <div className="rounded-xl border border-purple-100 p-4">
                      <p className="text-sm text-gray-500">Trend</p>
                      <p className="text-2xl font-semibold capitalize flex items-baseline gap-2">
                        {suggestionsData.mood_summary.trend}
                        <span className="text-sm font-normal text-gray-500">
                          ({suggestionsData.mood_summary.trend_change.toFixed(2)})
                        </span>
                      </p>
                      <p className="text-sm text-gray-500 mt-2">
                        Entries analyzed: {suggestionsData.mood_summary.total_entries}
                      </p>
                    </div>
                  </div>
                  <div className="rounded-xl border border-purple-100 p-4">
                    <p className="text-sm text-gray-500 mb-2">Top Themes</p>
                    <div className="space-y-2">
                      {suggestionsData.top_themes.slice(0, 3).map((theme) => (
                        <div key={theme.theme} className="flex items-center justify-between text-sm">
                          <span className="capitalize">{theme.theme}</span>
                          <span className="font-semibold">{theme.count}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-4 border rounded-lg text-sm text-gray-500">
                  {suggestionsData.message || 'Not enough data for suggestions.'}
                </div>
              )}

              {suggestionsData.suggestions.length > 0 && (
                <div>
                  <h3 className="text-lg font-semibold mb-3">Personalized Suggestions</h3>
                  <div className="grid gap-4 md:grid-cols-2">
                    {suggestionsData.suggestions.map((suggestion) => (
                      <SuggestionCard key={`${suggestion.category}-${suggestion.title}`} suggestion={suggestion} />
                    ))}
                  </div>
                </div>
              )}

              {suggestionsData.insights.length > 0 && (
                <div>
                  <h3 className="text-lg font-semibold mb-3">Insights</h3>
                  <InsightList insights={suggestionsData.insights} />
                </div>
              )}

              {suggestionsData.top_themes.length > 0 && (
                <div className="p-4 border rounded-lg">
                  <h3 className="font-semibold mb-3">Theme Focus</h3>
                  <div className="space-y-3">
                    {suggestionsData.top_themes.map((theme) => (
                      <div key={theme.theme}>
                        <div className="flex justify-between text-sm">
                          <span className="capitalize">{theme.theme}</span>
                          <span className="font-semibold">{theme.count}</span>
                        </div>
                        <div className="h-2 bg-gray-100 rounded">
                          <div className="h-full rounded bg-purple-400" style={{ width: `${Math.min(theme.percentage || 0, 100)}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {activeTab === 'analytics' && (
        <div className="space-y-6">
          <div className="flex items-center gap-3">
            <span className="text-sm text-gray-600">Showing last</span>
            <div className="flex gap-2">
              {ANALYTICS_DAY_OPTIONS.map((days) => (
                <button
                  key={days}
                  onClick={() => setAnalyticsDays(days)}
                  className={`px-3 py-1 rounded-full border text-sm ${
                    analyticsDays === days ? 'bg-blue-500 text-white border-blue-500' : 'bg-white text-gray-600'
                  }`}
                >
                  {days}d
                </button>
              ))}
            </div>
          </div>

          {analyticsLoading && <p>Loading analytics...</p>}
          {analyticsError && <p className="text-red-500">{analyticsError}</p>}

          {!analyticsLoading && !analyticsError && moodTrend && (
            <div className="p-4 border rounded-lg space-y-4">
              <div className="grid gap-3 md:grid-cols-3">
                <StatChip label="Average Sentiment" value={moodTrend.overall_statistics.average_sentiment.toFixed(2)} />
                <StatChip label="Entries Analyzed" value={`${moodTrend.overall_statistics.entries_with_analysis}`} />
                <div className="flex flex-col rounded-lg border border-blue-100 p-3">
                  <span className="text-xs uppercase tracking-wide text-gray-500">Mood Label</span>
                  <span className="mt-1 inline-flex w-max items-center rounded-full bg-blue-50 px-3 py-1 text-sm font-semibold capitalize text-blue-700">
                    {moodTrend.overall_statistics.mood_label.replace('_', ' ')}
                  </span>
                </div>
              </div>
              <div>
                <h3 className="text-sm font-semibold text-gray-600 mb-2">Mood Trend</h3>
                <MoodLineChart points={moodTrend.daily_trend} />
              </div>
            </div>
          )}

          {!analyticsLoading && !analyticsError && themeAnalysis && (
            <div className="grid gap-4 md:grid-cols-2">
              <div className="p-4 border rounded-lg space-y-4">
                <div>
                  <h3 className="font-semibold mb-2">Top Themes</h3>
                  {themeAnalysis.top_themes.length ? (
                    <div className="space-y-2">
                      {themeAnalysis.top_themes.map((theme) => (
                        <div key={theme.theme}>
                          <div className="flex justify-between text-sm">
                            <span className="capitalize">{theme.theme}</span>
                            <span>{theme.count}</span>
                          </div>
                          <div className="h-2 rounded bg-gray-100">
                            <div className="h-full rounded bg-indigo-400" style={{ width: `${Math.min(theme.percentage || 0, 100)}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-gray-500">No themes detected.</p>
                  )}
                </div>
                <div className="grid gap-4 md:grid-cols-2">
                  <ThemeBarList title="Positive Themes" themes={themeAnalysis.positive_themes} highlight="bg-green-400" />
                  <ThemeBarList title="Negative Themes" themes={themeAnalysis.negative_themes} highlight="bg-red-400" />
                </div>
              </div>
              <div className="p-4 border rounded-lg">
                <h3 className="font-semibold mb-2">Theme Distribution</h3>
                <div className="space-y-2">
                  {(['positive', 'neutral', 'negative'] as (keyof ThemeAnalysisResponse['theme_distribution'])[]).map((key) => (
                    <div key={key} className="flex justify-between text-sm">
                      <span className="capitalize">{key}</span>
                      <span>{themeAnalysis.theme_distribution[key]}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'connections' && renderConnectionsTab()}

      {activeTab === 'goals' && (
        <div className="border rounded-lg p-4">
          <ClientGoalsPanel />
        </div>
      )}

      {isModalOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center">
          <div className="bg-white p-8 rounded-lg w-full max-w-2xl">
            <h2 className="text-xl font-bold mb-4">{selectedEntry ? 'Edit Entry' : 'New Entry'}</h2>
            <textarea
              className="w-full h-64 p-2 border rounded-lg"
              value={newEntryContent}
              onChange={(e) => setNewEntryContent(e.target.value)}
            />
            <div className="mt-4 flex justify-end gap-2">
              <button onClick={() => setIsModalOpen(false)} className="px-4 py-2 bg-gray-300 rounded-lg">
                Cancel
              </button>
              <button onClick={handleSaveEntry} className="px-4 py-2 bg-blue-500 text-white rounded-lg">
                Save
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
