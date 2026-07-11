import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Bot, User, Cpu, Mic } from 'lucide-react';

import { API_BASE } from '../config';

interface Message {
  id: string;
  role: 'user' | 'agent';
  content: string;
  agentsFired?: string[];
}

export const AgentConsole: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      role: 'agent',
      content: 'FinOS Agent Console initialized. How can I assist you with your finances today?',
      agentsFired: ['supervisor']
    }
  ]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [isHindi, setIsHindi] = useState(false);
  const [isAutopilot, setIsAutopilot] = useState(false);
  const [isTTS, setIsTTS] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const startListening = () => {
    if (!('webkitSpeechRecognition' in window)) {
      alert("Speech recognition is not supported in this browser. Try Chrome.");
      return;
    }
    const recognition = new (window as any).webkitSpeechRecognition();
    recognition.lang = 'en-IN';
    recognition.interimResults = false;

    recognition.onstart = () => setIsListening(true);
    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setInput(transcript);
    };
    recognition.onerror = (e: any) => {
      console.error(e);
      setIsListening(false);
    };
    recognition.onend = () => setIsListening(false);

    recognition.start();
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsTyping(true);

    try {
      const token = localStorage.getItem('token');
      // If no token, maybe we just pass without it or mock it. The backend currently expects a valid token.
      const headers: Record<string, string> = {
        'Content-Type': 'application/json'
      };
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }

      const queryPayload = isHindi
        ? `${userMessage.content}\n\nCRITICAL INSTRUCTION: You must reply entirely in Hindi (using the Devanagari script). Do NOT use English.`
        : userMessage.content;

      const res = await fetch(`${API_BASE}/agent/run`, {
        method: 'POST',
        headers,
        body: JSON.stringify({ query: queryPayload, autopilot_enabled: isAutopilot }),
      });

      if (res.status === 401) {
        localStorage.removeItem('token');
        window.location.href = '/login';
        return;
      }

      if (!res.ok) {
        throw new Error('Failed to reach agents');
      }

      const reader = res.body?.getReader();
      const decoder = new TextDecoder();

      let fullAnswer = "";
      let agentsFired: string[] = [];

      const agentMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'agent',
        content: '',
        agentsFired: [],
      };

      setMessages((prev) => [...prev, agentMessage]);

      if (reader) {
        let buffer = '';
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || ''; // Keep the last incomplete line in the buffer

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                if (data.type === 'token') {
                  fullAnswer += data.content;
                  setMessages(prev => prev.map(m => m.id === agentMessage.id ? { ...m, content: fullAnswer } : m));
                } else if (data.type === 'done') {
                  agentsFired = data.agents_fired || [];
                  setMessages(prev => prev.map(m => m.id === agentMessage.id ? { ...m, agentsFired } : m));
                } else if (data.type === 'error') {
                  fullAnswer += "\n[Error: " + data.content + "]";
                  setMessages(prev => prev.map(m => m.id === agentMessage.id ? { ...m, content: fullAnswer } : m));
                }
              } catch (e) {
                // Ignore incomplete JSON if it somehow still happens, but buffer should prevent it
              }
            }
          }
        }
      }

      // TTS
      if (isTTS && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel(); // clear queue
        const utterance = new SpeechSynthesisUtterance(fullAnswer);
        utterance.rate = 1.05;
        window.speechSynthesis.speak(utterance);
      }
    } catch (error) {
      console.error(error);
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'agent',
        content: 'Error: Could not connect to FinOS backend. Please make sure the FastAPI server is running.',
        agentsFired: ['error_handler']
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsTyping(false);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh)] bg-background">
      <header className="px-6 py-4 border-b border-border bg-[#0a0a0a] flex items-center justify-between z-10">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded bg-[#111] border border-white/10 flex items-center justify-center">
            <Cpu className="w-4 h-4 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-semibold text-white">Financial Agent Swarm</h1>
            <p className="text-xs text-secondaryText">Multi-agent LangGraph network active. Supervisor routes tasks automatically.</p>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <button
            onClick={() => setIsHindi(!isHindi)}
            className={`px-3 py-1.5 rounded-md text-xs font-medium border transition-colors ${
              isHindi
                ? 'bg-blue-500/20 text-blue-400 border-blue-500/50'
                : 'bg-[#111] text-secondaryText border-[#333] hover:text-white'
            }`}
          >
            {isHindi ? '🇮🇳 Hindi' : '🇬🇧 English'}
          </button>
          <button
            onClick={() => setIsAutopilot(!isAutopilot)}
            className={`px-3 py-1 text-xs font-medium rounded-full transition-colors ${
              isAutopilot
                ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30'
                : 'bg-[#111] text-secondaryText border-[#333] hover:text-white'
            }`}
          >
            {isAutopilot ? '🤖 Autopilot ON' : '🤖 Autopilot OFF'}
          </button>
          <button
            onClick={() => setIsTTS(!isTTS)}
            className={`px-3 py-1 text-xs font-medium rounded-full transition-colors ${
              isTTS
                ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30'
                : 'bg-[#111] text-secondaryText border-[#333] hover:text-white'
            }`}
          >
            {isTTS ? '🔊 Voice ON' : '🔇 Voice OFF'}
          </button>
          <div className="flex items-center gap-2 hidden md:flex">
            <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
            <span className="text-xs text-secondaryText font-medium">Systems Nominal</span>
          </div>
        </div>
      </header>

      <div className="flex-1 overflow-y-auto p-6 space-y-6 scroll-smooth">
        <AnimatePresence initial={false}>
          {messages.map((msg) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div className={`max-w-[80%] md:max-w-[70%] flex gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>

                <div className={`w-8 h-8 shrink-0 rounded-full flex items-center justify-center ${msg.role === 'user' ? 'bg-[#222]' : 'bg-[#111] border border-white/10'}`}>
                  {msg.role === 'user' ? <User className="w-4 h-4 text-white" /> : <Bot className="w-4 h-4 text-white" />}
                </div>

                <div className="flex flex-col gap-1">
                  {msg.role === 'agent' && msg.agentsFired && msg.agentsFired.length > 0 && (
                    <div className="flex gap-2 mb-1">
                      {msg.agentsFired.map((agentName, idx) => (
                        <span key={idx} className="px-2 py-0.5 rounded text-[10px] uppercase font-bold tracking-wider bg-white/10 text-white/70">
                          {agentName.replace('_', ' ')}
                        </span>
                      ))}
                    </div>
                  )}
                  <div
                    className={`px-4 py-3 rounded-2xl text-sm leading-relaxed ${
                      msg.role === 'user'
                        ? 'bg-white text-black rounded-tr-sm'
                        : 'bg-[#1a1a1a] border border-[#333] text-white rounded-tl-sm whitespace-pre-wrap'
                    }`}
                  >
                    {msg.content}
                  </div>
                </div>
              </div>
            </motion.div>
          ))}
          {isTyping && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex justify-start"
            >
              <div className="max-w-[70%] flex gap-4 flex-row">
                <div className="w-8 h-8 shrink-0 rounded-full bg-[#111] border border-white/10 flex items-center justify-center">
                  <Bot className="w-4 h-4 text-white" />
                </div>
                <div className="px-4 py-3 rounded-2xl bg-[#1a1a1a] border border-[#333] rounded-tl-sm flex items-center gap-2">
                  <div className="w-1.5 h-1.5 bg-secondaryText rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                  <div className="w-1.5 h-1.5 bg-secondaryText rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                  <div className="w-1.5 h-1.5 bg-secondaryText rounded-full animate-bounce"></div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
        <div ref={messagesEndRef} />
      </div>

      <div className="p-4 bg-[#0a0a0a] border-t border-border">
        <div className="max-w-4xl mx-auto mb-3 px-3 py-2 bg-blue-500/10 border border-blue-500/20 rounded-lg flex items-center gap-2">
          <Cpu className="w-4 h-4 text-blue-400 shrink-0" />
          <p className="text-xs text-blue-300">
            <strong>Agent Swarm Active:</strong> Ask complex financial questions. The Supervisor will automatically route your request to the Portfolio, Tax, or Debt agents.
          </p>
        </div>
        <form onSubmit={handleSubmit} className="max-w-4xl mx-auto relative flex items-center gap-2">
          <div className="relative flex-1">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask FinOS agents..."
              className="w-full bg-[#111] border border-[#333] rounded-xl pl-4 pr-12 py-3 text-sm text-white focus:outline-none focus:border-white/30 transition-colors placeholder:text-[#555]"
            />
            <button
              type="submit"
              disabled={!input.trim() || isTyping}
              className="absolute right-2 top-1.5 p-1.5 bg-white text-black rounded-lg hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
          <button
            type="button"
            onClick={startListening}
            className={`p-3 rounded-xl transition-colors shrink-0 ${isListening ? 'bg-red-500/20 text-red-500 border border-red-500/50 animate-pulse' : 'bg-[#111] border border-[#333] text-white hover:bg-[#222]'}`}
          >
            <Mic className="w-5 h-5" />
          </button>
        </form>
        <div className="text-center mt-2">
          <p className="text-[10px] text-secondaryText">Agents may make mistakes. Always verify financial advice.</p>
        </div>
      </div>
    </div>
  );
};
