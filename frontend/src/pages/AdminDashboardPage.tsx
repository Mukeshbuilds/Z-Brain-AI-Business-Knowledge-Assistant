import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  FileText,
  Layers,
  Upload,
} from 'lucide-react';
import { apiClient } from '../api/client';
import type { DashboardStats } from '../types';

export function AdminDashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    apiClient
      .get<DashboardStats>('/api/admin/dashboard')
      .then((res) => setStats(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load admin dashboard'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl space-y-6 animate-pulse">
        <div className="h-10 w-64 rounded-xl bg-slate-200 dark:bg-slate-800" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-2xl bg-slate-200/80 dark:bg-slate-800/80" />
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="h-64 rounded-2xl bg-slate-200/80 dark:bg-slate-800/80" />
          <div className="h-64 rounded-2xl bg-slate-200/80 dark:bg-slate-800/80" />
        </div>
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-300">
        {error || 'Unable to load admin dashboard'}
      </div>
    );
  }

  const cards = [
    {
      label: 'Total Documents',
      value: stats.total_documents,
      icon: FileText,
      color: 'text-indigo-600 bg-indigo-50 dark:bg-indigo-950/60 dark:text-indigo-400',
    },
    {
      label: 'Processed & Ready',
      value: stats.processed_documents,
      icon: CheckCircle2,
      color: 'text-emerald-600 bg-emerald-50 dark:bg-emerald-950/60 dark:text-emerald-400',
    },
    {
      label: 'Pending',
      value: stats.pending_documents,
      icon: Clock,
      color: 'text-amber-600 bg-amber-50 dark:bg-amber-950/60 dark:text-amber-400',
    },
    {
      label: 'Failed',
      value: stats.failed_documents,
      icon: AlertTriangle,
      color: 'text-rose-600 bg-rose-50 dark:bg-rose-950/60 dark:text-rose-400',
    },
  ];

  return (
    <div className="mx-auto max-w-7xl space-y-6 animate-fade-slide-up">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Organization Admin Dashboard
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Manage company-wide and department-specific knowledge documents
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200">
            <Layers className="h-4 w-4 text-indigo-500" />
            {stats.total_chunks} Indexed Chunks
          </div>
          <Link
            to="/admin/departments/all"
            className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-xs hover:bg-indigo-500"
          >
            <Upload className="h-4 w-4" />
            Upload Common Doc
          </Link>
        </div>
      </div>

      {/* KPI cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div
              key={c.label}
              className="interactive-card rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  {c.label}
                </span>
                <div className={`rounded-xl p-2 ${c.color}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900 dark:text-white">{c.value}</p>
            </div>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Department-wise document counts */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Department-wise Documents
            </h2>
            <span className="rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
              Common (All Depts): {stats.common_documents_count}
            </span>
          </div>
          <div className="mt-4 space-y-3">
            {stats.department_stats.map((dept) => {
              const pct =
                dept.total_documents > 0
                  ? Math.round((dept.ready_documents / dept.total_documents) * 100)
                  : 0;
              return (
                <Link
                  key={dept.id}
                  to={`/admin/departments/${dept.code}`}
                  className="block space-y-1.5 rounded-xl p-2 transition hover:bg-slate-50 dark:hover:bg-slate-800/50"
                >
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-slate-700 dark:text-slate-200">
                      {dept.name} <span className="text-xs text-slate-400">({dept.code})</span>
                    </span>
                    <span className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                      {dept.ready_documents}/{dept.total_documents} ready
                    </span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                    <div
                      className="h-full rounded-full bg-indigo-600 transition-all"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </Link>
              );
            })}
          </div>
        </div>

        {/* Recently uploaded documents */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Recently Uploaded Documents
            </h2>
            <Link
              to="/admin/documents"
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
            >
              View All
            </Link>
          </div>
          <div className="mt-4 divide-y divide-slate-100 dark:divide-slate-800">
            {stats.recent_documents.map((doc) => (
              <div key={doc.id} className="flex items-center justify-between py-2.5 text-sm">
                <div className="min-w-0">
                  <p className="truncate font-medium text-slate-800 dark:text-slate-200">
                    {doc.title}
                  </p>
                  <p className="text-xs text-slate-400">
                    {doc.department_name} • {doc.access_scope}
                  </p>
                </div>
                <span className="ml-3 shrink-0 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold capitalize text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                  {doc.processing_status}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Audit Activity */}
      {stats.recent_activity.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-indigo-500" />
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Recent Audit Activity
            </h2>
          </div>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-xs uppercase text-slate-400 dark:border-slate-800">
                  <th className="pb-2 font-semibold">Action</th>
                  <th className="pb-2 font-semibold">Resource</th>
                  <th className="pb-2 font-semibold">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {stats.recent_activity.map((log) => (
                  <tr key={log.id}>
                    <td className="py-2.5 font-medium text-slate-800 dark:text-slate-200">
                      {log.action}
                    </td>
                    <td className="py-2.5 text-slate-500 dark:text-slate-400">
                      {log.resource_type}
                    </td>
                    <td className="py-2.5 text-xs text-slate-400">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
