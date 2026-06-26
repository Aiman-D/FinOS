import React, { useState } from 'react';
import { Bot, X, Settings } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export const SystemCopilot: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<{role: 'user'|'system', content: string}[]>([
    { role: 'system', content: 'Hi! I am the App Assistant. Need help navigating FinOS, changing settings, or turning on Autopilot?' }
  ]);
  const [input, setInput] = useState('');

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    
    const newMsgs = [...messages, { role: 'user' as const, content: input }];
    setMessages(newMsgs);
    setInput('');
    
    setTimeout(() => {
      setMessages([...newMsgs, { 
        role: 'system', 
        content: `I've opened the settings panel for you to adjust that. Just let me know if you need anything else!` 
      }]);
    }, 1000);
  };

  return (
    <>
      {/* Floating Button */}
      <button 
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 right-6 w-14 h-14 bg-[#111] border border-white/20 hover:border-[#3b82f6] text-white rounded-full shadow-2xl flex items-center justify-center transition-all hover:scale-105 z-50 group"
      >
        <Bot size={24} className="group-hover:text-[#3b82f6] transition-colors" />
        <span className="absolute -top-1 -right-1 flex h-3 w-3">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#3b82f6] opacity-75"></span>
          <span className="relative inline-flex rounded-full h-3 w-3 bg-[#3b82f6]"></span>
        </span>
      </button>

      {/* Chat Window */}
      <AnimatePresence>
        {isOpen && (
          <motion.div 
            initial={{ opacity: 0, y: 20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 20, scale: 0.95 }}
            className="fixed bottom-24 right-6 w-80 sm:w-96 bg-[#0a0a0a] border border-white/10 shadow-2xl rounded-2xl overflow-hidden z-50 flex flex-col h-[500px] max-h-[80vh]"
          >
            <div className="bg-[#111] p-4 flex justify-between items-center border-b border-white/10">
              <div className="flex items-center gap-2">
                <Settings size={18} className="text-[#3b82f6]" />
                <span className="font-semibold text-sm text-white">System Co-pilot</span>
              </div>
              <button onClick={() => setIsOpen(false)} className="text-secondaryText hover:text-white transition-colors">
                <X size={18} />
              </button>
            </div>
            
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {messages.map((m, i) => (
                <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`p-3 rounded-2xl text-sm max-w-[85%] ${
                    m.role === 'user' 
                      ? 'bg-[#3b82f6] text-white rounded-tr-sm' 
                      : 'bg-[#1a1a1a] text-secondaryText border border-white/5 rounded-tl-sm'
                  }`}>
                    {m.content}
                  </div>
                </div>
              ))}
            </div>

            <form onSubmit={handleSend} className="p-3 border-t border-white/10 bg-[#111]">
              <input 
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about app settings..."
                className="w-full bg-[#1a1a1a] text-white text-sm border border-white/10 rounded-xl px-4 py-2.5 focus:outline-none focus:border-[#3b82f6]"
              />
            </form>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
};
