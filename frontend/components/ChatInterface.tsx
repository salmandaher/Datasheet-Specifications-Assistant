"use client";

import React, { useState } from "react";
import { Send, Bot, User, ShieldCheck, ExternalLink, Activity, Sparkles, Layers } from "lucide-react";

interface Claim {
  claim: string;
  value: string;
  unit: string;
  condition: string | null;
  chunk_id: string;
  document_name: string;
  page_number: number;
}

interface Citation {
  chunk_id: string;
  document_id: string;
  filename: string;
  part_number?: string;
  page_number: number;
  content_preview: string;
}

interface Message {
  id: string;
  sender: "user" | "bot";
  text: string;
  claims?: Claim[];
  citations?: Citation[];
  latency_ms?: number;
  retrieval_info?: any;
}

interface ChatInterfaceProps {
  onOpenCitation: (citation: Citation) => void;
}

const SAMPLE_QUERIES = [
  "Which motors in the database produce at least 30 kg·cm of stall torque?",
  "What is the peak output current of the BTS7960 motor driver?",
  "What is the maximum CPU clock speed of the STM32F401 MCU?",
  "What is the gyroscope full scale range for the MPU6050 IMU sensor?",
  "Compare operating voltages between STM32F401, BTS7960 and TorqueNADO",
];

