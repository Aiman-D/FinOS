import React, { useRef } from 'react';
import { motion, useScroll, useTransform } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, ShieldCheck, Zap, Brain, LineChart, Lock } from 'lucide-react';
import { DisclaimerBanner } from '../components/DisclaimerBanner';


export const Landing: React.FC = () => {
  const navigate = useNavigate();
  const containerRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({ target: containerRef });

  // Cinematic scroll y-offsets and opacities
  const yHero = useTransform(scrollYProgress, [0, 0.2], [0, -100]);
  const opacityHero = useTransform(scrollYProgress, [0, 0.2], [1, 0]);

  const yFeatures = useTransform(scrollYProgress, [0.05, 0.2, 0.35, 0.45], [100, 0, 0, -100]);
  const opacityFeatures = useTransform(scrollYProgress, [0.05, 0.2, 0.35, 0.45], [0, 1, 1, 0]);

  const yAgents = useTransform(scrollYProgress, [0.3, 0.45, 0.6, 0.7], [100, 0, 0, -100]);
  const opacityAgents = useTransform(scrollYProgress, [0.3, 0.45, 0.6, 0.7], [0, 1, 1, 0]);

  const yMethodology = useTransform(scrollYProgress, [0.55, 0.65, 0.8, 0.9], [100, 0, 0, -100]);
  const opacityMethodology = useTransform(scrollYProgress, [0.55, 0.65, 0.8, 0.9], [0, 1, 1, 0]);

  const ySecurity = useTransform(scrollYProgress, [0.8, 0.9, 1], [100, 0, 0]);
  const opacitySecurity = useTransform(scrollYProgress, [0.8, 0.9, 1], [0, 1, 1]);

  return (
    <div ref={containerRef} className="relative min-h-screen bg-[#050505] overflow-x-hidden text-white selection:bg-white/20">

      {/* Top Disclaimer & Navbar */}
      <header className="fixed top-0 left-0 right-0 z-50">
        <DisclaimerBanner />
        <nav className="flex items-center justify-between px-8 py-5 max-w-7xl mx-auto backdrop-blur-md border-b border-white/5 bg-black/40">
          <div className="flex items-center gap-3">
            <div className="flex gap-1 items-center">
              <div className="w-2 h-6 bg-white transform -skew-x-12" />
              <div className="w-2 h-6 bg-white/50 transform -skew-x-12" />
            </div>
            <span className="font-bold text-xl tracking-tight">FinOS</span>
          </div>
          <div className="hidden md:flex items-center gap-8 text-sm font-medium text-gray-300">
            <a href="#features" className="hover:text-white transition-colors">Features</a>
            <a href="#agents" className="hover:text-white transition-colors">Agents</a>
            <a href="#methodology" className="hover:text-white transition-colors">Methodology</a>
            <a href="#security" className="hover:text-white transition-colors">Security</a>
          </div>
          <button
            onClick={() => navigate('/login')}
            className="px-6 py-2.5 text-sm font-medium bg-white text-black hover:bg-gray-200 rounded-full transition-all"
          >
            Access
          </button>
        </nav>
      </header>

      {/* Hero Section */}
      <motion.main
        style={{ y: yHero, opacity: opacityHero }}
        className="relative z-10 flex flex-col items-center justify-center min-h-screen px-4 text-center max-w-5xl mx-auto pt-20"
      >

        <motion.h1
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.1, ease: "easeOut" }}
          className="text-6xl md:text-8xl lg:text-[7rem] font-bold tracking-tighter leading-[1.05] mb-8"
        >
          Wealth on <br className="hidden md:block"/>
          <span className="text-white">
            Autopilot.
          </span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.2, ease: "easeOut" }}
          className="text-xl md:text-2xl text-gray-400 max-w-3xl mb-12 leading-relaxed font-light"
        >
          The autonomous financial operating system. 8 specialized AI agents working continuously to optimize your portfolio, minimize taxes, and secure your future.
        </motion.p>

        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.3, ease: "easeOut" }}
          className="flex flex-col sm:flex-row gap-6 w-full sm:w-auto max-w-md mx-auto"
        >
          <button
            onClick={() => navigate('/login')}
            className="group px-8 py-4 bg-white text-black font-semibold rounded-full hover:bg-gray-200 transition-all flex items-center justify-center gap-3 text-base shadow-[0_0_40px_rgba(255,255,255,0.2)]"
          >
            Deploy FinOS
            <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </button>
        </motion.div>
      </motion.main>

      {/* Bento Box Features Section */}
      <motion.section id="features" style={{ y: yFeatures, opacity: opacityFeatures }} className="relative z-10 py-32 px-8 max-w-7xl mx-auto">
        <div className="mb-20 text-center">
          <h2 className="text-4xl md:text-5xl font-bold tracking-tight mb-6">Designed for scale.</h2>
          <p className="text-gray-400 text-lg max-w-2xl mx-auto">
            Everything you need to manage immense wealth, consolidated into a single, beautiful interface driven by state-of-the-art LLMs.
          </p>
        </div>

        <motion.div
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, margin: "-100px" }}
          variants={{
            visible: { transition: { staggerChildren: 0.1 } },
            hidden: {}
          }}
          className="grid grid-cols-1 md:grid-cols-3 gap-6 auto-rows-[300px]"
        >
          {/* Large Card */}
          <motion.div
            variants={{
              hidden: { opacity: 0, y: 30 },
              visible: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 50 } }
            }}
            whileHover={{ scale: 0.98 }}
            className="md:col-span-2 md:row-span-2 bg-gradient-to-br from-white/10 to-white/5 border border-white/10 rounded-3xl p-8 relative overflow-hidden group"
          >

            <Brain className="w-10 h-10 text-white mb-6" />
            <h3 className="text-3xl font-semibold mb-4">Multi-Agent RAG Engine</h3>
            <p className="text-gray-400 text-lg leading-relaxed max-w-md">
              Upload your financial documents and get answers grounded in them, retrieved with hybrid BM25 + pgvector search on your own machine.
            </p>
            <div className="absolute bottom-[-20%] right-[-10%] w-[80%] h-[60%] border border-white/10 rounded-2xl bg-black/40 backdrop-blur-xl rotate-[-5deg] p-6 shadow-2xl flex flex-col gap-4">
              <div className="w-full h-3 bg-white/10 rounded-full" />
              <div className="w-3/4 h-3 bg-white/10 rounded-full" />
              <div className="w-1/2 h-3 bg-white/20 rounded-full" />
            </div>
          </motion.div>

          {/* Small Card 1 */}
          <motion.div
            variants={{
              hidden: { opacity: 0, y: 30 },
              visible: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 50 } }
            }}
            whileHover={{ scale: 0.98 }}
            className="bg-white/5 border border-white/10 rounded-3xl p-8 relative overflow-hidden group"
          >

            <Zap className="w-8 h-8 text-white mb-6" />
            <h3 className="text-xl font-semibold mb-3">Instant Execution</h3>
            <p className="text-gray-400 text-sm leading-relaxed">
              Sub-second API latency with Groq Llama 3 70B ensuring your agents never sleep.
            </p>
          </motion.div>

          {/* Small Card 2 */}
          <motion.div
            variants={{
              hidden: { opacity: 0, y: 30 },
              visible: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 50 } }
            }}
            whileHover={{ scale: 0.98 }}
            className="bg-white/5 border border-white/10 rounded-3xl p-8 relative overflow-hidden group"
          >

            <LineChart className="w-8 h-8 text-white mb-6" />
            <h3 className="text-xl font-semibold mb-3">Drift Analysis</h3>
            <p className="text-gray-400 text-sm leading-relaxed">
              Continuous monitoring of portfolio weights against your customized targets.
            </p>
          </motion.div>

           {/* Small Card 3 */}
           <motion.div
            variants={{
              hidden: { opacity: 0, y: 30 },
              visible: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 50 } }
            }}
            whileHover={{ scale: 0.98 }}
            className="md:col-span-2 bg-white/5 border border-white/10 rounded-3xl p-8 relative overflow-hidden group flex items-center justify-between"
          >
            <div>
              <Lock className="w-8 h-8 text-white mb-6" />
              <h3 className="text-xl font-semibold mb-3">Zero-Trust Passkeys</h3>
              <p className="text-gray-400 text-sm leading-relaxed max-w-sm">
                Log in via TouchID / FaceID. No passwords to steal. Cryptographically secure WebAuthn integration.
              </p>
            </div>
            <div className="hidden md:flex w-32 h-32 border border-white/10 rounded-full items-center justify-center bg-white/5">
              <ShieldCheck className="w-12 h-12 text-white" />
            </div>
          </motion.div>
        </motion.div>
      </motion.section>

      {/* Agents Section */}
      <motion.section id="agents" style={{ y: yAgents, opacity: opacityAgents }} className="relative z-10 py-32 px-8 max-w-7xl mx-auto border-t border-white/5">
        <div className="mb-20 text-center">
          <h2 className="text-4xl md:text-5xl font-bold tracking-tight mb-6">A unified swarm of agents.</h2>
          <p className="text-gray-400 text-lg max-w-2xl mx-auto">
            Instead of a single brittle prompt, FinOS utilizes a dynamic LangGraph state machine routing tasks to specialized experts.
          </p>
        </div>

        <div className="flex flex-col md:flex-row items-center gap-12">
          <div className="flex-1 grid grid-cols-1 sm:grid-cols-2 gap-4">
            {[
              { title: "Portfolio Agent", desc: "Analyzes asset allocation and calculates mathematical drift." },
              { title: "Tax Agent", desc: "Identifies capital gains and executes tax-loss harvesting." },
              { title: "Debt Agent", desc: "Monitors interest rates and recommends prepayment strategies." },
              { title: "Grounded Answers", desc: "Answers document and policy questions strictly from retrieved context, with citations." },
              { title: "Goal Agent", desc: "Tracks milestones and optimizes savings for future goals." },
              { title: "Insurance Agent", desc: "Evaluates coverage gaps and recommends optimal policies." },
              { title: "Robo-Advisor", desc: "Automates rebalancing based on your risk profile." },
              { title: "Spend Agent", desc: "Detects anomalies in transactions and monitors budgets." }
            ].map((agent, i) => (
              <motion.div
                key={i}
                whileHover={{ x: 10 }}
                className="flex gap-4 p-4 rounded-2xl hover:bg-white/5 border border-transparent hover:border-white/10 transition-all cursor-default"
              >
                <div className="w-12 h-12 rounded-full bg-blue-500/10 flex items-center justify-center shrink-0 border border-blue-500/20 text-blue-400 font-bold">
                  0{i + 1}
                </div>
                <div>
                  <h4 className="text-xl font-semibold mb-2">{agent.title}</h4>
                  <p className="text-gray-400 text-sm leading-relaxed">{agent.desc}</p>
                </div>
              </motion.div>
            ))}
          </div>
          <div className="flex-1 bg-black/40 border border-white/10 rounded-3xl p-8 backdrop-blur-md relative overflow-hidden h-[500px] flex items-center justify-center">

            <div className="relative z-10 flex flex-col items-center gap-3 w-full px-4">
              <div className="px-4 py-2 bg-white/10 border border-white/20 rounded-full font-mono text-xs tracking-widest text-gray-300 w-full text-center max-w-[200px]">USER QUERY</div>

              <div className="w-[2px] h-4 bg-white/20" />

              <div className="px-6 py-3 bg-blue-500/20 border border-blue-500/30 rounded-xl font-mono text-sm tracking-widest text-blue-300 shadow-[0_0_15px_rgba(59,130,246,0.3)]">SUPERVISOR NODE</div>

              {/* Branching */}
              <div className="flex w-full justify-center mt-1 relative h-6">
                 <div className="absolute top-0 w-[80%] h-[2px] bg-white/20" />
                 <div className="absolute top-0 left-[10%] w-[2px] h-6 bg-white/20" />
                 <div className="absolute top-0 left-[36.6%] w-[2px] h-6 bg-white/20" />
                 <div className="absolute top-0 right-[36.6%] w-[2px] h-6 bg-white/20" />
                 <div className="absolute top-0 right-[10%] w-[2px] h-6 bg-white/20" />
              </div>

              {/* Agents row */}
              <div className="flex gap-2 flex-wrap justify-center w-full mt-1">
                 <div className="px-3 py-1.5 bg-white/5 border border-white/10 rounded text-xs text-gray-300 font-mono">PORTFOLIO</div>
                 <div className="px-3 py-1.5 bg-white/5 border border-white/10 rounded text-xs text-gray-300 font-mono">TAX</div>
                 <div className="px-3 py-1.5 bg-white/5 border border-white/10 rounded text-xs text-gray-400 font-mono italic">... 8 EXPERT AGENTS ...</div>
                 <div className="px-3 py-1.5 bg-white/5 border border-white/10 rounded text-xs text-gray-300 font-mono">ROBO</div>
              </div>

              {/* Converging */}
              <div className="flex w-full justify-center mt-1 relative h-6">
                 <div className="absolute bottom-0 w-[80%] h-[2px] bg-white/20" />
                 <div className="absolute bottom-0 left-[10%] w-[2px] h-6 bg-white/20" />
                 <div className="absolute bottom-0 left-[36.6%] w-[2px] h-6 bg-white/20" />
                 <div className="absolute bottom-0 right-[36.6%] w-[2px] h-6 bg-white/20" />
                 <div className="absolute bottom-0 right-[10%] w-[2px] h-6 bg-white/20" />
              </div>

              <div className="w-[2px] h-4 bg-white/20" />
              <div className="px-6 py-3 bg-green-500/20 border border-green-500/30 rounded-xl font-mono text-sm tracking-widest text-green-300 shadow-[0_0_15px_rgba(34,197,94,0.3)]">MERGER NODE</div>
            </div>
          </div>
        </div>
      </motion.section>

      {/* Methodology Section */}
      <motion.section id="methodology" style={{ y: yMethodology, opacity: opacityMethodology }} className="relative z-10 pt-16 pb-32 px-8 max-w-7xl mx-auto">
        <div className="mb-20 text-center">
          <h2 className="text-4xl md:text-5xl font-bold tracking-tight mb-6">Technical Methodology.</h2>
          <p className="text-gray-400 text-lg max-w-2xl mx-auto">
            FinOS is built on a deterministic agentic architecture to ensure mathematical rigor and eliminate hallucinated financial advice.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="bg-white/5 border border-white/10 rounded-2xl p-6 hover:bg-white/10 transition-colors">
            <h3 className="text-xl font-semibold mb-3 text-white">LangGraph State Machine</h3>
            <p className="text-gray-400 text-sm leading-relaxed">
              Execution paths are not left to chance. User queries are routed through a strictly defined directed acyclic graph (DAG), ensuring predictable state transitions.
            </p>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-2xl p-6 hover:bg-white/10 transition-colors">
            <h3 className="text-xl font-semibold mb-3 text-white">Deterministic Tooling</h3>
            <p className="text-gray-400 text-sm leading-relaxed">
              LLMs do not perform math in FinOS. Agents invoke deterministic Python tools using libraries like <code className="text-blue-400 bg-blue-500/10 px-1 py-0.5 rounded">scipy</code> and <code className="text-blue-400 bg-blue-500/10 px-1 py-0.5 rounded">numpy</code> to calculate exact metrics like XIRR.
            </p>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-2xl p-6 hover:bg-white/10 transition-colors">
            <h3 className="text-xl font-semibold mb-3 text-white">Dense Vector Retrieval</h3>
            <p className="text-gray-400 text-sm leading-relaxed">
              Context is injected via local <code className="text-blue-400 bg-blue-500/10 px-1 py-0.5 rounded">sentence-transformers</code> generating 384-dimensional embeddings stored in pgvector, preventing context collapse.
            </p>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-2xl p-6 hover:bg-white/10 transition-colors">
            <h3 className="text-xl font-semibold mb-3 text-white">Supervisor-Merger Map-Reduce</h3>
            <p className="text-gray-400 text-sm leading-relaxed">
              A classic MapReduce pattern for AI. A supervisor classifies intent, fans out execution to parallel expert agents, and a merger synthesizes the structured tool outputs.
            </p>
          </div>
        </div>
      </motion.section>

      {/* Security Section */}
      <motion.section id="security" style={{ y: ySecurity, opacity: opacitySecurity }} className="relative z-10 pt-16 pb-32 px-8 max-w-7xl mx-auto border-t border-white/5">
        <div className="mb-20 text-center">
          <h2 className="text-4xl md:text-5xl font-bold tracking-tight mb-6">Zero-trust architecture.</h2>
          <p className="text-gray-400 text-lg max-w-2xl mx-auto">
            Your wealth is too important to be protected by a password. FinOS leverages hardware-backed passkeys.
          </p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <div className="bg-gradient-to-br from-white/5 to-transparent border border-white/10 rounded-3xl p-10">
            <Lock className="w-10 h-10 text-white mb-6" />
            <h3 className="text-2xl font-semibold mb-4">Cryptographic WebAuthn</h3>
            <p className="text-gray-400 text-base leading-relaxed">
              We eliminated passwords completely. Your device generates a unique public-private key pair inside its secure enclave. Phishing and credential stuffing attacks are mathematically impossible.
            </p>
          </div>
          <div className="bg-gradient-to-br from-white/5 to-transparent border border-white/10 rounded-3xl p-10">
            <ShieldCheck className="w-10 h-10 text-white mb-6" />
            <h3 className="text-2xl font-semibold mb-4">Local Context Embeddings</h3>
            <p className="text-gray-400 text-base leading-relaxed">
              When you upload a financial document, it never leaves your server. Our RAG engine uses HuggingFace embeddings locally, preventing third-party LLMs from crawling your PII.
            </p>
          </div>
        </div>
      </motion.section>

      {/* Footer CTA */}
      <section className="relative z-10 py-32 border-t border-white/10 bg-black/50 backdrop-blur-xl text-center">
        <h2 className="text-4xl md:text-5xl font-bold tracking-tight mb-8">Ready to automate your wealth?</h2>
        <button
          onClick={() => navigate('/login')}
          className="px-10 py-4 bg-white text-black font-semibold rounded-full hover:bg-gray-200 transition-all text-base"
        >
          Initialize FinOS Workspace
        </button>
      </section>

    </div>
  );
};
