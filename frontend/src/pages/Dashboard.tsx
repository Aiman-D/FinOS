import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Activity, TrendingUp, PieChart, Database, ArrowRight } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { API_BASE } from '../config';

interface Holding {
  id: number;
  ticker: string;
  exchange: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  unrealised_pnl: number;
}

const MetricCard = ({ title, value, subtitle, icon: Icon, loading }: any) => (
  <motion.div
    initial={{ opacity: 0, y: 10 }}
    animate={{ opacity: 1, y: 0 }}
    className="bg-white/[0.02] border border-white/5 rounded-2xl p-6 flex flex-col justify-between hover:bg-white/[0.04] hover:border-white/10 transition-all duration-300 relative overflow-hidden"
  >
    <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500/5 blur-[50px] rounded-full pointer-events-none" />
    <div className="flex justify-between items-start mb-4">
      <h3 className="text-sm font-medium text-secondaryText">{title}</h3>
      <Icon className="w-4 h-4 text-secondaryText" />
    </div>
    <div>
      <div className="text-2xl font-semibold text-white tracking-tight">
        {loading ? <span className="text-secondaryText text-lg">Loading...</span> : value}
      </div>
      <p className="text-xs text-secondaryText mt-1">{subtitle}</p>
    </div>
  </motion.div>
);

export const Dashboard: React.FC = () => {
  const [holdings, setHoldings] = useState<Holding[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchHoldings = async () => {
      try {
        const token = localStorage.getItem('token');
        const res = await fetch(`${API_BASE}/data/holdings`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) {
          setHoldings(await res.json());
        }
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchHoldings();
  }, []);

  const totalInvested = holdings.reduce((sum, h) => sum + h.quantity * h.avg_cost, 0);
  const holdingCount = holdings.length;
  const topHolding = holdings.length > 0
    ? holdings.reduce((a, b) => (a.quantity * a.avg_cost > b.quantity * b.avg_cost ? a : b))
    : null;

  const formatCurrency = (val: number) => {
    if (val >= 10000000) return `₹${(val / 10000000).toFixed(2)} Cr`;
    if (val >= 100000) return `₹${(val / 100000).toFixed(2)} L`;
    return `₹${val.toLocaleString('en-IN')}`;
  };

  // Build chart data from holdings (investment per holding)
  const chartData = holdings
    .sort((a, b) => (b.quantity * b.avg_cost) - (a.quantity * a.avg_cost))
    .slice(0, 8)
    .map(h => ({
      name: h.ticker,
      value: Math.round(h.quantity * h.avg_cost),
    }));

  const hasData = holdings.length > 0;

  return (
    <div className="min-h-screen bg-background p-6 lg:p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        <header className="flex flex-col md:flex-row justify-between items-start md:items-end border-b border-white/5 pb-8 relative">
          <div className="absolute -top-20 -left-20 w-64 h-64 bg-blue-600/10 blur-[100px] rounded-full pointer-events-none" />
          <div className="relative z-10">
            <h1 className="text-4xl font-semibold text-white tracking-tight mb-2">Overview</h1>
            <p className="text-gray-400 text-sm font-light">Your financial summary powered by FinOS Intelligence.</p>
          </div>
          <div className="flex gap-4 mt-6 md:mt-0 relative z-10">
            <button
              onClick={() => window.location.href = '/console'}
              className="px-6 py-2.5 bg-white text-black hover:bg-gray-200 text-sm font-semibold rounded-full flex items-center gap-2 transition-all shadow-[0_0_20px_rgba(255,255,255,0.1)]"
            >
              Launch Agent Console
            </button>
          </div>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <MetricCard
            title="Total Invested"
            value={hasData ? formatCurrency(totalInvested) : '—'}
            subtitle={hasData ? `Across ${holdingCount} holdings` : 'Add holdings in My Data'}
            icon={Activity}
            loading={loading}
          />
          <MetricCard
            title="Holdings Count"
            value={hasData ? holdingCount : '0'}
            subtitle={hasData ? 'Tracked assets' : 'No assets yet'}
            icon={PieChart}
            loading={loading}
          />
          <MetricCard
            title="Largest Position"
            value={topHolding ? topHolding.ticker : '—'}
            subtitle={topHolding ? `${formatCurrency(topHolding.quantity * topHolding.avg_cost)} invested` : 'Add your first holding'}
            icon={TrendingUp}
            loading={loading}
          />
          <MetricCard
            title="Data Source"
            value="My Data"
            subtitle="Manually entered holdings"
            icon={Database}
            loading={false}
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-white/[0.02] border border-white/5 rounded-2xl p-6 min-h-[400px] relative overflow-hidden">
            <div className="absolute -bottom-20 -right-20 w-64 h-64 bg-purple-600/10 blur-[100px] rounded-full pointer-events-none" />
            <h3 className="text-sm font-medium text-white mb-6">Investment by Holding</h3>
            {hasData ? (
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData} margin={{ top: 10, right: 0, left: 0, bottom: 0 }}>
                    <defs>
                      <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.25}/>
                        <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#1f1f1f" />
                    <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#888', fontSize: 12 }} dy={10} />
                    <YAxis axisLine={false} tickLine={false} tick={{ fill: '#888', fontSize: 12 }} dx={-10} tickFormatter={(value) => formatCurrency(value)} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#121212', border: '1px solid #2a2a2a', borderRadius: '8px' }}
                      itemStyle={{ color: '#fff' }}
                      labelStyle={{ color: '#888', marginBottom: '4px' }}
                      formatter={(value: any) => [formatCurrency(value as number), 'Invested']}
                    />
                    <Area type="monotone" dataKey="value" stroke="#3b82f6" strokeWidth={2} fillOpacity={1} fill="url(#colorValue)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="h-72 flex flex-col items-center justify-center text-secondaryText">
                <Database className="w-10 h-10 mb-4 opacity-30" />
                <p className="text-sm">No holdings data yet.</p>
                <a href="/data" className="text-blue-500 text-sm mt-2 hover:underline flex items-center gap-1">
                  Go to My Data <ArrowRight className="w-3 h-3" />
                </a>
              </div>
            )}
          </div>
          <div className="bg-white/[0.02] border border-white/5 rounded-2xl p-6 relative overflow-hidden">
            <div className="absolute top-10 -right-10 w-40 h-40 bg-green-500/10 blur-[80px] rounded-full pointer-events-none" />
            <h3 className="text-sm font-medium text-white mb-6">Your Holdings</h3>
            {hasData ? (
              <div className="space-y-4">
                {holdings.slice(0, 5).map((h) => (
                  <div key={h.id} className="border-l-2 border-blue-500/40 pl-4 py-1">
                    <p className="text-sm text-white font-medium">{h.ticker}</p>
                    <p className="text-xs text-secondaryText mt-1">
                      {h.quantity} shares · Avg ₹{h.avg_cost.toLocaleString('en-IN')}
                    </p>
                  </div>
                ))}
                {holdings.length > 5 && (
                  <a href="/data" className="text-xs text-blue-500 hover:underline">
                    + {holdings.length - 5} more →
                  </a>
                )}
              </div>
            ) : (
              <div className="space-y-6 text-center py-8">
                <p className="text-sm text-secondaryText">No holdings to show.</p>
                <a href="/data" className="text-blue-500 text-sm hover:underline flex items-center justify-center gap-1">
                  Add Holdings <ArrowRight className="w-3 h-3" />
                </a>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
