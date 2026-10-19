import React, { useState } from 'react';
import { API_BASE } from '../config';
import { Bell, Mail, MessageCircle, Moon, ShieldAlert, Sparkles } from 'lucide-react';

export const Preferences: React.FC = () => {
  const [preferences, setPreferences] = useState({
    agents: {
      portfolio: true,
      debt: true,
      tax: true,
      goal: false,
      spend: true,
    },
    channels: {
      whatsapp: true,
      telegram: true,
      email: true,
      web_push: true,
    },
    quietHours: {
      enabled: true,
      start: '22:00',
      end: '08:00',
    },
    autopilot: false
  });

  const handleToggle = (category: 'agents' | 'channels' | 'root', key: string) => {
    setPreferences(prev => {
      if (category === 'root') {
        return { ...prev, [key]: !(prev as any)[key] };
      }
      const cat = prev[category] as any;
      return {
        ...prev,
        [category]: {
          ...cat,
          [key]: !cat[key]
        }
      };
    });
  };

  const ToggleSwitch = ({ active, onClick }: { active: boolean, onClick: () => void }) => (
    <div
      onClick={onClick}
      className={`w-11 h-6 flex items-center rounded-full p-1 cursor-pointer transition-colors ${active ? 'bg-white' : 'bg-[#2a2a2a]'}`}
    >
      <div className={`w-4 h-4 bg-[#0a0a0a] rounded-full shadow-md transform transition-transform ${active ? 'translate-x-5' : 'translate-x-0'}`} />
    </div>
  );

  return (
    <div className="min-h-screen bg-background p-6 lg:p-8">
      <div className="max-w-4xl mx-auto space-y-8">
        <header className="border-b border-border pb-6">
          <h1 className="text-3xl font-semibold text-white tracking-tight mb-1">Push Preferences</h1>
          <p className="text-secondaryText text-sm">Control how and when FinOS interrupts you.</p>
        </header>

        {/* Autopilot Mode */}
        <div className="glass-panel p-6">
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-sm font-medium text-white flex items-center gap-2">
                <Sparkles size={16} className="text-[#3b82f6]" />
                Autopilot Mode
              </h2>
              <p className="text-xs text-secondaryText mt-1 max-w-xl">
                When enabled, FinOS will automatically calculate the mathematical yield maximum across conflicting tradeoffs and execute the optimal strategy.
              </p>
            </div>
            <ToggleSwitch active={preferences.autopilot} onClick={() => handleToggle('root', 'autopilot')} />
          </div>
          {preferences.autopilot && (
            <div className="mt-4 p-3 bg-[#3b82f6]/10 border border-[#3b82f6]/20 rounded-lg text-[#3b82f6] text-xs">
              <strong>Warning:</strong> Autopilot is active. The system will prioritize Net Worth Maximization autonomously.
            </div>
          )}
        </div>

        {/* Developer Sandbox */}
        <div className="glass-panel p-6 border-dashed border-[#ef4444]/30">
          <h2 className="text-sm font-medium text-[#ef4444] flex items-center gap-2 mb-4">
            Developer Sandbox
          </h2>
          <div className="flex gap-4">
            <button
              onClick={async () => {
                const token = localStorage.getItem('token');
                await fetch(`${API_BASE}/push/trigger-anomaly`, {
                  method: 'POST',
                  headers: {
                    'Content-Type': 'application/json',
                    ...(token ? { Authorization: `Bearer ${token}` } : {}),
                  },
                  body: JSON.stringify({ user_id: 'dev_user', anomaly_type: 'spend' })
                });
                alert('Spend Anomaly Triggered! Check your terminal for the mock WhatsApp/Email log.');
              }}
              className="px-4 py-2 bg-[#ef4444]/10 hover:bg-[#ef4444]/20 border border-[#ef4444]/20 text-[#ef4444] text-xs font-medium rounded transition-colors"
            >
              Simulate Spend Anomaly
            </button>
            <button
              onClick={async () => {
                const token = localStorage.getItem('token');
                await fetch(`${API_BASE}/push/trigger-anomaly`, {
                  method: 'POST',
                  headers: {
                    'Content-Type': 'application/json',
                    ...(token ? { Authorization: `Bearer ${token}` } : {}),
                  },
                  body: JSON.stringify({ user_id: 'dev_user', anomaly_type: 'portfolio' })
                });
                alert('Portfolio Anomaly Triggered! Check your terminal for the mock WhatsApp/Email log.');
              }}
              className="px-4 py-2 bg-[#ef4444]/10 hover:bg-[#ef4444]/20 border border-[#ef4444]/20 text-[#ef4444] text-xs font-medium rounded transition-colors"
            >
              Simulate Portfolio Drift
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {/* Agent Permissions */}
          <div className="space-y-6">
            <h3 className="text-sm font-medium text-white flex items-center gap-2">
              <ShieldAlert size={16} /> Agent Permissions
            </h3>
            <div className="glass-panel p-6 space-y-6">
              {[
                { key: 'portfolio', label: 'Portfolio Agent', desc: 'Allocation drifts, SIP underperformance' },
                { key: 'debt', label: 'Debt Agent', desc: 'EMI reminders, high utilisation warnings' },
                { key: 'tax', label: 'Tax Agent', desc: 'Advance tax deadlines, 80C gaps' },
                { key: 'goal', label: 'Goal Agent', desc: 'Off-track milestones, missing contributions' },
                { key: 'spend', label: 'Spend Agent', desc: 'Unusual charges, subscription anomalies' },
              ].map((agent) => (
                <div key={agent.key} className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-white">{agent.label}</p>
                    <p className="text-xs text-secondaryText mt-0.5">{agent.desc}</p>
                  </div>
                  <ToggleSwitch
                    active={preferences.agents[agent.key as keyof typeof preferences.agents]}
                    onClick={() => handleToggle('agents', agent.key)}
                  />
                </div>
              ))}
            </div>
          </div>

          {/* Channels & Quiet Hours */}
          <div className="space-y-8">
            <div className="space-y-6">
              <h3 className="text-sm font-medium text-white flex items-center gap-2">
                <Bell size={16} /> Notification Channels
              </h3>
              <div className="glass-panel p-6 space-y-6">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <MessageCircle size={18} className="text-[#25D366]" />
                    <div>
                      <p className="text-sm font-medium text-white">WhatsApp (Twilio)</p>
                      <p className="text-xs text-secondaryText mt-0.5">Urgent actionable alerts</p>
                    </div>
                  </div>
                  <ToggleSwitch active={preferences.channels.whatsapp} onClick={() => handleToggle('channels', 'whatsapp')} />
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <MessageCircle size={18} className="text-[#0088cc]" />
                    <div>
                      <p className="text-sm font-medium text-white">Telegram Bot</p>
                      <p className="text-xs text-secondaryText mt-0.5">Instant alerts via Telegram</p>
                    </div>
                  </div>
                  <ToggleSwitch active={preferences.channels.telegram} onClick={() => handleToggle('channels', 'telegram')} />
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <Mail size={18} className="text-[#888]" />
                    <div>
                      <p className="text-sm font-medium text-white">Email Digest</p>
                      <p className="text-xs text-secondaryText mt-0.5">Weekly Sunday summary via SES</p>
                    </div>
                  </div>
                  <ToggleSwitch active={preferences.channels.email} onClick={() => handleToggle('channels', 'email')} />
                </div>
              </div>
            </div>

            <div className="space-y-6">
              <h3 className="text-sm font-medium text-white flex items-center gap-2">
                <Moon size={16} /> Quiet Hours
              </h3>
              <div className="glass-panel p-6">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <p className="text-sm font-medium text-white">Enable Quiet Hours</p>
                    <p className="text-xs text-secondaryText mt-0.5">Silence all non-critical WhatsApps</p>
                  </div>
                  <ToggleSwitch
                    active={preferences.quietHours.enabled}
                    onClick={() => setPreferences(prev => ({ ...prev, quietHours: { ...prev.quietHours, enabled: !prev.quietHours.enabled } }))}
                  />
                </div>
                {preferences.quietHours.enabled && (
                  <div className="flex items-center gap-4 pt-4 border-t border-border">
                    <div className="flex-1">
                      <label className="block text-xs text-secondaryText mb-1">From</label>
                      <input type="time" value={preferences.quietHours.start} readOnly className="input-field py-1.5" />
                    </div>
                    <div className="flex-1">
                      <label className="block text-xs text-secondaryText mb-1">To</label>
                      <input type="time" value={preferences.quietHours.end} readOnly className="input-field py-1.5" />
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
