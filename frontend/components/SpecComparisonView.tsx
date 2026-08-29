"use client";

import React, { useState, useEffect } from "react";
import { Table, Download, RefreshCw, AlertCircle } from "lucide-react";

interface SpecComparisonViewProps {
  selectedDocIds: string[];
}

export default function SpecComparisonView({ selectedDocIds }: SpecComparisonViewProps) {
  const [comparisonData, setComparisonData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchComparison = async () => {
    if (selectedDocIds.length < 2) return;
    setIsLoading(true);
    setError(null);

    const queryParams = selectedDocIds.map((id) => `doc_ids=${id}`).join("&");
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/compare?${queryParams}`);
      if (!res.ok) throw new Error("Failed to fetch spec comparison.");
      const data = await res.json();
      setComparisonData(data);
    } catch (err: any) {
      setError(err.message || "Comparison failed.");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (selectedDocIds.length >= 2) {
      fetchComparison();
    } else {
      setComparisonData(null);
    }
  }, [selectedDocIds]);

  const exportCSV = () => {
    if (!comparisonData) return;
    const docs = comparisonData.documents;
    const matrix = comparisonData.matrix;

    const headers = ["Specification", "Unit", ...docs.map((d: any) => d.part_number || d.filename)];
    const csvRows = [headers.join(",")];

    matrix.forEach((row: any) => {
      const line = [
        `"${row.spec_name}"`,
        `"${row.unit}"`,
        ...docs.map((d: any) => `"${row.values[d.id] || "not specified"}"`),
      ];
      csvRows.push(line.join(","));
    });

    const blob = new Blob([csvRows.join("\n")], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "datasheet_spec_comparison.csv";
    a.click();
  };

  if (selectedDocIds.length < 2) {
    return (
      <div className="border border-slate-800 rounded-xl p-8 text-center bg-slate-900/30 text-slate-400 font-mono text-xs">
        <Table className="w-8 h-8 text-slate-600 mx-auto mb-2" />
        Select at least 2 datasheets from the Library tab above to generate side-by-side spec comparison table.
      </div>
    );
  }

  return (
    <div className="space-y-4 bg-slate-900/70 border border-slate-800 rounded-xl p-6 shadow-2xl">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <Table className="w-4 h-4 text-cyan-400" />
            Parametric Spec Comparison Matrix
          </h3>
          <p className="text-xs text-slate-400 font-mono mt-0.5">
            Comparing {comparisonData?.documents?.length || 0} hardware datasheets. Missing data shows as "not specified".
          </p>
        </div>

        <button
          onClick={exportCSV}
          disabled={!comparisonData}
          className="px-4 py-2 bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-xs font-mono text-cyan-300 rounded-lg transition flex items-center space-x-2 border border-slate-700"
        >
          <Download className="w-3.5 h-3.5" />
          <span>Export CSV</span>
        </button>
      </div>

      {isLoading ? (
        <div className="p-8 text-center text-xs font-mono text-cyan-400 flex items-center justify-center space-x-2">
          <RefreshCw className="w-4 h-4 animate-spin" />
          <span>Assembling parametric spec matrix...</span>
        </div>
      ) : comparisonData ? (
        <div className="overflow-x-auto border border-slate-800 rounded-lg">
          <table className="w-full text-left border-collapse text-xs font-mono">
            <thead>
              <tr className="bg-slate-950 text-slate-300 border-b border-slate-800">
                <th className="p-3 border-r border-slate-800 font-semibold w-1/3">Specification Parameter</th>
                <th className="p-3 border-r border-slate-800 font-semibold w-24">Unit</th>
                {comparisonData.documents.map((doc: any) => (
                  <th key={doc.id} className="p-3 border-r border-slate-800 font-semibold text-cyan-400">
                    {doc.part_number}
                    <span className="block text-[10px] text-slate-500 font-normal">{doc.manufacturer}</span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80 bg-slate-900/40">
              {comparisonData.matrix.map((row: any, idx: number) => (
                <tr key={idx} className="hover:bg-slate-800/40 transition">
                  <td className="p-3 border-r border-slate-800 text-slate-200 font-medium">{row.spec_name}</td>
                  <td className="p-3 border-r border-slate-800 text-slate-400">{row.unit}</td>
                  {comparisonData.documents.map((doc: any) => {
                    const val = row.values[doc.id];
                    const isMissing = !val || val === "not specified";
                    return (
                      <td
                        key={doc.id}
                        className={`p-3 border-r border-slate-800 ${
                          isMissing ? "text-slate-600 italic" : "text-emerald-400 font-semibold"
                        }`}
                      >
                        {val || "not specified"}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
