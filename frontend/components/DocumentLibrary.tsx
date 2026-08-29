"use client";

import React from "react";
import { FileText, Trash2, Cpu, AlertTriangle, Layers, Table } from "lucide-react";

interface Document {
  id: string;
  filename: string;
  part_number: string;
  manufacturer: string;
  title: string;
  revision: string;
  page_count: number;
  used_ocr: number;
  uploaded_at: string;
  spec_count: number;
  table_count: number;
}

interface DocumentLibraryProps {
  documents: Document[];
  onDelete: (id: string) => void;
  selectedDocIds: string[];
  onToggleSelect: (id: string) => void;
}

export default function DocumentLibrary({
  documents,
  onDelete,
  selectedDocIds,
  onToggleSelect,
}: DocumentLibraryProps) {
  if (documents.length === 0) {
    return (
      <div className="border border-dashed border-slate-800 rounded-xl p-8 text-center bg-slate-900/30">
        <Cpu className="w-10 h-10 text-slate-600 mx-auto mb-3" />
        <h4 className="text-sm font-medium text-slate-300">No datasheets in library</h4>
        <p className="text-xs text-slate-500 mt-1">Upload PDF datasheets above to begin ingestion.</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-mono font-semibold text-slate-400 uppercase tracking-wider">
          Ingested Datasheets ({documents.length})
        </h3>
        <span className="text-xs text-slate-500 font-mono">
          {selectedDocIds.length} selected for comparison
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {documents.map((doc) => {
          const isSelected = selectedDocIds.includes(doc.id);
          return (
            <div
              key={doc.id}
              className={`group relative p-4 rounded-xl border transition-all cursor-pointer ${
                isSelected
                  ? "border-cyan-500/80 bg-cyan-950/20 shadow-lg shadow-cyan-950/20"
                  : "border-slate-800 bg-slate-900/60 hover:border-slate-700 hover:bg-slate-900"
              }`}
              onClick={() => onToggleSelect(doc.id)}
            >
              <div className="flex items-start justify-between">
                <div className="flex items-start space-x-3">
                  <div className="p-2.5 rounded-lg bg-slate-800 text-cyan-400 group-hover:bg-slate-700 transition">
                    <FileText className="w-5 h-5" />
                  </div>
                  <div>
                    <h4 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
                      {doc.filename}
                      {Boolean(doc.used_ocr) && (
                        <span className="inline-flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded bg-amber-950/80 text-amber-400 border border-amber-800">
                          <AlertTriangle className="w-3 h-3" /> OCR
                        </span>
                      )}
                    </h4>
                    <p className="text-xs text-slate-400 mt-0.5">{doc.title}</p>
                  </div>
                </div>

                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete(doc.id);
                  }}
                  className="text-slate-500 hover:text-rose-400 p-1.5 rounded-lg hover:bg-rose-950/40 transition"
                  title="Delete Datasheet"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>

              {/* Metadata Badges */}
              <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs font-mono text-slate-400">
                <div className="flex items-center space-x-3">
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                    Part #{doc.part_number}
                  </span>
                  <span>{doc.manufacturer}</span>
                </div>
                <div className="flex items-center space-x-3 text-slate-500">
                  <span className="flex items-center gap-1">
                    <Layers className="w-3.5 h-3.5" /> {doc.page_count} pg
                  </span>
                  <span className="flex items-center gap-1">
                    <Table className="w-3.5 h-3.5" /> {doc.spec_count} specs
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
