import { useState } from 'react';
import { ExternalLink, RefreshCw, Maximize2, Sparkles, Network } from 'lucide-react';

interface Network3DViewProps {
  selectedRunId: number | null;
}

export function Network3DView({ selectedRunId }: Network3DViewProps) {
  const [iframeKey, setIframeKey] = useState(0);

  const handleRefresh = () => {
    setIframeKey(prev => prev + 1);
  };

  const iframeSrc = selectedRunId 
    ? `/graph3d.html?run_id=${selectedRunId}`
    : `/graph3d.html`;

  return (
    <div className="h-[calc(100vh-6rem)] w-full flex flex-col gap-4">
      {/* Header bar */}
      <div className="flex items-center justify-between bg-slate-900/80 backdrop-blur border border-slate-800 p-4 rounded-2xl shadow-xl">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-sky-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-sky-500/20">
            <Network className="w-5 h-5 text-white" />
          </div>
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              GPU 3D Society Force Graph
              <span className="px-2 py-0.5 text-[10px] font-mono bg-sky-500/20 text-sky-400 border border-sky-500/30 rounded-full flex items-center gap-1">
                <Sparkles size={12} /> Three.js / WebGL
              </span>
            </h2>
            <p className="text-xs text-slate-400">
              Visualizing 1,000 agents & 7,500 edges with GPU sentiment diffusion and LLM dialogue
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleRefresh}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700/60 transition shadow-sm"
          >
            <RefreshCw size={14} />
            <span>Reload Graph</span>
          </button>

          <a
            href={iframeSrc}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white shadow-lg shadow-sky-900/30 transition"
          >
            <Maximize2 size={14} />
            <span>Open Fullscreen</span>
            <ExternalLink size={12} />
          </a>
        </div>
      </div>

      {/* Embedded 3D Canvas Frame */}
      <div className="flex-1 w-full rounded-2xl overflow-hidden border border-slate-800 bg-slate-950 shadow-2xl relative">
        <iframe
          key={`${selectedRunId}-${iframeKey}`}
          src={iframeSrc}
          title="3D Force-Directed Network Graph"
          className="w-full h-full border-none"
        />
      </div>
    </div>
  );
}
