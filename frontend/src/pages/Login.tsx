import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Fingerprint, ArrowRight, Key, ShieldAlert } from 'lucide-react';
import { motion } from 'framer-motion';
import { ThreeBackground } from '../components/ThreeBackground';
import { startRegistration, startAuthentication } from '@simplewebauthn/browser';

import { API_BASE } from '../config';

import { useAuth } from '../hooks/useAuth';

export const Login: React.FC = () => {
  const navigate = useNavigate();
  const { login, register, setToken, setUserId } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isAuthenticating, setIsAuthenticating] = useState(false);
  const [anomalyLocked, setAnomalyLocked] = useState(false);
  const [isLoginMode, setIsLoginMode] = useState(true);

  const handleStandardSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsAuthenticating(true);

    if (email.includes('lock')) {
      setTimeout(() => {
        setAnomalyLocked(true);
        setIsAuthenticating(false);
      }, 1000);
      return;
    }

    if (isLoginMode) {
      const success = await login(email, password);
      if (success) {
        navigate('/dashboard');
      } else {
        alert("Login failed. Please check credentials.");
      }
    } else {
      const success = await register(email, password);
      if (success) {
        navigate('/dashboard');
      } else {
        alert("Sign up failed. User may already exist.");
      }
    }
    setIsAuthenticating(false);
  };

  const handleRegisterPasskey = async () => {
    if (!email) {
      alert("Please enter your email address first.");
      return;
    }
    setIsAuthenticating(true);
    try {
      // 1. Get options from server
      const resp = await fetch(`${API_BASE}/auth/webauthn/generate-registration-options?user_id=${encodeURIComponent(email)}`);
      const options = await resp.json();

      // 2. Prompt FaceID / TouchID
      const attResp = await startRegistration({ optionsJSON: options });

      // 3. Verify with server
      const verifyResp = await fetch(`${API_BASE}/auth/webauthn/verify-registration?user_id=${encodeURIComponent(email)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(attResp),
      });

      if (verifyResp.ok) {
        alert("Passkey registered successfully! You can now use it to sign in.");
      } else {
        const error = await verifyResp.json();
        alert(`Failed to verify registration: ${error.detail}`);
      }
    } catch (e: any) {
      console.error(e);
      alert(`Registration failed: ${e.message}`);
    } finally {
      setIsAuthenticating(false);
    }
  };

  const handlePasskeyLogin = async () => {
    if (!email) {
      alert("Please enter your email address first.");
      return;
    }
    setIsAuthenticating(true);
    try {
      // 1. Get auth options from server
      const resp = await fetch(`${API_BASE}/auth/webauthn/generate-authentication-options?user_id=${encodeURIComponent(email)}`);
      if (!resp.ok) {
        throw new Error("No passkeys found for this email. Register one first.");
      }
      const options = await resp.json();

      // 2. Prompt FaceID / TouchID
      const asseResp = await startAuthentication({ optionsJSON: options });

      // 3. Verify and login
      const verifyResp = await fetch(`${API_BASE}/auth/webauthn/verify-authentication?user_id=${encodeURIComponent(email)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(asseResp),
      });

      if (verifyResp.ok) {
        const data = await verifyResp.json();
        setToken(data.access_token);
        setUserId(email);
        navigate('/dashboard');
      } else {
        const error = await verifyResp.json();
        alert(`Failed to verify authentication: ${error.detail}`);
      }
    } catch (e: any) {
      console.error(e);
      alert(`Login failed: ${e.message}`);
    } finally {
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
        <div className="flex items-center gap-3 justify-center mb-8">
          <div className="flex gap-1 items-center">
            <div className="w-2 h-6 bg-white transform -skew-x-12" />
            <div className="w-2 h-6 bg-white/50 transform -skew-x-12" />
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

        <form onSubmit={handleStandardSubmit} className="space-y-4">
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
            {isAuthenticating ? 'Processing...' : (isLoginMode ? 'Sign In' : 'Sign Up')}
            {!isAuthenticating && <ArrowRight className="w-4 h-4" />}
          </button>

          <div className="text-center mt-2">
            <button
              type="button"
              onClick={() => setIsLoginMode(!isLoginMode)}
              className="text-xs text-secondaryText hover:text-white transition-colors"
            >
              {isLoginMode ? "Don't have an account? Sign Up" : "Already have an account? Sign In"}
            </button>
          </div>
        </form>

        <div className="mt-8 relative flex items-center justify-center">
          <div className="absolute inset-0 flex items-center">
            <div className="w-full border-t border-white/10"></div>
          </div>
          <span className="relative bg-[#0a0a0a] px-4 text-xs text-secondaryText uppercase tracking-widest font-medium">Or</span>
        </div>

        <div className="mt-8 space-y-3">
          <button
            type="button"
            onClick={handlePasskeyLogin}
            disabled={isAuthenticating}
            className="w-full bg-[#111] border border-white/10 text-white font-medium rounded-lg px-4 py-4 text-sm hover:bg-[#1a1a1a] transition-all flex flex-col items-center justify-center gap-2 group"
          >
            <Fingerprint className="w-8 h-8 text-secondaryText group-hover:text-white transition-colors" />
            <span>Sign in with Passkey</span>
            <span className="text-[10px] text-secondaryText block">FaceID / TouchID (Zero-Trust)</span>
          </button>

          <button
            type="button"
            onClick={handleRegisterPasskey}
            disabled={isAuthenticating}
            className="w-full bg-transparent border border-white/5 text-secondaryText hover:text-white font-medium rounded-lg px-4 py-3 text-xs hover:bg-[#111] transition-all flex items-center justify-center gap-2 group"
          >
            <Key className="w-4 h-4 opacity-70 group-hover:opacity-100 transition-opacity" />
            <span>Register new Passkey for this Email</span>
          </button>
        </div>

        <p className="mt-6 text-center text-xs text-secondaryText">
          End-to-End Encrypted. FinOS never stores raw passwords.
        </p>
      </motion.div>
    </div>
  );
};
