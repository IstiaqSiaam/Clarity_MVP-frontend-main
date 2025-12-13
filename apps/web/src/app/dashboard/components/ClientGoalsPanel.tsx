'use client';

import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react';
import api from '@/lib/api';
import {
  CreateGoalPayload,
  GoalCategory,
  GoalListResponse,
  GoalOverviewAnalytics,
  GoalProgressEntry,
  GoalStatus,
  GoalSummary,
  GoalWithProgressResponse,
  ProgressUpdatePayload,
} from '@/lib/types';

const STATUS_OPTIONS: { label: string; value: GoalStatus | 'all' }[] = [
  { label: 'All', value: 'all' },
  { label: 'Active', value: 'active' },
  { label: 'Completed', value: 'completed' },
  { label: 'Paused', value: 'paused' },
  { label: 'Abandoned', value: 'abandoned' },
];

const CATEGORY_OPTIONS: { label: string; value: GoalCategory | 'all' }[] = [
  { label: 'All', value: 'all' },
  { label: 'Mental Health', value: 'mental_health' },
  { label: 'Behavioral', value: 'behavioral' },
  { label: 'Social', value: 'social' },
  { label: 'Professional', value: 'professional' },
  { label: 'Custom', value: 'custom' },
];

const statusBadgeClass = (status: string) => {
  switch (status) {
    case 'completed':
      return 'bg-green-100 text-green-700';
    case 'paused':
      return 'bg-yellow-100 text-yellow-700';
    case 'abandoned':
      return 'bg-gray-200 text-gray-600';
    default:
      return 'bg-blue-100 text-blue-700';
  }
};

interface CreateGoalFormState extends Omit<CreateGoalPayload, 'milestones'> {
  milestones: { title: string }[];
}

const defaultGoalForm: CreateGoalFormState = {
  title: '',
  description: '',
  category: 'mental_health',
  target_date: '',
  milestones: [],
};

