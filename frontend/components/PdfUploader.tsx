"use client";

import React, { useState, useRef } from "react";
import { UploadCloud, File, Loader2, AlertCircle, CheckCircle } from "lucide-react";

interface PdfUploaderProps {
  onUploadSuccess: () => void;
}

export default function PdfUploader({ onUploadSuccess }: PdfUploaderProps) {
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [ocrWarning, setOcrWarning] = useState<boolean>(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setIsUploading(true);
    setErrorMessage(null);
    setOcrWarning(false);

    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        setErrorMessage("Only PDF datasheets are supported.");
        setIsUploading(false);
        return;
      }

      setUploadStatus(`Ingesting ${file.name}... (1/3 Table & Prose Extraction)`);

      const formData = new FormData();
      formData.append("file", file);

      try {
        const res = await fetch("http://127.0.0.1:8000/api/documents/upload", {
          method: "POST",
          body: formData,
        });

        if (!res.ok) {
          const errData = await res.json();
          throw new Error(errData.detail || "Ingestion failed.");
        }

        const data = await res.json();
        if (data.document && data.document.used_ocr) {
          setOcrWarning(true);
        }
      } catch (err: any) {
        setErrorMessage(err.message || "Upload failed.");
        setIsUploading(false);
        return;
      }
    }

    setIsUploading(false);
    setUploadStatus("Ingestion complete!");
    onUploadSuccess();
    setTimeout(() => setUploadStatus(null), 3000);
  };

  return (
    <div className="space-y-3">
      <div
        onClick={() => fileInputRef.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          handleFileUpload(e.dataTransfer.files);
        }}
        className="border-2 border-dashed border-slate-800 hover:border-cyan-500/50 bg-slate-900/40 hover:bg-slate-900/80 transition-all rounded-xl p-6 text-center cursor-pointer group"
      >
        <input
          type="file"
          ref={fileInputRef}
          onChange={(e) => handleFileUpload(e.target.files)}
          accept=".pdf"
          multiple
          className="hidden"
        />

        <div className="flex flex-col items-center justify-center space-y-2">
          {isUploading ? (
            <Loader2 className="w-8 h-8 text-cyan-400 animate-spin" />
          ) : (
            <UploadCloud className="w-8 h-8 text-slate-500 group-hover:text-cyan-400 transition" />
          )}

          <div className="text-sm font-medium text-slate-200">
            {isUploading ? "Processing & Normalising Datasheets..." : "Drag & Drop Hardware Datasheet PDFs"}
          </div>
          <p className="text-xs text-slate-500 font-mono">
            Extracts tables, normalises SI units, and indexes vectors + part numbers.
          </p>
        </div>
      </div>

      {uploadStatus && (
        <div className="flex items-center space-x-2 text-xs font-mono text-cyan-400 bg-cyan-950/40 border border-cyan-800/60 rounded-lg p-3">
          <CheckCircle className="w-4 h-4 text-cyan-400 shrink-0" />
          <span>{uploadStatus}</span>
        </div>
      )}

      {ocrWarning && (
        <div className="flex items-start space-x-2 text-xs font-mono text-amber-300 bg-amber-950/40 border border-amber-800/60 rounded-lg p-3">
          <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold text-amber-200">OCR Fallback Activated:</span> Document was a scanned image without native text layer. Table extraction quality may be reduced.
          </div>
        </div>
      )}

      {errorMessage && (
        <div className="flex items-center space-x-2 text-xs font-mono text-rose-400 bg-rose-950/40 border border-rose-800/60 rounded-lg p-3">
          <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}
    </div>
  );
}
