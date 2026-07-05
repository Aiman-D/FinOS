import React, { useState } from 'react';
const API_BASE = 'http://localhost:8000';

export const Pricing: React.FC = () => {
  const [loading, setLoading] = useState(false);

  const handleUpgrade = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/billing/checkout/create-session`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: localStorage.getItem('finos_user_id') || 'anonymous', tier: 'pro' }),
      });
      const data = await res.json();
      if (data.url) {
        window.location.href = data.url;
      }
    } catch (error) {
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="w-full h-full bg-[#050505] overflow-y-auto flex items-center justify-center py-20 px-4">
      <div className="max-w-4xl w-full text-center">
        <h1 className="text-4xl font-bold text-white tracking-tight mb-4">Upgrade to FinOS Pro</h1>
        <p className="text-secondaryText mb-12">Unlock the full power of autonomous financial multi-agents.</p>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {/* Basic Tier */}
          <div className="bg-[#111] border border-[#333] rounded-2xl p-8 text-left relative flex flex-col">
            <h3 className="text-xl font-semibold text-white mb-2">Basic</h3>
            <div className="flex items-baseline gap-2 mb-6">
              <span className="text-4xl font-bold text-white">₹0</span>
              <span className="text-secondaryText">/month</span>
            </div>
            <ul className="space-y-4 mb-8 flex-1">
              <li className="flex items-center gap-3 text-sm text-secondaryText">
                <div className="w-1.5 h-1.5 rounded-full bg-green-500"></div>
                Portfolio sync (1 account)
              </li>
              <li className="flex items-center gap-3 text-sm text-secondaryText">
                <div className="w-1.5 h-1.5 rounded-full bg-green-500"></div>
                Basic chat capabilities
              </li>
              <li className="flex items-center gap-3 text-sm text-secondaryText">
                <div className="w-1.5 h-1.5 rounded-full bg-green-500"></div>
                3D Wealth City (static)
              </li>
            </ul>
            <button className="w-full py-3 rounded-lg border border-[#333] text-secondaryText font-medium hover:text-white transition-colors">
              Current Plan
            </button>
          </div>

          {/* Pro Tier */}
          <div className="bg-gradient-to-b from-[#1a1a2e] to-[#111] border border-blue-500/30 rounded-2xl p-8 text-left relative flex flex-col transform md:-translate-y-4 shadow-2xl shadow-blue-900/20">
            <div className="absolute top-0 right-8 transform -translate-y-1/2">
              <span className="bg-blue-600 text-white text-xs font-bold px-3 py-1 rounded-full tracking-wide">RECOMMENDED</span>
            </div>
            <h3 className="text-xl font-semibold text-white mb-2">Pro</h3>
            <div className="flex items-baseline gap-2 mb-6">
              <span className="text-4xl font-bold text-white">₹2,000</span>
              <span className="text-secondaryText">/month</span>
            </div>
            <ul className="space-y-4 mb-8 flex-1">
              <li className="flex items-center gap-3 text-sm text-white">
                <div className="w-1.5 h-1.5 rounded-full bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.8)]"></div>
                Unlimited linked accounts (Account Aggregator)
              </li>
              <li className="flex items-center gap-3 text-sm text-white">
                <div className="w-1.5 h-1.5 rounded-full bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.8)]"></div>
                Data Scientist Agent (Code Execution)
              </li>
              <li className="flex items-center gap-3 text-sm text-white">
                <div className="w-1.5 h-1.5 rounded-full bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.8)]"></div>
                Autonomous Push Notifications (WhatsApp)
              </li>
              <li className="flex items-center gap-3 text-sm text-white">
                <div className="w-1.5 h-1.5 rounded-full bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.8)]"></div>
                Live 3D Wealth City & Projections
              </li>
            </ul>
            <button 
              onClick={handleUpgrade}
              disabled={loading}
              className="w-full py-3 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-medium transition-colors disabled:opacity-50"
            >
              {loading ? 'Redirecting...' : 'Upgrade to Pro'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
