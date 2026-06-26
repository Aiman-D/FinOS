import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Bell, X } from 'lucide-react';

export type ToastMessage = {
  id: string;
  title: string;
  message: string;
  type?: 'alert' | 'info' | 'success';
};

let toastCallback: (msg: ToastMessage) => void = () => {};

export const pushToast = (msg: Omit<ToastMessage, 'id'>) => {
  toastCallback({ ...msg, id: Math.random().toString(36).substr(2, 9) });
};

export const ToastContainer: React.FC = () => {
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  useEffect(() => {
    toastCallback = (msg: ToastMessage) => {
      setToasts((prev) => [...prev, msg]);
      setTimeout(() => {
        setToasts((prev) => prev.filter((t) => t.id !== msg.id));
      }, 5000);
    };
  }, []);

  const removeToast = (id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2">
      <AnimatePresence>
        {toasts.map((t) => (
          <motion.div
            key={t.id}
            initial={{ opacity: 0, y: 50, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, scale: 0.9, transition: { duration: 0.2 } }}
            className="bg-[#1e1e1e] border border-[#2a2a2a] text-white p-4 rounded-xl shadow-2xl w-80 flex items-start gap-3 relative"
          >
            <div className={`mt-0.5 ${t.type === 'alert' ? 'text-[#ef4444]' : 'text-white'}`}>
              <Bell size={18} />
            </div>
            <div className="flex-1 pr-6">
              <h4 className="text-sm font-medium">{t.title}</h4>
              <p className="text-xs text-secondaryText mt-1 leading-relaxed">{t.message}</p>
            </div>
            <button 
              onClick={() => removeToast(t.id)}
              className="absolute top-4 right-4 text-[#888] hover:text-white transition-colors"
            >
              <X size={14} />
            </button>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
};
