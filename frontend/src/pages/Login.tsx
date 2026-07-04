import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Fingerprint, ShieldAlert, ArrowRight } from 'lucide-react';
import { motion } from 'framer-motion';
import { ThreeBackground } from '../components/ThreeBackground';

export const Login: React.FC = () => {
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isAuthenticating, setIsAuthenticating] = useState(false);
  const [anomalyLocked, setAnomalyLocked] = useState(false);

  const handleStandardLogin = (e: React.FormEvent) => {
    e.preventDefault();
    // Simulate login
    setIsAuthenticating(true);
    setTimeout(() => {
      // Mock session locking feature
      if (email.includes('lock')) {
        setAnomalyLocked(true);
        setIsAuthenticating(false);
      } else {
        localStorage.setItem('finos_token', 'mock_jwt_token_123');
        navigate('/dashboard');
      }
    }, 1000);
  };

  const handlePasskeyLogin = async () => {
    setIsAuthenticating(true);
    // Mock WebAuthn flow
    try {
      // In a real app this would call navigator.credentials.get()
      await new Promise((resolve) => setTimeout(resolve, 1500));
      localStorage.setItem('finos_token', 'mock_jwt_token_passkey');
      navigate('/dashboard');
    } catch (e) {
      console.error(e);
      setIsAuthenticating(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#050505] flex items-center justify-center p-4 relative overflow-hidden">
      {/* 3D Background */}
      <ThreeBackground />
      
      {/* Background glow */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-[#3b82f6] blur-[150px] rounded-full opacity-5 pointer-events-none" />

      <motion.div 
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.4 }}
        className="w-full max-w-md bg-[#0a0a0a] border border-white/10 rounded-2xl p-8 shadow-2xl relative z-10"
      >
        <div className="flex items-center gap-2 justify-center mb-8">
          <div className="w-10 h-10 rounded-full bg-white flex items-center justify-center">
            <span className="text-black font-bold text-xl leading-none mt-[1px]">F</span>
          </div>
          <span className="font-bold text-2xl text-white tracking-tight">FinOS</span>
        </div>

        {anomalyLocked && (
          <div className="mb-6 p-4 bg-[#ef4444]/10 border border-[#ef4444]/20 rounded-lg flex items-start gap-3">
            <ShieldAlert className="w-5 h-5 text-[#ef4444] shrink-0 mt-0.5" />
            <div>
              <h4 className="text-sm font-semibold text-[#ef4444]">Session Locked</h4>
              <p className="text-xs text-[#ef4444]/80 mt-1">
                Anomaly detected: Login attempt from unauthorized IP zone. Identity verification required.
              </p>
            </div>
          </div>
        )}

        <form onSubmit={handleStandardLogin} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-secondaryText mb-1">Email Address</label>
            <input 
              type="email" 
              className="w-full bg-[#111] border border-white/10 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-[#3b82f6] transition-colors"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-secondaryText mb-1">Password</label>
            <input 
              type="password" 
              className="w-full bg-[#111] border border-white/10 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-[#3b82f6] transition-colors"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>

          <button 
            type="submit"
            disabled={isAuthenticating}
            className="w-full bg-white text-black font-semibold rounded-lg px-4 py-3 text-sm hover:bg-neutral-200 transition-colors flex justify-center items-center gap-2"
          >
            {isAuthenticating ? 'Authenticating...' : 'Sign In'}
            {!isAuthenticating && <ArrowRight className="w-4 h-4" />}
          </button>
        </form>

        <div className="mt-8 relative flex items-center justify-center">
          <div className="absolute inset-0 flex items-center">
            <div className="w-full border-t border-white/10"></div>
          </div>
          <span className="relative bg-[#0a0a0a] px-4 text-xs text-secondaryText uppercase tracking-widest font-medium">Or</span>
        </div>

        <div className="mt-8">
          <button 
            onClick={handlePasskeyLogin}
            disabled={isAuthenticating}
            className="w-full bg-[#111] border border-white/10 text-white font-medium rounded-lg px-4 py-4 text-sm hover:bg-[#1a1a1a] transition-all flex flex-col items-center justify-center gap-2 group"
          >
            <Fingerprint className="w-8 h-8 text-secondaryText group-hover:text-white transition-colors" />
            <span>Sign in with Passkey</span>
            <span className="text-[10px] text-secondaryText block">FaceID / TouchID (Zero-Trust)</span>
          </button>
        </div>
        
        <p className="mt-6 text-center text-xs text-secondaryText">
          End-to-End Encrypted. FinOS never stores raw passwords.
        </p>
      </motion.div>
    </div>
  );
};
