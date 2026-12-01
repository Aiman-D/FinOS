import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { API_BASE } from '../config';

type Reminder = { id: number; text: string; due_at: string };
type Habit = { id: number; name: string; streak: number; done_today: boolean };
type Summary = {
  date: string;
  spent_today: number;
  spent_this_month: number;
  upcoming_reminders: Reminder[];
  habits: Habit[];
};

const inr = (n: number) => `₹${n.toLocaleString('en-IN', { maximumFractionDigits: 0 })}`;

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${localStorage.getItem('token')}`,
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) throw new Error(`${res.status}`);
  return res.json() as Promise<T>;
}

/** Reminders, habits and expense logging: the same /companion API the Telegram bot and Apple Watch app use. */
export const Daily = () => {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [input, setInput] = useState('');
  const [reply, setReply] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      setSummary(await api<Summary>('/companion/summary'));
    } catch {
      setError('Could not load your day. Are you signed in?');
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api<{ reply: string }>('/companion/message', {
        method: 'POST',
        body: JSON.stringify({ text, source: 'web' }),
      });
      setReply(res.reply);
      setInput('');
      await refresh();
    } catch {
      setError('FinOS could not process that.');
    } finally {
      setBusy(false);
    }
  };

  const logHabit = async (name: string) => {
    await api(`/companion/habits/${encodeURIComponent(name)}/log`, { method: 'POST' });
    await refresh();
  };

  const cancelReminder = async (id: number) => {
    await api(`/companion/reminders/${id}`, { method: 'DELETE' });
    await refresh();
  };

  return (
    <div className="p-4 md:p-8 space-y-6 max-w-5xl mx-auto">
      <header>
        <h1 className="text-2xl font-semibold text-white tracking-tight">My Day</h1>
        <p className="text-secondaryText text-sm mt-1">
          Type naturally: <code>remind me to pay rent tomorrow at 9am</code>, <code>spent 450 on swiggy</code>,{' '}
          <code>did gym</code>, or ask a financial question.
        </p>
      </header>

      <form onSubmit={submit} className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Log or ask anything…"
          className="flex-1 bg-[#1a1a1a] border border-border rounded-xl px-4 py-3 text-white focus:outline-none focus:border-[#3b82f6]"
        />
        <button
          type="submit"
          disabled={busy || !input.trim()}
          className="px-5 rounded-xl bg-[#3b82f6] text-white font-medium disabled:opacity-50"
        >
          {busy ? '…' : 'Send'}
        </button>
      </form>

      {reply && <div className="p-4 rounded-xl bg-[#111] border border-border text-white whitespace-pre-wrap">{reply}</div>}
      {error && <div className="text-sm text-red-400">{error}</div>}

      {summary && (
        <div className="grid gap-4 md:grid-cols-3">
          <section className="p-5 rounded-xl bg-[#111] border border-border">
            <h2 className="text-sm text-secondaryText mb-3">Spending</h2>
            <p className="text-3xl font-semibold text-white">{inr(summary.spent_today)}</p>
            <p className="text-xs text-secondaryText mt-1">today · {inr(summary.spent_this_month)} this month</p>
          </section>

          <section className="p-5 rounded-xl bg-[#111] border border-border">
            <h2 className="text-sm text-secondaryText mb-3">Habits</h2>
            {summary.habits.length === 0 && <p className="text-sm text-secondaryText">Try “did gym”.</p>}
            <ul className="space-y-2">
              {summary.habits.map((h) => (
                <li key={h.id} className="flex items-center justify-between">
                  <button
                    onClick={() => logHabit(h.name)}
                    disabled={h.done_today}
                    className="flex items-center gap-2 text-white disabled:opacity-60"
                  >
                    <span>{h.done_today ? '✅' : '⬜'}</span>
                    <span className="capitalize">{h.name}</span>
                  </button>
                  <span className="text-xs text-secondaryText">{h.streak}d streak</span>
                </li>
              ))}
            </ul>
          </section>

          <section className="p-5 rounded-xl bg-[#111] border border-border">
            <h2 className="text-sm text-secondaryText mb-3">Upcoming reminders</h2>
            {summary.upcoming_reminders.length === 0 && <p className="text-sm text-secondaryText">Nothing scheduled.</p>}
            <ul className="space-y-3">
              {summary.upcoming_reminders.map((r) => (
                <li key={r.id} className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-white text-sm">{r.text}</p>
                    <p className="text-xs text-secondaryText">
                      {new Date(r.due_at).toLocaleString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })}
                    </p>
                  </div>
                  <button onClick={() => cancelReminder(r.id)} className="text-xs text-secondaryText hover:text-red-400">
                    cancel
                  </button>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
};
