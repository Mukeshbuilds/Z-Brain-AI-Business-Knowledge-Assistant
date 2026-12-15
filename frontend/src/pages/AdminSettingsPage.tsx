import { useEffect, useState } from 'react';
import { ShieldAlert, UserCog } from 'lucide-react';
import { apiClient } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { AuditLog, Department, UserProfile, UserRole } from '../types';

export function AdminSettingsPage() {
  const { user } = useAuth();
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [orgName, setOrgName] = useState(user?.organization_name || '');
  const [savedMsg, setSavedMsg] = useState('');

  useEffect(() => {
    apiClient.get<Department[]>('/api/departments').then((res) => setDepartments(res.data));
    apiClient.get<UserProfile[]>('/api/admin/users').then((res) => setUsers(res.data));
    apiClient.get<AuditLog[]>('/api/admin/audit-logs').then((res) => setAuditLogs(res.data));
  }, []);

  const handleOrgSave = async () => {
    await apiClient.patch('/api/admin/organization', { name: orgName });
    setSavedMsg('Organization settings saved.');
    setTimeout(() => setSavedMsg(''), 2500);
  };

  const handleUserRoleChange = async (uid: string, role: UserRole, deptId: string | null) => {
    const res = await apiClient.patch<UserProfile>(`/api/admin/users/${uid}`, {
      role,
      department_id: deptId,
    });
    setUsers((prev) => prev.map((u) => (u.id === uid ? res.data : u)));
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Organization Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage organization profile, employee departments/roles, and audit trail
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Organization Details
        </h2>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <input
            type="text"
            value={orgName}
            onChange={(e) => setOrgName(e.target.value)}
            className="min-w-[260px] flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
          />
          <button
            onClick={() => void handleOrgSave()}
            className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-500"
          >
            Save Organization
          </button>
          {savedMsg && <span className="text-xs font-medium text-emerald-600">{savedMsg}</span>}
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2">
          <UserCog className="h-4 w-4 text-indigo-500" />
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            Users & Departments
          </h2>
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-400 dark:border-slate-800">
                <th className="pb-2">User</th>
                <th className="pb-2">Department</th>
                <th className="pb-2">Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-3 font-medium text-slate-800 dark:text-slate-200">
                    {u.full_name}
                  </td>
                  <td className="py-3">
                    <select
                      value={u.department_id || ''}
                      onChange={(e) =>
                        void handleUserRoleChange(u.id, u.role, e.target.value || null)
                      }
                      className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-800 dark:text-white"
                    >
                      <option value="">None</option>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.name}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="py-3">
                    <select
                      value={u.role}
                      onChange={(e) =>
                        void handleUserRoleChange(
                          u.id,
                          e.target.value as UserRole,
                          u.department_id || null
                        )
                      }
                      className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-800 dark:text-white"
                    >
                      <option value="employee">Employee</option>
                      <option value="organization_admin">Organization Admin</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-indigo-500" />
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">Audit Logs</h2>
        </div>
        <div className="mt-4 max-h-80 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 uppercase text-slate-400 dark:border-slate-800">
                <th className="pb-2">Action</th>
                <th className="pb-2">Resource</th>
                <th className="pb-2">Details</th>
                <th className="pb-2">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {auditLogs.map((log) => (
                <tr key={log.id}>
                  <td className="py-2 font-semibold text-slate-800 dark:text-slate-200">
                    {log.action}
                  </td>
                  <td className="py-2 text-slate-500">{log.resource_type}</td>
                  <td className="py-2 font-mono text-[11px] text-slate-400">
                    {JSON.stringify(log.details)}
                  </td>
                  <td className="py-2 text-slate-400">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
