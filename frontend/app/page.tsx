"use client";

import React, { useState, useEffect } from "react";
import { Cpu, FileText, MessageSquare, Table, Database, CheckCircle2, Shield } from "lucide-react";
import PdfUploader from "@/components/PdfUploader";
import DocumentLibrary from "@/components/DocumentLibrary";
import ChatInterface from "@/components/ChatInterface";
import SpecComparisonView from "@/components/SpecComparisonView";
import CitationModal from "@/components/CitationModal";

export default function Home() {
  const [activeTab, setActiveTab] = useState<"chat" | "library" | "compare">("chat");
  const [documents, setDocuments] = useState<any[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [activeCitation, setActiveCitation] = useState<any>(null);
  const [healthStatus, setHealthStatus] = useState<any>(null);

  const fetchDocuments = async () => {
    try {
      const res = await fetch("http://127.0.0.1:8000/api/documents");
      if (res.ok) {
        const data = await res.json();
        setDocuments(data);
        if (selectedDocIds.length === 0 && data.length >= 2) {
          setSelectedDocIds([data[0].id, data[1].id]);
        }
      }
    } catch (e) {
      console.error("Failed to fetch documents", e);
    }
  };

  const fetchHealth = async () => {
    try {
      const res = await fetch("http://127.0.0.1:8000/api/health");
      if (res.ok) {
        const data = await res.json();
        setHealthStatus(data);
      }
    } catch (e) {
      console.error("Failed to fetch health", e);
    }
  };

  useEffect(() => {
    fetchDocuments();
    fetchHealth();
  }, []);

  const handleDeleteDocument = async (id: string) => {
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/documents/${id}`, { method: "DELETE" });
      if (res.ok) {
        fetchDocuments();
        setSelectedDocIds((prev) => prev.filter((d) => d !== id));
      }
    } catch (e) {
      console.error("Delete failed", e);
    }
  };

  const toggleDocSelection = (id: string) => {
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id]
    );
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
      {/* Top Header */}
      <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2 rounded-xl bg-cyan-950 text-cyan-400 border border-cyan-800">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-100 tracking-tight flex items-center gap-2">
                Datasheet Spec Assistant
                <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700 font-mono">
                  RAG System
                </span>
              </h1>
              <p className="text-xs text-slate-400 font-mono">
                Hardware Engineering Specification Extraction & QA
              </p>
            </div>
          </div>

          {/* Engine Status */}
          <div className="flex items-center space-x-4 text-xs font-mono text-slate-400">
            <div className="flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800">
              <Database className="w-3.5 h-3.5 text-cyan-400" />
              <span>Engine: {healthStatus?.engine || "Postgres (pgvector)"}</span>
            </div>
            <div className="flex items-center space-x-1.5 text-emerald-400">
              <CheckCircle2 className="w-4 h-4" />
              <span>Online ({documents.length} Docs)</span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <main className="max-w-7xl mx-auto w-full px-6 py-6 flex-1 flex flex-col space-y-6">
        {/* Navigation Tabs */}
        <div className="flex border-b border-slate-800 space-x-8">
          <button
            onClick={() => setActiveTab("chat")}
            className={`pb-3 text-sm font-semibold flex items-center space-x-2 border-b-2 transition ${
              activeTab === "chat"
                ? "border-cyan-400 text-cyan-400"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            <MessageSquare className="w-4 h-4" />
            <span>Datasheet QA Chat</span>
          </button>

          <button
            onClick={() => setActiveTab("library")}
            className={`pb-3 text-sm font-semibold flex items-center space-x-2 border-b-2 transition ${
              activeTab === "library"
                ? "border-cyan-400 text-cyan-400"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            <FileText className="w-4 h-4" />
            <span>Document Library & Upload ({documents.length})</span>
          </button>

          <button
            onClick={() => setActiveTab("compare")}
            className={`pb-3 text-sm font-semibold flex items-center space-x-2 border-b-2 transition ${
              activeTab === "compare"
                ? "border-cyan-400 text-cyan-400"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            <Table className="w-4 h-4" />
            <span>Spec Comparison Matrix ({selectedDocIds.length})</span>
          </button>
        </div>

        {/* Tab Content */}
        {activeTab === "chat" && (
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            <div className="lg:col-span-3">
              <ChatInterface onOpenCitation={(cit) => setActiveCitation(cit)} />
            </div>

            <div className="space-y-4">
              <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 space-y-3">
                <h4 className="text-xs font-mono font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
                  <Shield className="w-4 h-4 text-cyan-400" /> Grounding Rules
                </h4>
                <ul className="text-xs text-slate-400 space-y-2 font-mono leading-relaxed">
                  <li>• Answers strictly derived from table Markdown & prose chunks.</li>
                  <li>• Units normalized to standard SI at ingestion.</li>
                  <li>• Unfound specs output "information not present".</li>
                  <li>• Claims carry page & chunk citations.</li>
                </ul>
              </div>

              <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 space-y-3">
                <h4 className="text-xs font-mono font-semibold text-slate-300 uppercase tracking-wider">
                  Loaded Datasheets
                </h4>
                <div className="space-y-2">
                  {documents.map((d) => (
                    <div key={d.id} className="text-xs font-mono p-2 rounded bg-slate-950 border border-slate-800 flex justify-between items-center">
                      <span className="text-cyan-300 font-semibold">{d.part_number}</span>
                      <span className="text-slate-500">{d.page_count} pg</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === "library" && (
          <div className="space-y-6">
            <PdfUploader onUploadSuccess={fetchDocuments} />
            <DocumentLibrary
              documents={documents}
              onDelete={handleDeleteDocument}
              selectedDocIds={selectedDocIds}
              onToggleSelect={toggleDocSelection}
            />
          </div>
        )}

        {activeTab === "compare" && (
          <SpecComparisonView selectedDocIds={selectedDocIds} />
        )}
      </main>

      {/* Visual Citation Lightbox Modal */}
      <CitationModal citation={activeCitation} onClose={() => setActiveCitation(null)} />
    </div>
  );
}
