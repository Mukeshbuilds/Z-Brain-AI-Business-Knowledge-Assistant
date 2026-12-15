import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Building2,
  FileText,
  Globe,
  MessageSquare,
  MessageSquareText,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { EmployeeDashboardStats } from '../types';

export function EmployeeDashboardPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState<EmployeeDashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiClient
      .get<EmployeeDashboardStats>('/api/admin/employee-dashboard')
      .then((res) => setStats(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading || !stats) {
    return (
      <div className="mx-auto max-w-6xl space-y-6 animate-pulse">
        <div className="h-28 rounded-2xl bg-slate-200 dark:bg-slate-800" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-2xl bg-slate-200/80 dark:bg-slate-800/80" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 animate-fade-slide-up">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl bg-gradient-to-r from-indigo-600 to-indigo-700 p-6 text-white shadow-sm">
        <div>
          <h1 className="text-2xl font-bold">Welcome back, {user?.full_name}</h1>
          <p className="mt-1 text-sm text-indigo-100">
            Ask Z-Brain anything about {user?.organization_name} policies and{' '}
            {user?.department_name || 'your department'} documents.
          </p>
        </div>
        <Link
          to="/employee/chat"
          className="flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-indigo-700 shadow-xs hover:bg-indigo-50"
        >
          <MessageSquareText className="h-4 w-4" />
          Open AI Knowledge Chat
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="interactive-card rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            Available Documents
            <FileText className="h-4 w-4 text-indigo-500" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900 dark:text-white">
            {stats.accessible_documents}
          </p>
        </div>

        <div className="interactive-card rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            Common Company Docs
            <Globe className="h-4 w-4 text-emerald-500" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900 dark:text-white">
            {stats.common_documents}
          </p>
        </div>

        <div className="interactive-card rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            {user?.department_code || 'Department'} Docs
            <Building2 className="h-4 w-4 text-amber-500" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900 dark:text-white">
            {stats.department_documents}
          </p>
        </div>

        <div className="interactive-card rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            My Conversations
            <MessageSquare className="h-4 w-4 text-indigo-500" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900 dark:text-white">
            {stats.total_conversations}
          </p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="interactive-card rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Recent Conversations
            </h2>
            <Link
              to="/employee/conversations"
              className="text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
            >
              View all
            </Link>
          </div>
          {stats.recent_conversations.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">
              No conversations yet. Start a chat in AI Knowledge Chat!
            </p>
          ) : (
            <div className="mt-4 divide-y divide-slate-100 dark:divide-slate-800">
              {stats.recent_conversations.map((c) => (
                <Link
                  key={c.id}
                  to={`/employee/chat?c=${c.id}`}
                  className="flex items-center justify-between py-2.5 text-sm hover:text-indigo-600"
                >
                  <span className="truncate font-medium text-slate-700 dark:text-slate-200">
                    {c.title || 'Untitled conversation'}
                  </span>
                  <span className="ml-3 shrink-0 text-xs text-slate-400">
                    {new Date(c.updated_at).toLocaleDateString()}
                  </span>
                </Link>
              ))}
            </div>
          )}
        </div>

        <div className="interactive-card rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Available Documents
            </h2>
            <Link
              to="/employee/documents"
              className="text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
            >
              View all
            </Link>
          </div>
          <div className="mt-4 divide-y divide-slate-100 dark:divide-slate-800">
            {stats.recent_documents.map((d) => (
              <div key={d.id} className="flex items-center justify-between py-2.5 text-sm">
                <div className="min-w-0">
                  <p className="truncate font-medium text-slate-800 dark:text-slate-200">
                    {d.title}
                  </p>
                  <p className="text-xs text-slate-400">{d.file_name}</p>
                </div>
                <span className="ml-3 shrink-0 rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                  {d.access_scope === 'organization' ? 'Common' : d.department_code}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
