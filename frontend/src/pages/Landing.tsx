import React from 'react';
import { motion } from 'framer-motion';
import { API_BASE } from '../config';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, ShieldCheck, Zap, BarChart3 } from 'lucide-react';
import { ThreeBackground } from '../components/ThreeBackground';

export const Landing: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="relative min-h-screen bg-[#050505] overflow-hidden text-white selection:bg-white/20">

      {/* 3D Background */}
      <ThreeBackground />

      {/* Subtle glowing gradients */}
      <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-[#3b82f6] blur-[120px] rounded-full opacity-10 pointer-events-none" />
      <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] bg-[#8b5cf6] blur-[120px] rounded-full opacity-10 pointer-events-none" />

      {/* Navbar */}
      <nav className="relative z-10 flex items-center justify-between px-8 py-6 max-w-7xl mx-auto">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-full bg-white flex items-center justify-center">
            <span className="text-black font-bold text-lg leading-none mt-[1px]">F</span>
          </div>
          <span className="font-bold text-xl tracking-tight">FinOS</span>
        </div>
        <div className="hidden md:flex items-center gap-8 text-sm font-medium text-secondaryText">
          <a href="#features" className="hover:text-white transition-colors">Features</a>
          <a href="#security" className="hover:text-white transition-colors">Security</a>
          <a href="#agents" className="hover:text-white transition-colors">Agents</a>
        </div>
        <button
          onClick={() => navigate('/login')}
          className="px-5 py-2 text-sm font-medium bg-white/10 hover:bg-white/20 border border-white/10 rounded-full transition-all backdrop-blur-md"
        >
          Sign In
        </button>
      </nav>

      {/* Hero Section */}
      <main className="relative z-10 flex flex-col items-center justify-center min-h-[80vh] px-4 text-center max-w-5xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, ease: "easeOut" }}
          className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/5 border border-white/10 backdrop-blur-md mb-8"
        >
          <span className="w-2 h-2 rounded-full bg-[#22c55e] animate-pulse" />
          <span className="text-xs font-medium text-secondaryText uppercase tracking-widest">FinOS V2 is Live</span>
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.1, ease: "easeOut" }}
          className="text-5xl md:text-7xl lg:text-8xl font-semibold tracking-tighter leading-[1.1] mb-6"
        >
          Wealth on <br className="hidden md:block"/>
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-white via-white to-white/40">Autopilot.</span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.2, ease: "easeOut" }}
          className="text-lg md:text-xl text-secondaryText max-w-2xl mb-10 leading-relaxed font-light"
        >
          The autonomous financial companion that monitors your accounts 24/7, detects anomalies,
          and executes strategy across a network of 10 specialized AI agents.
        </motion.p>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.3, ease: "easeOut" }}
          className="flex flex-col sm:flex-row gap-4 w-full sm:w-auto max-w-md mx-auto relative"
        >
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              const form = e.target as HTMLFormElement;
              const email = (form.elements.namedItem('email') as HTMLInputElement).value;
              try {
                const res = await fetch(`${API_BASE}/waitlist/join`, {
                  method: 'POST',
                  headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify({ email })
                });
                if (res.ok) {
                  alert("You're on the list! We'll be in touch.");
                  form.reset();
                }
              } catch (err) {
                console.error(err);
                alert("Failed to join waitlist.");
              }
            }}
            className="w-full flex flex-col sm:flex-row gap-2"
          >
            <input
              type="email"
              name="email"
              required
              placeholder="Enter your email address"
              className="flex-1 px-6 py-4 bg-[#111] border border-white/10 rounded-full text-white placeholder-white/40 focus:outline-none focus:border-white/30 text-sm"
            />
            <button
              type="submit"
              className="px-8 py-4 bg-white text-black font-semibold rounded-full hover:bg-neutral-200 transition-all flex items-center justify-center gap-2 text-sm whitespace-nowrap"
            >
              Join Waitlist
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        </motion.div>
      </main>

      {/* Value Props */}
      <section className="relative z-10 bg-black/50 backdrop-blur-xl border-t border-white/5 py-20 px-8">
        <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-3 gap-12">
          <div>
            <div className="w-12 h-12 bg-white/5 rounded-2xl flex items-center justify-center border border-white/10 mb-6">
              <Zap className="w-6 h-6 text-white" />
            </div>
            <h3 className="text-lg font-medium text-white mb-3">10 Specialized Agents</h3>
            <p className="text-sm text-secondaryText leading-relaxed">
              From calculating tax harvesting to analyzing term life insurance gaps, a network of
              isolated expert AIs running continuously over your data.
            </p>
          </div>
          <div>
            <div className="w-12 h-12 bg-white/5 rounded-2xl flex items-center justify-center border border-white/10 mb-6">
              <BarChart3 className="w-6 h-6 text-white" />
            </div>
            <h3 className="text-lg font-medium text-white mb-3">Autopilot Execution</h3>
            <p className="text-sm text-secondaryText leading-relaxed">
              Toggle level 2 autonomy. The Supervisor calculates mathematical yield maximums across
              competing tradeoffs and alerts you after executing the strategy.
            </p>
          </div>
          <div>
            <div className="w-12 h-12 bg-white/5 rounded-2xl flex items-center justify-center border border-white/10 mb-6">
              <ShieldCheck className="w-6 h-6 text-white" />
            </div>
            <h3 className="text-lg font-medium text-white mb-3">Zero-Trust Passkeys</h3>
            <p className="text-sm text-secondaryText leading-relaxed">
              Enterprise-grade security. Log in instantly with FaceID/TouchID WebAuthn, backed by
              client-side anomaly locking.
            </p>
          </div>
        </div>
      </section>

    </div>
  );
};
