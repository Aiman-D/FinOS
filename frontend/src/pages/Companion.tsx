import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Activity, Sparkles, SlidersHorizontal } from 'lucide-react';
import { motion } from 'framer-motion';

// Mock SSE Hook
function useSSE() {
  const [messages, setMessages] = useState<{role: 'user'|'agent', content: string, tools?: string[]}[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);

  const sendMessage = (msg: string, targetAgent: string) => {
    setMessages(prev => [...prev, { role: 'user', content: msg }]);
    setIsStreaming(true);

    setTimeout(() => {
      setMessages(prev => [...prev, { 
        role: 'agent', 
        content: `I am consulting the ${targetAgent.toUpperCase()} logic to answer your query. Let me look into the data.`,
        tools: targetAgent === 'supervisor' ? ['portfolio', 'debt'] : [targetAgent]
      }]);
      setIsStreaming(false);
    }, 1500);
  };

  return { messages, sendMessage, isStreaming };
}

const AGENTS = [
  { id: 'supervisor', name: 'All Agents (Supervisor)' },
  { id: 'portfolio', name: 'Portfolio Agent' },
  { id: 'tax', name: 'Tax Agent' },
  { id: 'debt', name: 'Debt Agent' },
  { id: 'goal', name: 'Goal Agent' },
  { id: 'insurance', name: 'Insurance Agent' },
  { id: 'robo', name: 'Robo-Advisor Agent' }
];

export const Companion: React.FC = () => {
  const [input, setInput] = useState('');
  const [selectedAgent, setSelectedAgent] = useState('supervisor');
  const { messages, sendMessage, isStreaming } = useSSE();
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming]);

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;
    sendMessage(input, selectedAgent);
    setInput('');
  };

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)] md:h-screen bg-background">
      {/* Header */}
      <header className="p-4 md:p-6 border-b border-border flex justify-between items-center bg-[#0a0a0a]">
        <div>
          <h1 className="text-xl md:text-2xl font-semibold text-white tracking-tight flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-[#3b82f6]" />
            Financial Oracle
          </h1>
          <p className="text-secondaryText text-sm mt-1">Deep-dive into your wealth strategy.</p>
        </div>
        
        {/* Agent Selector */}
        <div className="flex items-center gap-3">
          <label className="text-xs text-secondaryText hidden md:block">Routing to:</label>
          <div className="relative">
            <select 
              value={selectedAgent}
              onChange={(e) => setSelectedAgent(e.target.value)}
              className="appearance-none bg-[#111] border border-white/10 text-white text-sm rounded-lg pl-4 pr-10 py-2 focus:outline-none focus:border-[#3b82f6] cursor-pointer"
            >
              {AGENTS.map(agent => (
                <option key={agent.id} value={agent.id}>{agent.name}</option>
              ))}
            </select>
            <SlidersHorizontal className="w-4 h-4 text-secondaryText absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          </div>
        </div>
      </header>

      {/* Chat Area */}
      <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-6">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center space-y-4 opacity-50">
            <Bot size={48} className="text-secondaryText" />
            <div>
              <p className="text-white font-medium">Oracle is standing by.</p>
              <p className="text-secondaryText text-sm max-w-md mt-2 mx-auto">
                Ask a general question, or select a specific agent from the top right to lock into a specialized domain.
              </p>
            </div>
          </div>
        )}
        
        {messages.map((msg, i) => (
          <motion.div 
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            key={i} 
            className={`flex gap-4 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {msg.role === 'agent' && (
              <div className="w-8 h-8 rounded-full bg-[#1a1a1a] flex items-center justify-center shrink-0 border border-border">
                <Bot size={16} className="text-[#3b82f6]" />
              </div>
            )}
            
            <div className={`max-w-[85%] md:max-w-[70%] space-y-2 ${msg.role === 'user' ? 'flex flex-col items-end' : 'flex flex-col items-start'}`}>
              <div className={`p-4 rounded-2xl ${msg.role === 'user' ? 'bg-[#3b82f6] text-white rounded-tr-sm' : 'bg-[#1a1a1a] text-white border border-border rounded-tl-sm'}`}>
                {msg.content}
              </div>
              
              {/* Tool Trace Visualizer */}
              {msg.tools && msg.tools.length > 0 && (
                <div className="flex gap-2 flex-wrap">
                  {msg.tools.map((tool, idx) => (
                    <div key={idx} className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-[#0a0a0a] border border-border text-xs text-secondaryText">
                      <Activity size={12} className="text-[#22c55e]" />
                      <span className="font-mono">agent_{tool}()</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {msg.role === 'user' && (
              <div className="w-8 h-8 rounded-full bg-[#3b82f6]/20 flex items-center justify-center shrink-0">
                <User size={16} className="text-[#3b82f6]" />
              </div>
            )}
          </motion.div>
        ))}
        
        {isStreaming && (
          <div className="flex gap-4 justify-start">
            <div className="w-8 h-8 rounded-full bg-[#1a1a1a] flex items-center justify-center shrink-0 border border-border">
              <Bot size={16} className="text-[#3b82f6]" />
            </div>
            <div className="p-4 rounded-2xl bg-[#1a1a1a] border border-border rounded-tl-sm flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-secondaryText animate-bounce" />
              <span className="w-2 h-2 rounded-full bg-secondaryText animate-bounce" style={{ animationDelay: '0.2s' }} />
              <span className="w-2 h-2 rounded-full bg-secondaryText animate-bounce" style={{ animationDelay: '0.4s' }} />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Area */}
      <div className="p-4 md:p-6 bg-background border-t border-border">
        <form onSubmit={onSubmit} className="max-w-4xl mx-auto relative flex items-end gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                onSubmit(e as any);
              }
            }}
            placeholder={selectedAgent === 'supervisor' ? "Ask the Supervisor a complex tradeoff question..." : `Ask the ${selectedAgent.toUpperCase()} Agent directly...`}
            className="w-full bg-[#1a1a1a] border border-border rounded-xl pl-4 pr-12 py-3.5 text-white focus:outline-none focus:border-[#3b82f6] resize-none min-h-[52px] max-h-32"
            rows={1}
          />
          <button 
            type="submit"
            disabled={!input.trim() || isStreaming}
            className="absolute right-2 bottom-2 p-2 bg-[#3b82f6] text-white rounded-lg hover:bg-[#2563eb] disabled:opacity-50 disabled:hover:bg-[#3b82f6] transition-colors"
          >
            <Send size={18} />
          </button>
        </form>
        <p className="text-center text-xs text-secondaryText mt-3">
          Oracle is in Read-Only mode. It cannot execute trades without explicit approval.
        </p>
      </div>
    </div>
  );
};
