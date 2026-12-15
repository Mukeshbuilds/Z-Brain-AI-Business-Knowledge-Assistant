import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { MessageSquare, MessageSquarePlus, Trash2 } from 'lucide-react';
import { apiClient } from '../api/client';
import type { ConversationSummary } from '../types';

export function EmployeeConversationsPage() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiClient
      .get<ConversationSummary[]>('/api/chat/conversations')
      .then((res) => setConversations(res.data))
      .finally(() => setLoading(false));
  }, []);

  const handleDelete = async (id: string) => {
    await apiClient.delete(`/api/chat/conversations/${id}`);
    setConversations((prev) => prev.filter((c) => c.id !== id));
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">My Conversations</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Continue previous AI knowledge sessions or start a new one
          </p>
        </div>
        <Link
          to="/employee/chat"
          className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-500"
        >
          <MessageSquarePlus className="h-4 w-4" />
          New Chat
        </Link>
      </div>

      <div className="divide-y divide-slate-100 rounded-2xl border border-slate-200 bg-white dark:divide-slate-800 dark:border-slate-800 dark:bg-slate-900">
        {loading ? (
          <p className="p-6 text-sm text-slate-500">Loading conversations...</p>
        ) : conversations.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">
            No conversations yet. Ask a question in AI Knowledge Chat!
          </p>
        ) : (
          conversations.map((conv) => (
            <div key={conv.id} className="flex items-center justify-between p-4">
              <Link
                to={`/employee/chat?c=${conv.id}`}
                className="flex min-w-0 flex-1 items-center gap-3 hover:text-indigo-600"
              >
                <MessageSquare className="h-4 w-4 shrink-0 text-indigo-500" />
                <div className="min-w-0">
                  <p className="truncate font-medium text-slate-800 dark:text-slate-200">
                    {conv.title || 'Untitled Conversation'}
                  </p>
                  <p className="text-xs text-slate-400">
                    Updated {new Date(conv.updated_at).toLocaleString()}
                  </p>
                </div>
              </Link>
              <button
                onClick={() => void handleDelete(conv.id)}
                className="ml-3 rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40"
                title="Delete conversation"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
