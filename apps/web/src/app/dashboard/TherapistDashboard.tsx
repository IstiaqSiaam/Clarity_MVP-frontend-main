'use client';

import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react';
import api from '@/lib/api';
import {
  AuthUser,
  ClientInfo,
  ClientListResponse,
  ClientMoodTrendResponse,
  ClientThemeBreakdownResponse,
  JournalEntry,
  JournalEntryList,
  SessionNote,
  SessionNoteListResponse,
  TherapistPermissions,
} from '@/lib/types';

const STATUS_FILTERS = [
  { label: 'All', value: 'all' },
  { label: 'Active', value: 'active' },
  { label: 'Pending', value: 'pending' },
  { label: 'Revoked', value: 'revoked' },
];

interface TherapistDashboardProps {
  user: AuthUser;
}

export function TherapistDashboard({ user }: TherapistDashboardProps) {
  const [clients, setClients] = useState<ClientInfo[]>([]);
  const [clientsLoading, setClientsLoading] = useState(false);
  const [clientsError, setClientsError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState('active');
  const [selectedClientId, setSelectedClientId] = useState<number | null>(null);

  const [journalEntries, setJournalEntries] = useState<JournalEntry[]>([]);
  const [journalsLoading, setJournalsLoading] = useState(false);
  const [journalsError, setJournalsError] = useState<string | null>(null);

  const [moodTrend, setMoodTrend] = useState<ClientMoodTrendResponse | null>(null);
  const [themesData, setThemesData] = useState<ClientThemeBreakdownResponse | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsError, setAnalyticsError] = useState<string | null>(null);

  const [sessionNotes, setSessionNotes] = useState<SessionNote[]>([]);
  const [notesLoading, setNotesLoading] = useState(false);
  const [notesError, setNotesError] = useState<string | null>(null);
  const [noteForm, setNoteForm] = useState({
    session_date: new Date().toISOString().slice(0, 16),
    content: '',
    mood_observation: '',
    tags: '',
  });
  const [noteMessage, setNoteMessage] = useState<string | null>(null);

  const selectedClient = useMemo(
    () => clients.find((client) => client.id === selectedClientId) || null,
    [clients, selectedClientId]
  );

  const fetchClients = useCallback(async () => {
    setClientsLoading(true);
    setClientsError(null);
    try {
      const query = statusFilter !== 'all' ? `?status_filter=${statusFilter}` : '';
      const response = (await api.get(`/therapist/clients${query}`)) as ClientListResponse;
      setClients(response.clients);
      if (!selectedClientId && response.clients.length) {
        setSelectedClientId(response.clients[0].id);
      }
      if (selectedClientId && !response.clients.some((c) => c.id === selectedClientId)) {
        setSelectedClientId(response.clients[0]?.id ?? null);
      }
    } catch (error) {
      console.error('Failed to load clients', error);
      setClientsError('Unable to load clients.');
    } finally {
      setClientsLoading(false);
    }
  }, [statusFilter, selectedClientId]);

  const fetchJournals = useCallback(
    async (clientId: number) => {
      setJournalsLoading(true);
      setJournalsError(null);
      try {
        const response = (await api.get(`/therapist/clients/${clientId}/journals?page=1&limit=20`)) as JournalEntryList;
        setJournalEntries(response.entries);
      } catch (error: any) {
        console.error('Failed to load journals', error);
        setJournalsError(error?.message || 'Unable to load journals');
      } finally {
        setJournalsLoading(false);
      }
    },
    []
  );

  const fetchAnalytics = useCallback(
    async (clientId: number) => {
      setAnalyticsLoading(true);
      setAnalyticsError(null);
      try {
        const [mood, themes] = await Promise.all([
          api.get(`/therapist/clients/${clientId}/analytics/mood-trend?days=30`),
          api.get(`/therapist/clients/${clientId}/analytics/themes?days=30`),
        ]);
        setMoodTrend(mood as ClientMoodTrendResponse);
        setThemesData(themes as ClientThemeBreakdownResponse);
      } catch (error: any) {
        console.error('Failed to load analytics', error);
        setAnalyticsError(error?.message || 'Unable to load analytics');
      } finally {
        setAnalyticsLoading(false);
      }
    },
    []
  );

  const fetchNotes = useCallback(
    async (clientId: number) => {
      setNotesLoading(true);
      setNotesError(null);
      try {
        const response = (await api.get(`/therapist/clients/${clientId}/notes`)) as SessionNoteListResponse;
        setSessionNotes(response.notes);
      } catch (error: any) {
        console.error('Failed to load notes', error);
        setNotesError(error?.message || 'Unable to load notes');
      } finally {
        setNotesLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    fetchClients();
  }, [fetchClients]);

  useEffect(() => {
    if (!selectedClient) return;
    const permissions = selectedClient.permissions as TherapistPermissions;
    if (permissions.read_journals) {
      fetchJournals(selectedClient.id);
    } else {
      setJournalEntries([]);
      setJournalsError('Client has not granted journal access.');
    }

    if (permissions.view_analytics) {
      fetchAnalytics(selectedClient.id);
    } else {
      setMoodTrend(null);
      setThemesData(null);
      setAnalyticsError('Analytics access not granted.');
    }

    if (permissions.add_notes) {
      fetchNotes(selectedClient.id);
    } else {
      setSessionNotes([]);
      setNotesError('Notes access not granted.');
    }
  }, [selectedClient, fetchJournals, fetchAnalytics, fetchNotes]);

  const handleCreateNote = async (event: FormEvent) => {
    event.preventDefault();
    if (!selectedClient) return;
    setNoteMessage(null);
    try {
      await api.post(`/therapist/clients/${selectedClient.id}/notes`, {
        session_date: new Date(noteForm.session_date).toISOString(),
        content: noteForm.content,
        mood_observation: noteForm.mood_observation || null,
        tags: noteForm.tags ? noteForm.tags.split(',').map((t) => t.trim()).filter(Boolean) : [],
      });
      setNoteMessage('Session note saved.');
      setNoteForm({ session_date: new Date().toISOString().slice(0, 16), content: '', mood_observation: '', tags: '' });
      fetchNotes(selectedClient.id);
    } catch (error: any) {
      console.error('Failed to create note', error);
      setNoteMessage(error?.message || 'Unable to save note.');
    }
  };

  return (
    <div className="flex flex-col lg:flex-row gap-6 p-4">
      <aside className="lg:w-1/3 space-y-4">
        <div className="flex justify-between items-center">
          <h2 className="text-xl font-semibold">Clients</h2>
          <button className="text-sm text-blue-600 hover:underline" onClick={fetchClients}>
            Refresh
          </button>
        </div>
        <div className="flex gap-2 flex-wrap">
          {STATUS_FILTERS.map((filter) => (
            <button
              key={filter.value}
              onClick={() => setStatusFilter(filter.value)}
              className={`px-3 py-1 rounded-full border text-sm ${
                statusFilter === filter.value ? 'bg-blue-500 text-white border-blue-500' : 'bg-white text-gray-600'
              }`}
            >
              {filter.label}
            </button>
          ))}
        </div>
        {clientsLoading && <p>Loading clients...</p>}
        {clientsError && <p className="text-red-500 text-sm">{clientsError}</p>}
        <div className="space-y-3 max-h-[70vh] overflow-y-auto">
          {clients.map((client) => (
            <button
              key={client.id}
              onClick={() => setSelectedClientId(client.id)}
              className={`w-full text-left border rounded-lg p-3 ${
                selectedClientId === client.id ? 'border-blue-500 bg-blue-50' : 'border-gray-200'
              }`}
            >
              <div className="flex justify-between">
                <div>
                  <h3 className="font-semibold">{client.name}</h3>
                  <p className="text-xs text-gray-500">{client.email}</p>
                </div>
                <span
                  className={`text-xs px-2 py-1 rounded-full capitalize ${
                    client.status === 'active'
                      ? 'bg-green-100 text-green-700'
                      : client.status === 'pending'
                      ? 'bg-yellow-100 text-yellow-700'
                      : 'bg-gray-200 text-gray-600'
                  }`}
                >
                  {client.status}
                </span>
              </div>
              <div className="mt-2 text-xs text-gray-500">
                <p>Entries: {client.entry_count}</p>
                <p>Recent mood: {client.recent_mood ?? '—'}</p>
              </div>
            </button>
          ))}
          {!clients.length && !clientsLoading && <p className="text-sm text-gray-500">No clients found.</p>}
        </div>
      </aside>

      <section className="flex-1 space-y-6">
        {!selectedClient && <p className="text-sm text-gray-500">Select a client to view details.</p>}

        {selectedClient && (
          <div className="space-y-6">
            <div className="border rounded-lg p-4">
              <div className="flex flex-wrap justify-between gap-4">
                <div>
                  <h2 className="text-2xl font-semibold">{selectedClient.name}</h2>
                  <p className="text-sm text-gray-500">{selectedClient.email}</p>
                </div>
                <div className="text-sm">
                  <p className="font-medium">Permissions</p>
                  <div className="flex gap-2 text-xs mt-1 flex-wrap">
                    {Object.entries(selectedClient.permissions).map(([key, value]) => (
                      <span
                        key={key}
                        className={`px-2 py-1 rounded-full ${
                          value ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'
                        }`}
                      >
                        {key.replace('_', ' ')}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <div className="border rounded-lg p-4">
                <div className="flex justify-between items-center mb-3">
                  <h3 className="font-semibold">Recent Journals</h3>
                  <button className="text-sm text-blue-600" onClick={() => fetchJournals(selectedClient.id)}>
                    Refresh
                  </button>
                </div>
                {journalsLoading && <p>Loading journals...</p>}
                {journalsError && <p className="text-sm text-red-500">{journalsError}</p>}
                {!journalsLoading && !journalEntries.length && <p className="text-sm text-gray-500">No entries yet.</p>}
                <div className="space-y-3 max-h-64 overflow-y-auto pr-1">
                  {journalEntries.map((entry) => (
                    <div key={entry.id} className="border rounded-lg p-3">
                      <p className="text-xs text-gray-500">
                        {new Date(entry.created_at).toLocaleString()} · Sentiment {entry.analysis?.sentiment?.toFixed(2) ?? '—'}
                      </p>
                      <p className="text-sm mt-1 whitespace-pre-line">{entry.text.slice(0, 200)}...</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="border rounded-lg p-4">
                <div className="flex justify-between items-center mb-3">
                  <h3 className="font-semibold">Session Notes</h3>
                  <button className="text-sm text-blue-600" onClick={() => fetchNotes(selectedClient.id)}>
                    Refresh
                  </button>
                </div>
                {notesLoading && <p>Loading notes...</p>}
                {notesError && <p className="text-sm text-red-500">{notesError}</p>}
                <div className="space-y-3 max-h-64 overflow-y-auto pr-1">
                  {sessionNotes.map((note) => (
                    <div key={note.id} className="border rounded-lg p-3">
                      <div className="flex justify-between text-xs text-gray-500">
                        <span>{new Date(note.session_date).toLocaleDateString()}</span>
                        <span>Updated {note.updated_at ? new Date(note.updated_at).toLocaleDateString() : '—'}</span>
                      </div>
                      <p className="text-sm mt-2 whitespace-pre-line">{note.content}</p>
                      {note.mood_observation && (
                        <p className="text-xs text-gray-500 mt-1">Mood: {note.mood_observation}</p>
                      )}
                      {note.tags.length > 0 && (
                        <div className="flex gap-1 mt-2 flex-wrap text-xs">
                          {note.tags.map((tag) => (
                            <span key={tag} className="px-2 py-0.5 bg-gray-100 rounded-full">
                              {tag}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                  {!sessionNotes.length && !notesLoading && !notesError && (
                    <p className="text-sm text-gray-500">No notes recorded.</p>
                  )}
                </div>
                {selectedClient.permissions.add_notes && (
                  <form className="mt-4 space-y-3" onSubmit={handleCreateNote}>
                    <div>
                      <label className="block text-xs font-medium text-gray-600">Session Date</label>
                      <input
                        type="datetime-local"
                        required
                        value={noteForm.session_date}
                        onChange={(e) => setNoteForm((prev) => ({ ...prev, session_date: e.target.value }))}
                        className="w-full border rounded px-2 py-1 text-sm"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-600">Notes</label>
                      <textarea
                        required
                        rows={3}
                        value={noteForm.content}
                        onChange={(e) => setNoteForm((prev) => ({ ...prev, content: e.target.value }))}
                        className="w-full border rounded px-2 py-1 text-sm"
                      />
                    </div>
                    <div className="grid gap-2 md:grid-cols-2">
                      <div>
                        <label className="block text-xs font-medium text-gray-600">Mood Observation</label>
                        <input
                          type="text"
                          value={noteForm.mood_observation}
                          onChange={(e) => setNoteForm((prev) => ({ ...prev, mood_observation: e.target.value }))}
                          className="w-full border rounded px-2 py-1 text-sm"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-gray-600">Tags (comma separated)</label>
                        <input
                          type="text"
                          value={noteForm.tags}
                          onChange={(e) => setNoteForm((prev) => ({ ...prev, tags: e.target.value }))}
                          className="w-full border rounded px-2 py-1 text-sm"
                        />
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <button type="submit" className="px-3 py-1 bg-blue-600 text-white rounded text-sm">
                        Add Note
                      </button>
                      {noteMessage && <span className="text-xs text-gray-600">{noteMessage}</span>}
                    </div>
                  </form>
                )}
              </div>
            </div>

            <div className="border rounded-lg p-4">
              <div className="flex justify-between items-center mb-3">
                <h3 className="font-semibold">Analytics (last 30 days)</h3>
                <button className="text-sm text-blue-600" onClick={() => fetchAnalytics(selectedClient.id)}>
                  Refresh
                </button>
              </div>
              {analyticsLoading && <p>Loading analytics...</p>}
              {analyticsError && <p className="text-sm text-red-500">{analyticsError}</p>}
              {!analyticsLoading && moodTrend && (
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <p className="text-sm text-gray-500">Average Sentiment</p>
                    <p className="text-3xl font-semibold">{moodTrend.statistics.average.toFixed(2)}</p>
                    <p className="text-xs text-gray-500 mt-1 capitalize">Trend: {moodTrend.statistics.trend}</p>
                    <div className="mt-4 space-y-2 max-h-48 overflow-y-auto">
                      {moodTrend.data_points.map((point) => (
                        <div key={point.date} className="border rounded px-2 py-1 text-sm flex justify-between">
                          <span>{point.date}</span>
                          <span>{point.sentiment.toFixed(2)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500 mb-2">Theme Distribution</p>
                    {themesData ? (
                      <div className="space-y-2">
                        {themesData.themes.map((theme) => (
                          <div key={theme.theme}>
                            <div className="flex justify-between text-sm">
                              <span className="capitalize">{theme.theme}</span>
                              <span>{theme.percentage}%</span>
                            </div>
                            <div className="h-2 bg-gray-100 rounded">
                              <div className="h-full bg-indigo-400 rounded" style={{ width: `${theme.percentage}%` }} />
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-gray-500">No theme data available.</p>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
