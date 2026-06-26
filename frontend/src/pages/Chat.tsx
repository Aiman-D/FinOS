import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Bot, User, Activity } from 'lucide-react';

type Message = {
  id: number;
  role: 'assistant' | 'user';
  content: string;
  agents: string[];
};

export const Chat: React.FC = () => {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<Message[]>([
    { id: 1, role: 'assistant', content: 'Hello. I am FinOS, your autonomous financial co-pilot. How can I help you today?', agents: [] }
  ]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    // Add user message
    setMessages(prev => [...prev, { id: Date.now(), role: 'user', content: input, agents: [] }]);
    
    // Simulate thinking/response
    setTimeout(() => {
      setMessages(prev => [...prev, { 
        id: Date.now(), 
        role: 'assistant', 
        content: 'I am analyzing your portfolio and debt structure to answer that...',
        agents: ['supervisor', 'portfolio_agent', 'debt_agent']
      }]);
    }, 1000);
    
    setInput('');
  };

  return (
    <div className="flex h-screen bg-background">
      {/* Sidebar - Optional for later, could hold chat history */}
      <div className="hidden md:flex w-64 flex-col border-r border-border bg-[#0a0a0a] p-4">
        <h2 className="text-sm font-medium text-secondaryText mb-6 tracking-wide">CHAT HISTORY</h2>
        {/* Placeholder history items */}
        <div className="space-y-2">
          <div className="text-sm text-white bg-[#1a1a1a] p-2 rounded-md cursor-pointer">Can I afford a MacBook?</div>
          <div className="text-sm text-secondaryText hover:text-white hover:bg-[#1a1a1a] p-2 rounded-md cursor-pointer transition-colors">Tax planning for 2024</div>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col relative overflow-hidden">
        <header className="h-16 border-b border-border flex items-center px-6 bg-background/80 backdrop-blur-md z-10 sticky top-0">
          <h1 className="text-lg font-medium text-white">FinOS Co-pilot</h1>
        </header>

        <div className="flex-1 overflow-y-auto p-4 md:p-8 space-y-6">
          <AnimatePresence initial={false}>
            {messages.map((msg) => (
              <motion.div
                key={msg.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex gap-4 max-w-3xl mx-auto ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
              >
                <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${msg.role === 'user' ? 'bg-[#2a2a2a]' : 'bg-white text-black'}`}>
                  {msg.role === 'user' ? <User size={16} /> : <Bot size={16} />}
                </div>
                
                <div className={`flex flex-col gap-2 ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
                  {/* Tool call trace visualization */}
                  {msg.agents && msg.agents.length > 0 && (
                    <div className="flex items-center gap-2 mb-1">
                      <Activity size={12} className="text-secondaryText" />
                      <span className="text-[10px] uppercase tracking-wider text-secondaryText font-mono">
                        Agents Fired: {msg.agents.join(', ')}
                      </span>
                    </div>
                  )}
                  
                  <div className={`p-4 rounded-2xl text-sm leading-relaxed shadow-sm ${msg.role === 'user' ? 'bg-[#1e1e1e] text-white rounded-tr-none border border-[#2a2a2a]' : 'glass-panel rounded-tl-none'}`}>
                    {msg.content}
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-4 md:p-6 bg-background border-t border-border">
          <form onSubmit={handleSubmit} className="max-w-3xl mx-auto relative flex items-center">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask FinOS about your finances..."
              className="w-full bg-[#121212] border border-[#2a2a2a] text-white rounded-xl pl-4 pr-12 py-4 focus:outline-none focus:border-white/30 focus:ring-1 focus:ring-white/20 transition-all shadow-lg placeholder:text-[#555] text-sm"
            />
            <button
              type="submit"
              disabled={!input.trim()}
              className="absolute right-2 p-2 bg-white text-black rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-opacity hover:bg-[#e5e5e5]"
            >
              <Send size={18} />
            </button>
          </form>
          <div className="text-center mt-3">
            <span className="text-[10px] text-[#555]">FinOS analyzes your Redshift data locally. Ensure no personal keys are shared.</span>
          </div>
        </div>
      </div>
    </div>
  );
};