export default function ChatInterface({ onOpenCitation }: ChatInterfaceProps) {
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [progressStep, setProgressStep] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "welcome",
      sender: "bot",
      text: "Welcome to the **Datasheet Spec Assistant**. Ask hardware engineering questions about stall torques, operating voltages, peak currents, microcontrollers, or IMU sensors. All answers carry 100% grounded citations.",
    },
  ]);

  const sendQuery = async (queryText: string) => {
    if (!queryText.trim() || isLoading) return;

    const userMsg: Message = {
      id: Date.now().toString(),
      sender: "user",
      text: queryText,
    };
    setMessages((prev) => [...prev, userMsg]);

    setIsLoading(true);
    setProgressStep("Step 1/3: Executing Parallel Vector, Keyword FTS & Spec SQL Search...");

    try {
      setTimeout(() => setProgressStep("Step 2/3: Merging candidates with RRF & scoring relevance..."), 400);
      setTimeout(() => setProgressStep("Step 3/3: Assembling grounded claims and verifying citations..."), 800);

      const res = await fetch("http://127.0.0.1:8000/api/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: queryText }),
      });

      if (!res.ok) {
        throw new Error("Failed to generate answer.");
      }

      const data = await res.json();

      const botMsg: Message = {
        id: (Date.now() + 1).toString(),
        sender: "bot",
        text: data.answer,
        claims: data.claims,
        citations: data.citations,
        latency_ms: data.latency_ms,
        retrieval_info: data.retrieval_info,
      };

      setMessages((prev) => [...prev, botMsg]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          sender: "bot",
          text: "An error occurred while retrieving datasheet specifications. Please try again.",
        },
      ]);
    } finally {
      setIsLoading(false);
      setProgressStep(null);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const query = input.trim();
    setInput("");
    sendQuery(query);
  };

  return (
    <div className="flex flex-col h-[680px] bg-slate-900/70 border border-slate-800 rounded-xl overflow-hidden shadow-2xl">
      {/* Top Header */}
      <div className="px-6 py-3.5 bg-slate-900 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <Bot className="w-5 h-5 text-cyan-400" />
          <span className="font-semibold text-sm text-slate-100">Datasheet Spec QA Assistant</span>
          <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono">
            Grounding Verified
          </span>
        </div>
        <span className="text-xs text-slate-500 font-mono">Hybrid RRF Vector + FTS + SQL</span>
      </div>

      {/* Message Feed */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex items-start space-x-3 ${
              msg.sender === "user" ? "flex-row-reverse space-x-reverse" : ""
            }`}
          >
            <div
              className={`p-2 rounded-xl shrink-0 ${
                msg.sender === "user"
                  ? "bg-cyan-600 text-white"
                  : "bg-slate-800 text-cyan-400 border border-slate-700"
              }`}
            >
              {msg.sender === "user" ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
            </div>

            <div
              className={`max-w-[85%] rounded-2xl p-4 text-sm leading-relaxed ${
                msg.sender === "user"
                  ? "bg-cyan-950/60 border border-cyan-800/80 text-cyan-100 rounded-tr-none"
                  : "bg-slate-950 border border-slate-800 text-slate-200 rounded-tl-none"
              }`}
            >
              {/* Message Content */}
              <div className="whitespace-pre-wrap">{msg.text}</div>

              {/* Claims Breakdown Badges */}
              {msg.claims && msg.claims.length > 0 && (
                <div className="mt-4 pt-3 border-t border-slate-800 space-y-2">
                  <span className="text-[11px] font-mono font-semibold text-slate-400 uppercase tracking-wider block">
                    Grounded Factual Claims ({msg.claims.length}):
                  </span>
                  <div className="grid grid-cols-1 gap-2">
                    {msg.claims.map((cl, idx) => (
                      <div
                        key={idx}
                        className="bg-slate-900 border border-slate-800/90 rounded-lg p-2.5 flex items-start justify-between text-xs"
                      >
                        <div>
                          <span className="font-semibold text-cyan-300">{cl.claim}</span>:{" "}
                          <span className="font-mono text-emerald-400 font-bold">
                            {cl.value} {cl.unit}
                          </span>
                          {cl.condition && (
                            <span className="text-slate-400 text-[11px] block mt-0.5">
                              Condition: {cl.condition}
                            </span>
                          )}
                        </div>
                        <span className="text-[10px] font-mono text-slate-500 bg-slate-800 px-1.5 py-0.5 rounded">
                          pg {cl.page_number}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Interactive Citation Chips */}
              {msg.citations && msg.citations.length > 0 && (
                <div className="mt-4 pt-3 border-t border-slate-800 flex flex-wrap items-center gap-2">
                  <span className="text-[11px] font-mono text-slate-400 mr-1 flex items-center gap-1">
                    <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" /> Source Citations:
                  </span>
                  {msg.citations.map((cit, idx) => (
                    <button
                      key={idx}
                      onClick={() => onOpenCitation(cit)}
                      className="inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-lg bg-slate-900 hover:bg-slate-800 border border-cyan-800/60 hover:border-cyan-500 text-xs font-mono text-cyan-300 transition group"
                    >
                      <Layers className="w-3 h-3 text-cyan-400" />
                      <span>
                        {cit.filename} (pg {cit.page_number})
                      </span>
                      <ExternalLink className="w-3 h-3 text-slate-400 group-hover:text-cyan-300" />
                    </button>
                  ))}
                </div>
              )}

              {/* Latency Footer */}
              {msg.latency_ms && (
                <div className="mt-2 text-[10px] font-mono text-slate-500 text-right">
                  Retrieval Latency: {msg.latency_ms}ms
                </div>
              )}
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex items-center space-x-3 text-xs font-mono text-cyan-400 bg-slate-950 border border-slate-800 rounded-xl p-4 animate-pulse">
            <Activity className="w-4 h-4 animate-spin text-cyan-400" />
            <span>{progressStep}</span>
          </div>
        )}
      </div>

      {/* Preset Query Chips */}
      <div className="px-4 py-2 bg-slate-950/80 border-t border-slate-800 flex items-center space-x-2 overflow-x-auto">
        <Sparkles className="w-3.5 h-3.5 text-amber-400 shrink-0" />
        <span className="text-[11px] font-mono text-slate-400 shrink-0">Sample Queries:</span>
        {SAMPLE_QUERIES.map((sq, idx) => (
          <button
            key={idx}
            onClick={() => sendQuery(sq)}
            disabled={isLoading}
            className="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 text-[11px] font-mono text-slate-300 rounded-md border border-slate-800 transition shrink-0 whitespace-nowrap"
          >
            {sq.length > 45 ? sq.slice(0, 45) + "..." : sq}
          </button>
        ))}
      </div>

      {/* Input Box */}
      <form onSubmit={handleSubmit} className="p-4 bg-slate-900 border-t border-slate-800 flex space-x-3">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask spec question (e.g. 'Which motors produce at least 30 kg·cm torque at 12V?')..."
          className="flex-1 bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded-xl px-4 py-2.5 text-sm text-slate-100 focus:outline-none transition font-sans placeholder-slate-500"
        />
        <button
          type="submit"
          disabled={isLoading || !input.trim()}
          className="px-5 py-2.5 bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-800 disabled:text-slate-600 text-white text-sm font-semibold rounded-xl transition flex items-center space-x-2 shrink-0"
        >
          <span>Query</span>
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
}
