import React from 'react';
import { motion } from 'framer-motion';
import { Activity, CreditCard, Target, PieChart, Wallet } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { useWeb3 } from '../hooks/useWeb3';

const data = [
  { name: 'Jan', value: 3800000 },
  { name: 'Feb', value: 3950000 },
  { name: 'Mar', value: 3900000 },
  { name: 'Apr', value: 4100000 },
  { name: 'May', value: 4150000 },
  { name: 'Jun', value: 4250000 },
];

const MetricCard = ({ title, value, subtitle, icon: Icon }: any) => (
  <motion.div 
    initial={{ opacity: 0, y: 10 }}
    animate={{ opacity: 1, y: 0 }}
    className="glass-panel p-6 flex flex-col justify-between hover:border-[#444] transition-colors"
  >
    <div className="flex justify-between items-start mb-4">
      <h3 className="text-sm font-medium text-secondaryText">{title}</h3>
      <Icon className="w-4 h-4 text-secondaryText" />
    </div>
    <div>
      <div className="text-2xl font-semibold text-white tracking-tight">{value}</div>
      <p className="text-xs text-secondaryText mt-1">{subtitle}</p>
    </div>
  </motion.div>
);

export const Dashboard: React.FC = () => {
  const { address, balance, isConnecting, connectWallet, disconnectWallet } = useWeb3();

  return (
    <div className="min-h-screen bg-background p-6 lg:p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        <header className="flex justify-between items-end border-b border-border pb-6">
          <div>
            <h1 className="text-3xl font-semibold text-white tracking-tight mb-1">Overview</h1>
            <p className="text-secondaryText text-sm">Your autonomous financial summary.</p>
          </div>
          <div className="flex gap-4">
            <button
              onClick={() => window.location.href = '/console'}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-sm text-white font-medium rounded-lg flex items-center gap-2 transition-colors"
            >
              Launch Console
            </button>
            {address ? (
              <button 
                onClick={disconnectWallet}
                className="px-4 py-2 bg-[#1a1a1a] hover:bg-[#222] border border-[#333] text-sm text-white rounded-lg flex items-center gap-2 transition-colors"
              >
                <div className="w-2 h-2 rounded-full bg-green-500"></div>
                {address.substring(0, 6)}...{address.substring(38)}
              </button>
            ) : (
              <button 
                onClick={connectWallet}
                disabled={isConnecting}
                className="px-4 py-2 bg-white hover:bg-gray-200 text-sm text-black font-medium rounded-lg flex items-center gap-2 transition-colors"
              >
                <Wallet className="w-4 h-4" />
                {isConnecting ? 'Connecting...' : 'Connect Wallet'}
              </button>
            )}
          </div>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <MetricCard title="Net Worth" value="₹42,50,000" subtitle="+2.4% this month" icon={Activity} />
          <MetricCard title="Portfolio XIRR" value="14.2%" subtitle="Outperforming Nifty by 1.7%" icon={PieChart} />
          <MetricCard title="Debt Outstanding" value="₹12,40,000" subtitle="Next EMI in 4 days" icon={CreditCard} />
          {balance !== null ? (
            <MetricCard title="Crypto Assets" value={`${balance} ETH`} subtitle="Fetched on-chain" icon={Wallet} />
          ) : (
            <MetricCard title="Goals on Track" value="3 / 4" subtitle="Retirement fund behind by ₹15k" icon={Target} />
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 glass-panel p-6 min-h-[400px]">
            <h3 className="text-sm font-medium text-white mb-6">Net Worth Growth</h3>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data} margin={{ top: 10, right: 0, left: 0, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ffffff" stopOpacity={0.15}/>
                      <stop offset="95%" stopColor="#ffffff" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#1f1f1f" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#888', fontSize: 12 }} dy={10} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fill: '#888', fontSize: 12 }} dx={-10} tickFormatter={(value) => `₹${value / 100000}L`} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#121212', border: '1px solid #2a2a2a', borderRadius: '8px' }}
                    itemStyle={{ color: '#fff' }}
                    labelStyle={{ color: '#888', marginBottom: '4px' }}
                  />
                  <Area type="monotone" dataKey="value" stroke="#ffffff" strokeWidth={2} fillOpacity={1} fill="url(#colorValue)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="glass-panel p-6">
            <h3 className="text-sm font-medium text-white mb-6">Agent Activity</h3>
            <div className="space-y-6">
              <div className="border-l border-[#444] pl-4 py-1 relative">
                <div className="absolute w-2 h-2 rounded-full bg-white -left-[4.5px] top-2"></div>
                <p className="text-sm text-white font-medium">Tax Agent</p>
                <p className="text-xs text-secondaryText mt-1 leading-relaxed">Identified ₹45k ELSS gap to save tax under 80C.</p>
              </div>
              <div className="border-l border-[#444] pl-4 py-1 relative">
                <div className="absolute w-2 h-2 rounded-full bg-[#555] -left-[4.5px] top-2"></div>
                <p className="text-sm text-white font-medium">Spend Agent</p>
                <p className="text-xs text-secondaryText mt-1 leading-relaxed">Flagged unusual Zomato charge of ₹12,400.</p>
              </div>
              <div className="border-l border-[#444] pl-4 py-1 relative">
                <div className="absolute w-2 h-2 rounded-full bg-[#555] -left-[4.5px] top-2"></div>
                <p className="text-sm text-white font-medium">Portfolio Agent</p>
                <p className="text-xs text-secondaryText mt-1 leading-relaxed">Equity drift detected (+4%). Suggested rebalance.</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
