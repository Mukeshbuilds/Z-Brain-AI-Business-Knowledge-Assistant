import React, { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  BookOpen,
  Check,
  Copy,
  FileText,
  History,
  Loader2,
  MessageSquarePlus,
  Send,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react';
import { apiClient } from '../api/client';
import type {
  ChatMessage,
  ChatResponse,
  ConversationDetail,
  ConversationSummary,
  Department,
} from '../types';

const SUGGESTED_QUESTIONS = [
  'How many annual leaves are available?',
  'What is the work-from-home policy?',
  'What are the company IT security guidelines?',
  'What is the salary structure for engineers?',
];

export function ChatPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(searchParams.get('c'));
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [selectedDeptId, setSelectedDeptId] = useState<string>('');
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [showHistoryMobile, setShowHistoryMobile] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadConversations = async () => {
    try {
      const res = await apiClient.get<ConversationSummary[]>('/api/chat/conversations');
      setConversations(res.data);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    void loadConversations();
    apiClient
      .get<Department[]>('/api/departments')
      .then((res) => setDepartments(res.data))
      .catch(() => {});
  }, []);

  useEffect(() => {
    const cid = searchParams.get('c');
    setActiveConvId(cid);
    if (!cid) {
      setMessages([]);
      return;
    }
    apiClient
      .get<ConversationDetail>(`/api/chat/conversations/${cid}`)
      .then((res) => setMessages(res.data.messages))
      .catch(() => {
        setMessages([]);
      });
  }, [searchParams]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const handleNewChat = () => {
    setActiveConvId(null);
    setMessages([]);
    setSearchParams({});
    setError('');
  };

  const handleDeleteConversation = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await apiClient.delete(`/api/chat/conversations/${id}`);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (activeConvId === id) {
        handleNewChat();
      }
    } catch {
      // ignore
    }
  };

  const handleCopy = async (id: string, text: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1800);
  };

  const sendQuestion = async (questionText: string) => {
    const trimmed = questionText.trim();
    if (!trimmed || sending) return;
    setError('');
    setInput('');

    const optimisticUser: ChatMessage = {
      id: `temp-${Date.now()}`,
      conversation_id: activeConvId || 'pending',
      role: 'user',
      content: trimmed,
      source_references: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);
    setSending(true);

    try {
      const res = await apiClient.post<ChatResponse>('/api/chat/ask', {
        question: trimmed,
        conversation_id: activeConvId || undefined,
        department_id: selectedDeptId || undefined,
      });

      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticUser.id),
        res.data.user_message,
        res.data.assistant_message,
      ]);

      if (!activeConvId) {
        setActiveConvId(res.data.conversation_id);
        setSearchParams({ c: res.data.conversation_id });
      }
      void loadConversations();
    } catch (err: any) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUser.id));
      setInput(trimmed);
      setError(err.response?.data?.detail || 'Failed to get an answer from Z-Brain.');
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void sendQuestion(input);
  };

  return (
    <div className="relative mx-auto flex h-[calc(100dvh-6.25rem)] max-w-7xl gap-4 overflow-hidden">
      {/* Mobile Conversation History Overlay */}
      {showHistoryMobile && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 backdrop-blur-xs md:hidden"
          onClick={() => setShowHistoryMobile(false)}
        />
      )}

      {/* Conversation History Panel */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 shrink-0 flex-col rounded-r-2xl border border-slate-200 bg-white shadow-xl transition-transform duration-200 dark:border-slate-800 dark:bg-slate-900 md:static md:translate-x-0 md:rounded-2xl md:shadow-none ${
          showHistoryMobile ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center gap-2 border-b border-slate-200 p-3 dark:border-slate-800">
          <button
            onClick={() => {
              handleNewChat();
              setShowHistoryMobile(false);
            }}
            className="interactive-btn flex flex-1 items-center justify-center gap-2 rounded-xl bg-indigo-600 px-3 py-2 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-500"
          >
            <MessageSquarePlus className="h-4 w-4" />
            New Conversation
          </button>
          <button
            onClick={() => setShowHistoryMobile(false)}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 md:hidden"
            aria-label="Close history"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="flex-1 space-y-1 overflow-y-auto p-2">
          {conversations.length === 0 ? (
            <p className="px-3 py-6 text-center text-xs text-slate-400">
              Your conversation history will appear here.
            </p>
          ) : (
            conversations.map((conv) => (
              <div
                key={conv.id}
                onClick={() => {
                  setSearchParams({ c: conv.id });
                  setShowHistoryMobile(false);
                }}
                className={`group flex cursor-pointer items-center justify-between rounded-xl px-3 py-2 text-xs font-medium transition ${
                  activeConvId === conv.id
                    ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300'
                    : 'text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800'
                }`}
              >
                <span className="truncate">{conv.title || 'New Conversation'}</span>
                <button
                  onClick={(e) => handleDeleteConversation(conv.id, e)}
                  className="ml-2 rounded p-1 text-slate-400 hover:text-rose-500 md:hidden md:group-hover:block"
                  title="Delete conversation"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Main Chat Window */}
      <section className="flex flex-1 flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        {/* Chat header */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-3 py-3 sm:px-5 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowHistoryMobile(true)}
              className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 md:hidden"
              title="Conversation history"
            >
              <History className="h-4 w-4" />
            </button>
            <Sparkles className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            <h1 className="text-sm font-semibold text-slate-900 dark:text-white">
              Z-Brain Knowledge Assistant
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={selectedDeptId}
              onChange={(e) => setSelectedDeptId(e.target.value)}
              className="max-w-[160px] truncate rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none sm:max-w-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
            >
              <option value="">All Authorized Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.code})
                </option>
              ))}
            </select>
            <button
              onClick={handleNewChat}
              className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 md:hidden"
            >
              New
            </button>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
                <BookOpen className="h-7 w-7" />
              </div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                Ask anything about company policies & docs
              </h2>
              <p className="mt-1 max-w-md text-sm text-slate-500 dark:text-slate-400">
                Answers are grounded in your authorized organization documents with source citations
                and page references.
              </p>
              <div className="mt-6 grid max-w-xl gap-2.5 sm:grid-cols-2">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    onClick={() => void sendQuestion(q)}
                    className="interactive-card rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-left text-xs font-medium text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/50 dark:border-slate-800 dark:bg-slate-800/60 dark:text-slate-300 dark:hover:border-indigo-700"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex animate-fade-slide-up ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-3xl rounded-2xl px-4 py-3 text-sm shadow-2xs ${
                    msg.role === 'user'
                      ? 'bg-gradient-to-br from-indigo-600 to-indigo-700 text-white'
                      : 'border border-slate-200/90 bg-slate-50/90 text-slate-800 dark:border-slate-800 dark:bg-slate-800/70 dark:text-slate-100'
                  }`}
                >
                  {msg.role === 'user' ? (
                    <div className="whitespace-pre-wrap leading-relaxed">{msg.content}</div>
                  ) : (
                    <div className="space-y-2.5 leading-relaxed">
                      <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        components={{
                          p: ({ children }) => <p className="leading-relaxed last:mb-0">{children}</p>,
                          strong: ({ children }) => (
                            <strong className="font-semibold text-slate-900 dark:text-white">
                              {children}
                            </strong>
                          ),
                          em: ({ children }) => <em className="italic">{children}</em>,
                          h1: ({ children }) => (
                            <h1 className="mt-3 text-base font-bold text-slate-900 dark:text-white">
                              {children}
                            </h1>
                          ),
                          h2: ({ children }) => (
                            <h2 className="mt-3 text-sm font-bold text-slate-900 dark:text-white">
                              {children}
                            </h2>
                          ),
                          h3: ({ children }) => (
                            <h3 className="mt-2 text-sm font-semibold text-slate-900 dark:text-white">
                              {children}
                            </h3>
                          ),
                          ul: ({ children }) => (
                            <ul className="list-disc space-y-1 pl-5">{children}</ul>
                          ),
                          ol: ({ children }) => (
                            <ol className="list-decimal space-y-1 pl-5">{children}</ol>
                          ),
                          li: ({ children }) => <li className="leading-relaxed">{children}</li>,
                          blockquote: ({ children }) => (
                            <blockquote className="border-l-2 border-indigo-400 pl-3 italic text-slate-600 dark:text-slate-300">
                              {children}
                            </blockquote>
                          ),
                          code: ({ className, children }) => {
                            const isBlock = Boolean(className);
                            return isBlock ? (
                              <code className="block overflow-x-auto rounded-lg bg-slate-900 p-3 font-mono text-xs text-slate-100">
                                {children}
                              </code>
                            ) : (
                              <code className="rounded bg-slate-200/80 px-1.5 py-0.5 font-mono text-xs text-slate-900 dark:bg-slate-700 dark:text-slate-100">
                                {children}
                              </code>
                            );
                          },
                          table: ({ children }) => (
                            <div className="overflow-x-auto">
                              <table className="w-full border-collapse text-xs">{children}</table>
                            </div>
                          ),
                          th: ({ children }) => (
                            <th className="border border-slate-300 bg-slate-100 px-2.5 py-1.5 text-left font-semibold dark:border-slate-700 dark:bg-slate-800">
                              {children}
                            </th>
                          ),
                          td: ({ children }) => (
                            <td className="border border-slate-300 px-2.5 py-1.5 dark:border-slate-700">
                              {children}
                            </td>
                          ),
                        }}
                      >
                        {msg.content}
                      </ReactMarkdown>
                    </div>
                  )}

                  {msg.role === 'assistant' && (
                    <div className="mt-3 flex items-center justify-between border-t border-slate-200/80 pt-2 dark:border-slate-700/80">
                      <span className="text-[11px] font-medium text-slate-400">
                        {msg.source_references.length > 0
                          ? `Grounded in ${msg.source_references.length} source(s)`
                          : 'No matching document citations'}
                      </span>
                      <button
                        onClick={() => void handleCopy(msg.id, msg.content)}
                        className="flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-slate-500 hover:bg-slate-200/60 dark:text-slate-400 dark:hover:bg-slate-700"
                      >
                        {copiedId === msg.id ? (
                          <>
                            <Check className="h-3.5 w-3.5 text-emerald-500" />
                            Copied
                          </>
                        ) : (
                          <>
                            <Copy className="h-3.5 w-3.5" />
                            Copy
                          </>
                        )}
                      </button>
                    </div>
                  )}

                  {msg.role === 'assistant' && msg.source_references.length > 0 && (
                    <div className="mt-3 space-y-1.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                        Sources
                      </p>
                      <div className="grid gap-2 sm:grid-cols-2">
                        {msg.source_references.map((src, i) => (
                          <div
                            key={`${src.chunk_id}-${i}`}
                            className="rounded-xl border border-slate-200 bg-white p-2.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                          >
                            <div className="flex items-center gap-1.5 font-semibold text-indigo-700 dark:text-indigo-300">
                              <FileText className="h-3.5 w-3.5 shrink-0" />
                              <span className="truncate">{src.file_name || src.title}</span>
                            </div>
                            <div className="mt-1 flex flex-wrap gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                              {src.page_number && <span>Page {src.page_number}</span>}
                              {src.section_name && (
                                <span className="truncate">• {src.section_name}</span>
                              )}
                              {src.department_code && (
                                <span className="rounded bg-slate-100 px-1.5 py-0.2 dark:bg-slate-800">
                                  {src.department_code}
                                </span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))
          )}

          {sending && (
            <div className="flex justify-start">
              <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600 dark:border-slate-800 dark:bg-slate-800/70 dark:text-slate-300">
                <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
                Searching authorized documents & generating answer...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Error banner */}
        {error && (
          <div className="mx-5 mb-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/60 dark:text-rose-300">
            {error}
          </div>
        )}

        {/* Input */}
        <form
          onSubmit={handleSubmit}
          className="border-t border-slate-200 p-4 dark:border-slate-800"
        >
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question about HR policies, IT security, onboarding, or salary structure..."
              className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:bg-white focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="flex h-11 items-center gap-2 rounded-xl bg-indigo-600 px-5 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
