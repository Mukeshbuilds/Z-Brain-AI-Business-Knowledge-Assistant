import { useEffect, useState } from 'react';
import { FileSpreadsheet, FileText, Loader2 } from 'lucide-react';
import { apiClient } from '../api/client';
import type { DocumentItem } from '../types';

export function EmployeeDocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  useEffect(() => {
    apiClient
      .get<DocumentItem[]>('/api/documents')
      .then((res) => setDocuments(res.data))
      .finally(() => setLoading(false));
  }, []);

  const filtered = documents.filter(
    (d) =>
      d.title.toLowerCase().includes(search.toLowerCase()) ||
      d.file_name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Available Documents</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Organization-wide policies and documents authorized for your department
        </p>
      </div>

      <input
        type="text"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder="Search authorized documents..."
        className="w-full max-w-md rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm outline-none focus:border-indigo-500 dark:border-slate-800 dark:bg-slate-900 dark:text-white"
      />

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-40 rounded-2xl bg-slate-200/80 dark:bg-slate-800/80" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
          No authorized documents match your search.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((doc) => (
            <div
              key={doc.id}
              className="interactive-card rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
                  {doc.file_type === 'xlsx' ? (
                    <FileSpreadsheet className="h-5 w-5" />
                  ) : (
                    <FileText className="h-5 w-5" />
                  )}
                </div>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                  {doc.access_scope === 'organization'
                    ? 'Common (Org-wide)'
                    : doc.department_name || 'Department'}
                </span>
              </div>
              <h2 className="mt-4 font-semibold text-slate-900 dark:text-white">{doc.title}</h2>
              <p className="mt-1 truncate text-xs text-slate-500 dark:text-slate-400">
                {doc.file_name}
              </p>
              {doc.description && (
                <p className="mt-2 line-clamp-2 text-xs text-slate-600 dark:text-slate-300">
                  {doc.description}
                </p>
              )}
              <div className="mt-4 flex items-center justify-between text-[11px] text-slate-400">
                <span className="uppercase">{doc.file_type}</span>
                <span>{new Date(doc.created_at).toLocaleDateString()}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
