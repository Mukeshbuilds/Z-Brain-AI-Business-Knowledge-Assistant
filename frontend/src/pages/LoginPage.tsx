import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { BrainCircuit, Info, Lock, Mail, ShieldCheck, UserCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import type { AccountType } from '../types';

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [accountType, setAccountType] = useState<AccountType>('employee');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const profile = await login(email, password, accountType);
      if (profile.role === 'organization_admin') {
        navigate('/admin/dashboard');
      } else {
        navigate('/employee/dashboard');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid email or password');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden bg-gradient-to-br from-slate-100 via-indigo-50/50 to-slate-100 px-4 py-8 dark:from-slate-950 dark:via-slate-900 dark:to-slate-950">
      {/* Ambient floating background shapes */}
      <div className="pointer-events-none absolute -top-24 -left-24 h-80 w-80 rounded-full bg-indigo-400/20 blur-3xl animate-float-slow dark:bg-indigo-600/15" />
      <div className="pointer-events-none absolute -right-24 -bottom-24 h-96 w-96 rounded-full bg-violet-400/20 blur-3xl animate-float-reverse dark:bg-violet-600/15" />
      <div className="pointer-events-none absolute top-1/4 right-1/4 h-40 w-40 rounded-full bg-sky-300/20 blur-2xl animate-float-slow dark:bg-sky-500/10" />

      <div className="relative z-10 w-full max-w-md space-y-4 animate-fade-slide-up">
        <div className="rounded-2xl border border-slate-200/90 bg-white/95 p-8 shadow-xl shadow-slate-200/60 backdrop-blur-sm dark:border-slate-800 dark:bg-slate-900/95 dark:shadow-none">
          <div className="mb-6 flex flex-col items-center text-center">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-500/25 animate-float-slow">
              <BrainCircuit className="h-6 w-6" />
            </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Sign in to Z-Brain
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            AI-Powered Business Knowledge Assistant
          </p>
        </div>

        {/* Account Type Selector */}
        <div className="mb-6 grid grid-cols-2 gap-2.5 rounded-xl bg-slate-100 p-1.5 dark:bg-slate-800">
          <button
            type="button"
            onClick={() => {
              setAccountType('employee');
              setEmail('');
              setPassword('');
              setError('');
            }}
            className={`flex items-center justify-center gap-2 rounded-lg py-2.5 text-xs font-semibold transition ${
              accountType === 'employee'
                ? 'bg-white text-indigo-700 shadow-xs dark:bg-slate-900 dark:text-indigo-300'
                : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
            }`}
          >
            <UserCheck className="h-4 w-4" />
            Employee Login
          </button>
          <button
            type="button"
            onClick={() => {
              setAccountType('admin');
              setEmail('');
              setPassword('');
              setError('');
            }}
            className={`flex items-center justify-center gap-2 rounded-lg py-2.5 text-xs font-semibold transition ${
              accountType === 'admin'
                ? 'bg-white text-indigo-700 shadow-xs dark:bg-slate-900 dark:text-indigo-300'
                : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
            }`}
          >
            <ShieldCheck className="h-4 w-4" />
            Admin Login
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/50 dark:text-rose-300">
            {error}
          </div>
        )}

        <form key={accountType} onSubmit={handleSubmit} autoComplete="off" className="space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400">
              Work Email
            </label>
            <div className="relative">
              <Mail className="pointer-events-none absolute top-3 left-3.5 h-4 w-4 text-slate-400" />
              <input
                key={`email-${accountType}`}
                name={`${accountType}-email`}
                type="email"
                required
                autoComplete="off"
                readOnly={accountType === 'admin'}
                onFocus={(e) => {
                  if (e.currentTarget.readOnly) e.currentTarget.readOnly = false;
                }}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder={
                  accountType === 'admin' ? 'admin123@gmail.com' : 'you@ztechsolutions.com'
                }
                className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pr-4 pl-10 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:bg-white focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-white dark:focus:bg-slate-800"
              />
            </div>
          </div>

          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400">
                Password
              </label>
              <Link
                to="/forgot-password"
                className="text-xs font-medium text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
              >
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <Lock className="pointer-events-none absolute top-3 left-3.5 h-4 w-4 text-slate-400" />
              <input
                key={`password-${accountType}`}
                name={`${accountType}-password`}
                type="password"
                required
                autoComplete="new-password"
                readOnly={accountType === 'admin'}
                onFocus={(e) => {
                  if (e.currentTarget.readOnly) e.currentTarget.readOnly = false;
                }}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={accountType === 'admin' ? 'admin123' : '••••••••'}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pr-4 pl-10 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:bg-white focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-white dark:focus:bg-slate-800"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting
              ? 'Signing in...'
              : accountType === 'admin'
              ? 'Sign in as Organization Admin'
              : 'Sign in as Employee'}
          </button>
        </form>

        {accountType === 'employee' ? (
          <p className="mt-6 text-center text-sm text-slate-500 dark:text-slate-400">
            New employee?{' '}
            <Link
              to="/register"
              className="font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
            >
              Register Employee Account
            </Link>
          </p>
        ) : (
          <p className="mt-6 text-center text-xs text-slate-400">
            Organization Admin accounts are provisioned securely in the database.
          </p>
        )}
        </div>

        {/* Portal guidance note */}
        <div className="rounded-xl border border-indigo-200/80 bg-white/85 px-4 py-3 text-xs text-slate-600 shadow-xs backdrop-blur-xs dark:border-indigo-900/50 dark:bg-slate-900/85 dark:text-slate-300">
          <div className="flex items-start gap-2.5">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-indigo-600 dark:text-indigo-400" />
            <p className="leading-relaxed">
              <strong className="font-semibold text-slate-800 dark:text-white">Note:</strong> For
              employee management and document uploads, select <strong>Admin Login</strong> to enter
              the Admin Dashboard. For employees, select <strong>Employee Login</strong> to go to
              the Employee Dashboard.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
