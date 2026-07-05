import { useState, useCallback } from 'react';
import { API_BASE } from '../config';

export type AgentTrace = {
  agents: string[];
};

export type Message = {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  agents?: string[];
};

export const useSSE = () => {
  const [isStreaming, setIsStreaming] = useState(false);

  const sendMessage = useCallback(async (
    query: string,
    token: string,
    onUpdate: (chunk: string) => void,
    onTrace: (agents: string[]) => void
  ) => {
    setIsStreaming(true);
    try {
      // In a real implementation this would use EventSource or fetch reader
      // For now, we mock the REST call to /agent/run from our FastAPI backend
      const res = await fetch(`${API_BASE}/agent/run`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ query }),
      });

      if (res.ok) {
        const data = await res.json();
        if (data.agents_fired) {
          onTrace(data.agents_fired);
        }

        // Simulate streaming text chunks
        const text = data.answer;
        let currentText = '';
        for (let i = 0; i < text.length; i++) {
          currentText += text[i];
          onUpdate(currentText);
          await new Promise(r => setTimeout(r, 10)); // Artificial delay
        }
      } else {
        onUpdate('Error connecting to FinOS agent network.');
      }
    } catch (e) {
      console.error(e);
      onUpdate('Network error.');
    } finally {
      setIsStreaming(false);
    }
  }, []);

  return { sendMessage, isStreaming };
};
