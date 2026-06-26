import React from 'react';

export const Login: React.FC = () => {
  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <div className="glass-panel p-8 w-full max-w-md mx-4">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-semibold tracking-tight text-white mb-2">FinOS</h1>
          <p className="text-secondaryText text-sm">Your autonomous financial co-pilot</p>
        </div>
        <form className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-secondaryText mb-1">User ID</label>
            <input type="text" className="input-field" placeholder="Enter your ID" />
          </div>
          <div>
            <label className="block text-sm font-medium text-secondaryText mb-1">Password</label>
            <input type="password" className="input-field" placeholder="••••••••" />
          </div>
          <button type="button" className="btn-primary w-full mt-6">
            Sign In
          </button>
        </form>
      </div>
    </div>
  );
};