export function ClientGoalsPanel() {
  const [goals, setGoals] = useState<GoalSummary[]>([]);
  const [statusFilter, setStatusFilter] = useState<GoalStatus | 'all'>('active');
  const [categoryFilter, setCategoryFilter] = useState<GoalCategory | 'all'>('all');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [goalForm, setGoalForm] = useState<CreateGoalFormState>(defaultGoalForm);
  const [creatingGoal, setCreatingGoal] = useState(false);
  const [creationMessage, setCreationMessage] = useState<string | null>(null);

  const [selectedGoalId, setSelectedGoalId] = useState<string | null>(null);
  const [goalDetail, setGoalDetail] = useState<GoalWithProgressResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);

  const [progressForm, setProgressForm] = useState<ProgressUpdatePayload>({ progress: 0, note: '' });
  const [updatingProgress, setUpdatingProgress] = useState(false);

  const [overview, setOverview] = useState<GoalOverviewAnalytics | null>(null);
  const [overviewLoading, setOverviewLoading] = useState(false);

  const fetchGoals = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      params.set('page', page.toString());
      params.set('limit', '10');
      if (statusFilter !== 'all') params.set('status', statusFilter);
      if (categoryFilter !== 'all') params.set('category', categoryFilter);
      const response = (await api.get(`/goals?${params.toString()}`)) as GoalListResponse;
      setGoals(response.goals);
      setTotalPages(response.total_pages);
    } catch (err: any) {
      setError(err?.message || 'Failed to load goals');
    } finally {
      setLoading(false);
    }
  }, [page, statusFilter, categoryFilter]);

  const fetchOverview = useCallback(async () => {
    setOverviewLoading(true);
    try {
      const response = (await api.get('/analytics/goals/overview')) as GoalOverviewAnalytics;
      setOverview(response);
    } catch (err) {
      // Non-blocking
    } finally {
      setOverviewLoading(false);
    }
  }, []);

  const fetchGoalDetail = useCallback(
    async (goalId: string) => {
      setDetailLoading(true);
      setDetailError(null);
      try {
        const response = (await api.get(`/goals/${goalId}`)) as GoalWithProgressResponse;
        setGoalDetail(response);
        setProgressForm({ progress: response.goal.progress, note: '' });
      } catch (err: any) {
        setDetailError(err?.message || 'Failed to load goal details');
      } finally {
        setDetailLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    fetchGoals();
  }, [fetchGoals]);

  useEffect(() => {
    fetchOverview();
  }, [fetchOverview]);

  useEffect(() => {
    if (selectedGoalId) {
      fetchGoalDetail(selectedGoalId);
    }
  }, [selectedGoalId, fetchGoalDetail]);

  const handleCreateGoal = async (event: FormEvent) => {
    event.preventDefault();
    setCreatingGoal(true);
    setCreationMessage(null);
    try {
      const payload: CreateGoalPayload = {
        title: goalForm.title,
        description: goalForm.description,
        category: goalForm.category,
        target_date: goalForm.target_date || undefined,
        milestones: goalForm.milestones.map((m) => ({ title: m.title, completed: false })),
      };
      await api.post('/goals', payload);
      setCreationMessage('Goal created successfully');
      setGoalForm(defaultGoalForm);
      fetchGoals();
      fetchOverview();
    } catch (err: any) {
      setCreationMessage(err?.message || 'Failed to create goal');
    } finally {
      setCreatingGoal(false);
    }
  };

  const handleProgressUpdate = async (event: FormEvent) => {
    event.preventDefault();
    if (!selectedGoalId) return;
    setUpdatingProgress(true);
    try {
      await api.post(`/goals/${selectedGoalId}/progress`, progressForm);
      fetchGoals();
      fetchGoalDetail(selectedGoalId);
      fetchOverview();
      setProgressForm((prev) => ({ ...prev, note: '' }));
    } catch (err: any) {
      setDetailError(err?.message || 'Failed to update progress');
    } finally {
      setUpdatingProgress(false);
    }
  };

  const handleCompleteGoal = async () => {
    if (!selectedGoalId) return;
    try {
      await api.post(`/goals/${selectedGoalId}/complete`);
      fetchGoals();
      fetchGoalDetail(selectedGoalId);
      fetchOverview();
    } catch (err: any) {
      setDetailError(err?.message || 'Failed to mark as completed');
    }
  };

  const filteredProgressHistory = useMemo(() => goalDetail?.progress_history || [], [goalDetail]);

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-3">
        <div className="border rounded-lg p-4">
          <p className="text-sm text-gray-500">Total Goals</p>
          <p className="text-3xl font-semibold">{overview?.total_goals ?? '—'}</p>
        </div>
        <div className="border rounded-lg p-4">
          <p className="text-sm text-gray-500">Completion Rate</p>
          <p className="text-3xl font-semibold">{overview ? `${overview.completion_rate}%` : '—'}</p>
        </div>
        <div className="border rounded-lg p-4">
          <p className="text-sm text-gray-500">Average Progress</p>
          <p className="text-3xl font-semibold">{overview ? `${overview.average_progress}%` : '—'}</p>
        </div>
        {overviewLoading && <p className="text-sm text-gray-500">Refreshing goal analytics...</p>}
      </section>

      <section className="border rounded-lg p-4 space-y-4">
        <div className="flex flex-wrap gap-3 items-center justify-between">
          <div className="flex gap-2">
            <select
              value={statusFilter}
              onChange={(e) => {
                setPage(1);
                setStatusFilter(e.target.value as GoalStatus | 'all');
              }}
              className="border rounded px-3 py-1 text-sm"
            >
              {STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <select
              value={categoryFilter}
              onChange={(e) => {
                setPage(1);
                setCategoryFilter(e.target.value as GoalCategory | 'all');
              }}
              className="border rounded px-3 py-1 text-sm"
            >
              {CATEGORY_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <div className="flex gap-2 items-center text-sm">
            <button
              disabled={page === 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="px-2 py-1 border rounded disabled:opacity-40"
            >
              Prev
            </button>
            <span>
              Page {page} / {Math.max(totalPages, 1)}
            </span>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage((p) => (totalPages ? Math.min(totalPages, p + 1) : p + 1))}
              className="px-2 py-1 border rounded disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
        {loading && <p>Loading goals...</p>}
        {error && <p className="text-red-500 text-sm">{error}</p>}
        {!loading && !goals.length && <p className="text-sm text-gray-500">No goals yet. Create your first goal!</p>}
        <div className="grid gap-3 md:grid-cols-2">
          {goals.map((goal) => (
            <button
              key={goal.id}
              onClick={() => setSelectedGoalId(goal.id)}
              className={`text-left border rounded-lg p-4 hover:border-blue-400 ${
                selectedGoalId === goal.id ? 'border-blue-500 shadow' : 'border-gray-200'
              }`}
            >
              <div className="flex justify-between items-start">
                <div>
                  <h3 className="font-semibold">{goal.title}</h3>
                  <p className="text-xs text-gray-500 capitalize">{goal.category.replace('_', ' ')}</p>
                </div>
                <span className={`text-xs px-2 py-1 rounded-full ${statusBadgeClass(goal.status)}`}>
                  {goal.status}
                </span>
              </div>
              <p className="text-sm text-gray-600 mt-2 line-clamp-2">{goal.description}</p>
              <div className="mt-4">
                <div className="flex justify-between text-xs text-gray-500">
                  <span>Progress</span>
                  <span>{goal.progress}%</span>
                </div>
                <div className="h-2 bg-gray-100 rounded">
                  <div
                    className="h-full bg-blue-500 rounded"
                    style={{ width: `${goal.progress}%` }}
                  />
                </div>
              </div>
              {goal.target_date && (
                <p className="text-xs text-gray-500 mt-2">
                  Target: {new Date(goal.target_date).toLocaleDateString()}
                </p>
              )}
            </button>
          ))}
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <form onSubmit={handleCreateGoal} className="border rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold">Create Goal</h3>
            {creationMessage && <span className="text-xs text-gray-500">{creationMessage}</span>}
          </div>
          <input
            required
            value={goalForm.title}
            onChange={(e) => setGoalForm((prev) => ({ ...prev, title: e.target.value }))}
            className="w-full border rounded px-3 py-2"
            placeholder="Goal title"
          />
          <textarea
            required
            value={goalForm.description}
            onChange={(e) => setGoalForm((prev) => ({ ...prev, description: e.target.value }))}
            className="w-full border rounded px-3 py-2"
            rows={3}
            placeholder="Describe what success looks like"
          />
          <div className="flex gap-2">
            <select
              value={goalForm.category}
              onChange={(e) => setGoalForm((prev) => ({ ...prev, category: e.target.value as GoalCategory }))}
              className="flex-1 border rounded px-3 py-2"
            >
              {CATEGORY_OPTIONS.filter((opt) => opt.value !== 'all').map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <input
              type="date"
              value={goalForm.target_date}
              onChange={(e) => setGoalForm((prev) => ({ ...prev, target_date: e.target.value }))}
              className="border rounded px-3 py-2"
            />
          </div>
          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <p className="text-sm font-medium">Milestones</p>
              <button
                type="button"
                onClick={() => setGoalForm((prev) => ({ ...prev, milestones: [...prev.milestones, { title: '' }] }))}
                className="text-sm text-blue-600"
              >
                + Add
              </button>
            </div>
            {goalForm.milestones.map((milestone, idx) => (
              <div key={`milestone-${idx}`} className="flex gap-2 items-center">
                <input
                  value={milestone.title}
                  onChange={(e) =>
                    setGoalForm((prev) => {
                      const copy = [...prev.milestones];
                      copy[idx] = { title: e.target.value };
                      return { ...prev, milestones: copy };
                    })
                  }
                  className="flex-1 border rounded px-3 py-1 text-sm"
                  placeholder="Milestone title"
                />
                <button
                  type="button"
                  onClick={() =>
                    setGoalForm((prev) => ({
                      ...prev,
                      milestones: prev.milestones.filter((_, mIdx) => mIdx !== idx),
                    }))
                  }
                  className="text-xs text-red-500"
                >
                  Remove
                </button>
              </div>
            ))}
          </div>
          <button
            type="submit"
            disabled={creatingGoal}
            className="w-full bg-blue-600 text-white rounded py-2 disabled:opacity-50"
          >
            {creatingGoal ? 'Creating...' : 'Create Goal'}
          </button>
        </form>

        <div className="border rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold">Goal Detail & Progress</h3>
            {selectedGoalId && (
              <button onClick={handleCompleteGoal} className="text-sm text-green-600">
                Mark Completed
              </button>
            )}
          </div>
          {detailLoading && <p>Loading goal...</p>}
          {detailError && <p className="text-red-500 text-sm">{detailError}</p>}
          {!selectedGoalId && <p className="text-sm text-gray-500">Select a goal to view details.</p>}
          {goalDetail && (
            <div className="space-y-3">
              <div>
                <h4 className="text-lg font-semibold">{goalDetail.goal.title}</h4>
                <p className="text-sm text-gray-600">{goalDetail.goal.description}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500">Progress</p>
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    value={progressForm.progress}
                    onChange={(e) =>
                      setProgressForm((prev) => ({ ...prev, progress: Number(e.target.value) || 0 }))
                    }
                    className="w-16 border rounded px-2 py-1 text-sm"
                    min={0}
                    max={100}
                  />
                  <div className="flex-1 h-2 bg-gray-100 rounded">
                    <div
                      className="h-full bg-blue-500 rounded"
                      style={{ width: `${progressForm.progress}%` }}
                    />
                  </div>
                </div>
                <form onSubmit={handleProgressUpdate} className="mt-3 space-y-2">
                  <textarea
                    required
                    value={progressForm.note}
                    onChange={(e) => setProgressForm((prev) => ({ ...prev, note: e.target.value }))}
                    className="w-full border rounded px-3 py-2 text-sm"
                    rows={3}
                    placeholder="Log your progress..."
                  />
                  <button
                    type="submit"
                    disabled={updatingProgress}
                    className="w-full bg-blue-600 text-white rounded py-2 text-sm disabled:opacity-50"
                  >
                    {updatingProgress ? 'Saving...' : 'Add Progress Update'}
                  </button>
                </form>
              </div>
              <div>
                <p className="text-sm font-semibold">Progress History</p>
                <div className="max-h-48 overflow-y-auto mt-2 space-y-2">
                  {filteredProgressHistory.length === 0 && (
                    <p className="text-xs text-gray-500">No updates yet.</p>
                  )}
                  {filteredProgressHistory.map((entry: GoalProgressEntry) => (
                    <div key={entry.id} className="border rounded px-3 py-2">
                      <div className="flex justify-between text-xs text-gray-500">
                        <span>{new Date(entry.created_at).toLocaleString()}</span>
                        <span>{entry.progress}%</span>
                      </div>
                      <p className="text-sm mt-1 whitespace-pre-line">{entry.note}</p>
                      <p className="text-xs text-gray-400">Updated by {entry.created_by}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
