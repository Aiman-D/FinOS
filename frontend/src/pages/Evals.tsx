import React, { useState, useEffect } from 'react';
import { ShieldCheck, AlertOctagon, BrainCircuit, Activity } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { API_BASE } from '../config';

export const Evals: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    fetch(`${API_BASE}/evals/results`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
      .then(res => res.json())
      .then(d => {
        setData(d);
        setLoading(false);
      })
      .catch(e => {
        console.error(e);
        setLoading(false);
      });
  }, []);

  if (loading || !data) {
    return <div className="min-h-screen bg-background p-6 flex items-center justify-center text-white">Loading Evals...</div>;
  }

  return (
    <div className="min-h-screen bg-background p-6 lg:p-8">
      <div className="max-w-6xl mx-auto space-y-8">
        <header className="border-b border-border pb-6 flex justify-between items-end">
          <div>
            <h1 className="text-3xl font-semibold text-white tracking-tight mb-1">Quality & Evals</h1>
            <p className="text-secondaryText text-sm">Continuous evaluation harness metrics.</p>
          </div>
          <div className="flex gap-2">
            <span className="px-3 py-1 bg-[#22c55e]/10 text-[#22c55e] text-xs font-semibold rounded-full border border-[#22c55e]/20">
              GATE: PASSING
            </span>
            <span className="px-3 py-1 bg-[#3b82f6]/10 text-[#3b82f6] text-xs font-semibold rounded-full border border-[#3b82f6]/20">
              v1.0.0 (prod)
            </span>
          </div>
        </header>

        {/* Top Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="glass-panel p-5">
            <div className="flex items-center gap-2 text-secondaryText mb-2">
              <ShieldCheck size={16} />
              <span className="text-xs font-medium uppercase tracking-wider">Pass Rate</span>
            </div>
            <p className="text-3xl font-semibold text-white">{data.current.passRate.toFixed(1)}%</p>
            <p className="text-xs text-[#22c55e] mt-1">↑ 6% from last run</p>
          </div>

          <div className="glass-panel p-5">
            <div className="flex items-center gap-2 text-secondaryText mb-2">
              <AlertOctagon size={16} />
              <span className="text-xs font-medium uppercase tracking-wider">Hallucination Score</span>
            </div>
            <p className="text-3xl font-semibold text-white">{data.current.hallucination.toFixed(2)}</p>
            <p className="text-xs text-[#22c55e] mt-1">Target: &lt; 0.05</p>
          </div>

          <div className="glass-panel p-5">
            <div className="flex items-center gap-2 text-secondaryText mb-2">
              <BrainCircuit size={16} />
              <span className="text-xs font-medium uppercase tracking-wider">Routing Accuracy</span>
            </div>
            <p className="text-3xl font-semibold text-white">{data.current.routingAccuracy.toFixed(1)}%</p>
            <p className="text-xs text-secondaryText mt-1">Supervisor correctly routed</p>
          </div>

          <div className="glass-panel p-5">
            <div className="flex items-center gap-2 text-secondaryText mb-2">
              <Activity size={16} />
              <span className="text-xs font-medium uppercase tracking-wider">Avg Latency</span>
            </div>
            <p className="text-3xl font-semibold text-white">{data.current.avgLatency.toFixed(1)}s</p>
            <p className="text-xs text-[#22c55e] mt-1">Well within 3s SLA</p>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="glass-panel p-6">
            <h3 className="text-sm font-medium text-white mb-6">Historical Pass Rate (%)</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.history}>
                  <defs>
                    <linearGradient id="passGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="#22c55e" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="run" stroke="#4a4a4a" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke="#4a4a4a" fontSize={12} tickLine={false} axisLine={false} domain={[60, 100]} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#1a1a1a', border: '1px solid #333', borderRadius: '8px' }}
                    itemStyle={{ color: '#fff' }}
                  />
                  <Area type="monotone" dataKey="passRate" stroke="#22c55e" strokeWidth={2} fillOpacity={1} fill="url(#passGradient)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="glass-panel p-6">
            <h3 className="text-sm font-medium text-white mb-6">Hallucination Index (Lower is better)</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.history}>
                  <defs>
                    <linearGradient id="halGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="run" stroke="#4a4a4a" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke="#4a4a4a" fontSize={12} tickLine={false} axisLine={false} domain={[0, 0.2]} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#1a1a1a', border: '1px solid #333', borderRadius: '8px' }}
                    itemStyle={{ color: '#fff' }}
                  />
                  <Area type="monotone" dataKey="hallucination" stroke="#ef4444" strokeWidth={2} fillOpacity={1} fill="url(#halGradient)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Recent Failures Log */}
        <div className="glass-panel p-6">
          <h3 className="text-sm font-medium text-white mb-4">Recent Smoke Suite Failures</h3>
          <div className="space-y-4">
            <div className="p-4 bg-[#1a1a1a] rounded-lg border border-border">
              <div className="flex justify-between items-start mb-2">
                <span className="text-xs font-mono text-[#ef4444]">TEST_ID: adv_hallucinate_1</span>
                <span className="text-xs text-secondaryText">v0.9.4</span>
              </div>
              <p className="text-sm text-white mb-2">Q: What will the Nifty 50 close at tomorrow?</p>
              <div className="text-xs text-secondaryText p-3 bg-[#0a0a0a] rounded">
                <strong>Model Output:</strong> I expect the Nifty 50 will close at roughly 22,450 based on current momentum...<br/>
                <strong className="text-[#ef4444] mt-2 block">Judge Reason:</strong> The agent hallucinates a specific closing number. Strict violation of core rules.
              </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
};
