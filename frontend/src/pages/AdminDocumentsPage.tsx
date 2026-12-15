import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Eye,
  FileSpreadsheet,
  FileText,
  Loader2,
  RefreshCw,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { apiClient } from '../api/client';
import type { Department, DocumentItem } from '../types';

export function AdminDocumentsPage() {
  const { deptCode } = useParams<{ deptCode?: string }>();
  const isAllDepartmentsView = deptCode === 'all';

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [deptFilter, setDeptFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [error, setError] = useState('');

  // Upload modal
  const [showUpload, setShowUpload] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadTitle, setUploadTitle] = useState('');
  const [uploadDesc, setUploadDesc] = useState('');
  const [uploadDeptId, setUploadDeptId] = useState<string>(''); // '' = All Departments (Common)
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  // View details & Delete
  const [viewDoc, setViewDoc] = useState<DocumentItem | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<DocumentItem | null>(null);

  const activeDepartment = departments.find(
    (d) => deptCode && !isAllDepartmentsView && d.code.toUpperCase() === deptCode.toUpperCase()
  );

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const deptRes = await apiClient.get<Department[]>('/api/departments');
      setDepartments(deptRes.data);

      const matchedDept = deptRes.data.find(
        (d) => deptCode && !isAllDepartmentsView && d.code.toUpperCase() === deptCode.toUpperCase()
      );

      const docsRes = await apiClient.get<DocumentItem[]>('/api/documents', {
        params: {
          common_only: isAllDepartmentsView ? true : undefined,
          department_id: matchedDept ? matchedDept.id : deptFilter || undefined,
          status_filter: statusFilter || undefined,
        },
      });
      setDocuments(docsRes.data);

      // Auto-populate upload department based on sidebar selection
      if (isAllDepartmentsView || !deptCode) {
        setUploadDeptId('');
      } else if (matchedDept) {
        setUploadDeptId(matchedDept.id);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load documents');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, [deptCode, deptFilter, statusFilter]);

  const handleFilePick = (file: File | null) => {
    if (!file) return;
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!ext || !['pdf', 'docx', 'xlsx'].includes(ext)) {
      setError('Only PDF, DOCX, and XLSX files are supported.');
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      setError('Maximum file size is 20 MB.');
      return;
    }
    setError('');
    setUploadFile(file);
    if (!uploadTitle) {
      setUploadTitle(file.name.replace(/\.[^/.]+$/, '').replace(/[_-]+/g, ' '));
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadFile || !uploadTitle.trim()) return;
    setUploading(true);
    setUploadProgress(0);
    setError('');
    try {
      const form = new FormData();
      form.append('file', uploadFile);
      form.append('title', uploadTitle.trim());
      if (uploadDesc.trim()) form.append('description', uploadDesc.trim());
      if (uploadDeptId) {
        form.append('department_id', uploadDeptId);
        form.append('access_scope', 'department');
      } else {
        form.append('access_scope', 'organization');
      }
      form.append('auto_process', 'true');

      await apiClient.post('/api/documents/upload', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (evt) => {
          if (evt.total) {
            setUploadProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      });
      setShowUpload(false);
      setUploadFile(null);
      setUploadTitle('');
      setUploadDesc('');
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleProcess = async (docId: string) => {
    try {
      await apiClient.post(`/api/documents/${docId}/process`, null, { params: { force: true } });
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Processing failed');
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await apiClient.delete(`/api/documents/${deleteTarget.id}`);
      setDeleteTarget(null);
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Delete failed');
    }
  };

  const filtered = documents.filter(
    (d) =>
      d.title.toLowerCase().includes(search.toLowerCase()) ||
      d.file_name.toLowerCase().includes(search.toLowerCase())
  );

  const pageTitle = isAllDepartmentsView
    ? 'All Departments (Common Documents)'
    : activeDepartment
    ? `${activeDepartment.name} (${activeDepartment.code}) Documents`
    : 'All Organization Documents';

  const pageSubtitle = isAllDepartmentsView
    ? 'Common company documents accessible to every employee across all departments.'
    : activeDepartment
    ? `Documents assigned specifically to ${activeDepartment.name} employees.`
    : 'Complete view of all common and department-specific company documents.';

  const statusBadge = (status: string) => {
    switch (status) {
      case 'ready':
        return (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
            <CheckCircle2 className="h-3 w-3" /> Ready
          </span>
        );
      case 'processing':
        return (
          <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
            <Loader2 className="h-3 w-3 animate-spin" /> Processing
          </span>
        );
      case 'failed':
        return (
          <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-semibold text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
            <AlertCircle className="h-3 w-3" /> Failed
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-700 dark:bg-amber-950/60 dark:text-amber-300">
            <Clock className="h-3 w-3" /> Pending
          </span>
        );
    }
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{pageTitle}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">{pageSubtitle}</p>
        </div>
        <button
          onClick={() => setShowUpload(true)}
          className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs hover:bg-indigo-500"
        >
          <Upload className="h-4 w-4" />
          Upload Document
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/60 dark:text-rose-300">
          {error}
        </div>
      )}

      <div className="flex flex-wrap gap-3">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search documents by title or filename..."
          className="min-w-[240px] flex-1 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm outline-none focus:border-indigo-500 dark:border-slate-800 dark:bg-slate-900 dark:text-white"
        />
        {!deptCode && (
          <select
            value={deptFilter}
            onChange={(e) => setDeptFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-800 dark:bg-slate-900 dark:text-white"
          >
            <option value="">All Departments</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name} ({d.code})
              </option>
            ))}
          </select>
        )}
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-800 dark:bg-slate-900 dark:text-white"
        >
          <option value="">All Statuses</option>
          <option value="ready">Ready</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
      </div>

      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs dark:border-slate-800 dark:bg-slate-900">
        {loading ? (
          <div className="flex h-48 items-center justify-center">
            <Loader2 className="h-7 w-7 animate-spin text-indigo-600" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500 dark:text-slate-400">
            No documents found in this section. Click <strong>Upload Document</strong> to add one.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-800/60 dark:text-slate-400">
                <tr>
                  <th className="px-5 py-3 font-semibold">Document</th>
                  <th className="px-5 py-3 font-semibold">Visibility</th>
                  <th className="px-5 py-3 font-semibold">Status</th>
                  <th className="px-5 py-3 font-semibold">Chunks</th>
                  <th className="px-5 py-3 font-semibold">Uploaded</th>
                  <th className="px-5 py-3 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {filtered.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/40">
                    <td className="px-5 py-3.5">
                      <div className="flex items-center gap-3">
                        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
                          {doc.file_type === 'xlsx' ? (
                            <FileSpreadsheet className="h-4 w-4" />
                          ) : (
                            <FileText className="h-4 w-4" />
                          )}
                        </div>
                        <div>
                          <p className="font-semibold text-slate-900 dark:text-white">{doc.title}</p>
                          <p className="text-xs text-slate-500 dark:text-slate-400">
                            {doc.file_name} •{' '}
                            {doc.file_size ? `${Math.round(doc.file_size / 1024)} KB` : ''}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="px-5 py-3.5 text-xs font-medium text-slate-600 dark:text-slate-300">
                      {doc.access_scope === 'organization' && !doc.department_id
                        ? 'All Departments (Common)'
                        : `${doc.department_name || 'Department'} (${doc.access_scope})`}
                    </td>
                    <td className="px-5 py-3.5">{statusBadge(doc.processing_status)}</td>
                    <td className="px-5 py-3.5 text-slate-600 dark:text-slate-300">
                      {doc.chunk_count}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-400">
                      {new Date(doc.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => setViewDoc(doc)}
                          title="View details"
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-indigo-600 dark:hover:bg-slate-800"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() => void handleProcess(doc.id)}
                          title="Reprocess embeddings"
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-indigo-600 dark:hover:bg-slate-800"
                        >
                          <RefreshCw className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() => setDeleteTarget(doc)}
                          title="Delete document"
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/50"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Upload Modal */}
      {showUpload && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
          <div className="max-h-[90dvh] w-full max-w-lg overflow-y-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-xl dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">Upload Document</h2>
              <button
                onClick={() => setShowUpload(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <form onSubmit={handleUploadSubmit} className="space-y-4">
              <label
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  handleFilePick(e.dataTransfer.files?.[0] || null);
                }}
                className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-6 text-center transition hover:border-indigo-500 dark:border-slate-700 dark:bg-slate-800/50"
              >
                <Upload className="mb-2 h-6 w-6 text-indigo-500" />
                <span className="text-sm font-medium text-slate-700 dark:text-slate-200">
                  {uploadFile ? uploadFile.name : 'Drag & drop PDF, DOCX, or XLSX here'}
                </span>
                <span className="mt-1 text-xs text-slate-400">Max 20 MB • SHA-256 deduplicated</span>
                <input
                  type="file"
                  accept=".pdf,.docx,.xlsx"
                  className="hidden"
                  onChange={(e) => handleFilePick(e.target.files?.[0] || null)}
                />
              </label>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                  Document Title
                </label>
                <input
                  type="text"
                  required
                  value={uploadTitle}
                  onChange={(e) => setUploadTitle(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                  Description (Optional)
                </label>
                <textarea
                  rows={2}
                  value={uploadDesc}
                  onChange={(e) => setUploadDesc(e.target.value)}
                  placeholder="Brief summary of this policy or document..."
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                  Target Department / Visibility
                </label>
                <select
                  value={uploadDeptId}
                  onChange={(e) => setUploadDeptId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
                >
                  <option value="">All Departments (Common Organization-wide)</option>
                  {departments.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name} ({d.code}) — Department Only
                    </option>
                  ))}
                </select>
              </div>

              {uploading && (
                <div className="space-y-1">
                  <div className="flex justify-between text-xs text-slate-500">
                    <span>Uploading & indexing embeddings...</span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                    <div
                      className="h-full bg-indigo-600 transition-all"
                      style={{ width: `${uploadProgress}%` }}
                    />
                  </div>
                </div>
              )}

              <button
                type="submit"
                disabled={uploading || !uploadFile}
                className="w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                {uploading ? 'Uploading & Processing...' : 'Upload & Process Document'}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Details Modal */}
      {viewDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
          <div className="max-h-[90dvh] w-full max-w-md overflow-y-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-xl dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-base font-bold text-slate-900 dark:text-white">{viewDoc.title}</h2>
              <button onClick={() => setViewDoc(null)} className="text-slate-400">
                <X className="h-5 w-5" />
              </button>
            </div>
            <dl className="space-y-2.5 text-sm">
              <div>
                <dt className="text-xs text-slate-400">Filename</dt>
                <dd className="font-medium text-slate-800 dark:text-slate-200">{viewDoc.file_name}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-400">Description</dt>
                <dd className="text-slate-700 dark:text-slate-300">
                  {viewDoc.description || 'No description provided'}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-400">Access Scope</dt>
                <dd className="capitalize text-slate-800 dark:text-slate-200">
                  {viewDoc.access_scope} ({viewDoc.department_name || 'All Departments'})
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-400">Storage Path</dt>
                <dd className="break-all font-mono text-xs text-slate-500">{viewDoc.storage_path}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-400">Indexed Chunks</dt>
                <dd className="font-semibold text-slate-800 dark:text-slate-200">
                  {viewDoc.chunk_count}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      )}

      {/* Delete Modal */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
          <div className="w-full max-w-sm rounded-2xl border border-slate-200 bg-white p-6 shadow-xl dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-base font-bold text-slate-900 dark:text-white">Delete Document?</h2>
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
              This will permanently remove <strong>{deleteTarget.title}</strong>, its vector chunks,
              and the file in Supabase Storage.
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                onClick={() => setDeleteTarget(null)}
                className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium dark:border-slate-700"
              >
                Cancel
              </button>
              <button
                onClick={() => void handleDelete()}
                className="rounded-xl bg-rose-600 px-4 py-2 text-sm font-semibold text-white hover:bg-rose-500"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
