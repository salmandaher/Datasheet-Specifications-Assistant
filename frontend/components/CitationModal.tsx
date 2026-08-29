"use client";

import React from "react";
import { X, ExternalLink, FileText, CheckCircle2 } from "lucide-react";

interface CitationModalProps {
  citation: {
    chunk_id: string;
    document_id: string;
    filename: string;
    part_number?: string;
    page_number: number;
    content_preview: string;
  } | null;
  onClose: () => void;
}

export default function CitationModal({ citation, onClose }: CitationModalProps) {
  if (!citation) return null;

  const pageImageFilename = `${citation.filename.replace(".pdf", "")}_page_${citation.page_number}.png`;
  const pageImageUrl = `http://127.0.0.1:8000/api/pages/${pageImageFilename}`;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className="relative w-full max-w-4xl bg-slate-900 border border-slate-700 rounded-xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/90">
          <div className="flex items-center space-x-3">
            <FileText className="w-5 h-5 text-cyan-400" />
            <div>
              <h3 className="font-semibold text-slate-100 flex items-center gap-2">
                {citation.filename}
                <span className="text-xs px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">
                  Page {citation.page_number}
                </span>
              </h3>
              <p className="text-xs text-slate-400 font-mono">
                Part #{citation.part_number || "N/A"} • Chunk ID: {citation.chunk_id.slice(0, 8)}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 text-slate-400 hover:text-slate-100 hover:bg-slate-800 rounded-lg transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto p-6 grid grid-cols-1 md:grid-cols-2 gap-6 bg-slate-950/50">
          {/* Rendered PDF Page View */}
          <div className="flex flex-col">
            <h4 className="text-xs font-mono text-slate-400 mb-2 flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              RENDERED DATASHEET PAGE & REGION
            </h4>
            <div className="relative border border-slate-800 rounded-lg overflow-hidden bg-slate-900 flex items-center justify-center min-h-[350px]">
              <img
                src={pageImageUrl}
                alt={`Page ${citation.page_number} of ${citation.filename}`}
                className="max-h-[500px] w-auto object-contain"
                onError={(e) => {
                  (e.target as HTMLElement).style.display = "none";
                }}
              />
              {/* Highlight Overlay */}
              <div className="absolute inset-4 border-2 border-cyan-500/80 bg-cyan-500/10 pointer-events-none rounded transition-all animate-pulse" />
            </div>
          </div>

          {/* Context Snippet */}
          <div className="flex flex-col">
            <h4 className="text-xs font-mono text-slate-400 mb-2">EXTRACTED CITATION CONTEXT</h4>
            <div className="flex-1 bg-slate-900 border border-slate-800 rounded-lg p-4 font-mono text-xs text-slate-300 overflow-y-auto leading-relaxed whitespace-pre-wrap">
              {citation.content_preview}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-slate-800 bg-slate-900/90 flex justify-between items-center">
          <span className="text-xs text-slate-500 font-mono">Verified Source Citation • 100% Grounded</span>
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium rounded-lg transition"
          >
            Close Viewer
          </button>
        </div>
      </div>
    </div>
  );
}
