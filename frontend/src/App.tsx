import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Login } from './pages/Login';
import { Dashboard } from './pages/Dashboard';
import { Companion } from './pages/Companion';
import { Preferences } from './pages/Preferences';
import { Evals } from './pages/Evals';

import { ToastContainer } from './components/Toast';

import { SystemCopilot } from './components/SystemCopilot';

// A simple layout wrapper for authenticated routes
const AppLayout = ({ children }: { children: React.ReactNode }) => {
  return (
    <div className="min-h-screen bg-background text-primaryText flex font-sans">
      <ToastContainer />
      <SystemCopilot />
      {/* Sidebar navigation could go here */}
      <nav className="w-16 md:w-64 border-r border-border flex flex-col bg-[#0a0a0a]">
        <div className="h-16 border-b border-border flex items-center justify-center md:justify-start md:px-6">
          <span className="font-bold text-white tracking-tight hidden md:block">FinOS</span>
          <span className="font-bold text-white tracking-tight md:hidden">F</span>
        </div>
        <div className="flex-1 py-6 flex flex-col gap-2 px-3">
          <a href="/dashboard" className="p-3 text-sm font-medium text-secondaryText hover:text-white hover:bg-[#1a1a1a] rounded-lg transition-colors flex items-center gap-3">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" /></svg>
            <span className="hidden md:block">Dashboard</span>
          </a>
          <a href="/chat" className="p-3 text-sm font-medium text-secondaryText hover:text-white hover:bg-[#1a1a1a] rounded-lg transition-colors flex items-center gap-3">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" /></svg>
            <span className="hidden md:block">Co-pilot</span>
          </a>
          <a href="/evals" className="p-3 text-sm font-medium text-secondaryText hover:text-white hover:bg-[#1a1a1a] rounded-lg transition-colors flex items-center gap-3">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
            <span className="hidden md:block">Quality Gate</span>
          </a>
          <a href="/console" className="p-3 text-sm font-medium text-secondaryText hover:text-white hover:bg-[#1a1a1a] rounded-lg transition-colors flex items-center gap-3">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 9l3 3-3 3m5 0h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>
            <span className="hidden md:block">Agent Console</span>
          </a>
          <a href="/preferences" className="p-3 text-sm font-medium text-secondaryText hover:text-white hover:bg-[#1a1a1a] rounded-lg transition-colors flex items-center gap-3">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /></svg>
            <span className="hidden md:block">Alerts</span>
          </a>
          <a href="/wealth" className="p-3 text-sm font-medium text-secondaryText hover:text-white hover:bg-[#1a1a1a] rounded-lg transition-colors flex items-center gap-3">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 002-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" /></svg>
            <span className="hidden md:block">Wealth City</span>
          </a>
          <a href="/pricing" className="p-3 text-sm font-medium text-secondaryText hover:text-white hover:bg-[#1a1a1a] rounded-lg transition-colors flex items-center gap-3">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" /></svg>
            <span className="hidden md:block">Billing</span>
          </a>
        </div>
      </nav>
      <main className="flex-1 overflow-hidden relative">
        {children}
      </main>
    </div>
  );
};

import { Landing } from './pages/Landing';
import { AgentConsole } from './pages/AgentConsole';
import { WealthCity } from './pages/WealthCity';
import { Pricing } from './pages/Pricing';

export default function App() {
  return (
    <Router>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/dashboard" element={<AppLayout><Dashboard /></AppLayout>} />
        <Route path="/chat" element={<AppLayout><Companion /></AppLayout>} />
        <Route path="/console" element={<AppLayout><AgentConsole /></AppLayout>} />
        <Route path="/preferences" element={<AppLayout><Preferences /></AppLayout>} />
        <Route path="/evals" element={<AppLayout><Evals /></AppLayout>} />
        <Route path="/wealth" element={<AppLayout><WealthCity /></AppLayout>} />
        <Route path="/pricing" element={<AppLayout><Pricing /></AppLayout>} />
        <Route path="/" element={<Landing />} />
      </Routes>
    </Router>
  );
}
