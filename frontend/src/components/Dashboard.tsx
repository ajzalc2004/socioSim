import React, { useState } from 'react';
import axios from 'axios';
import { Play, Pause, ChevronRight, TrendingUp, AlertTriangle, Users, Heart, Zap, RotateCcw, MessageSquare, Search, Radio, RefreshCw } from 'lucide-react';
import { API_BASE } from '../config';

interface MetricPoint {
  step: number;
  approval_rate: number;
  compliance_rate: number;
  satisfaction_index: number;
  economic_stress: number;
  protest_likelihood: number;
  social_trust: number;
  unrest_index: number;
}

interface AgentState {
  agent_id: string;
  name: string;
  occupation: string;
  stress: number;
  sentiment: number;
  approval: number;
  opinion: string;
  action: string;
}

interface Interaction {
  step: number;
  agent_name_1: string;
  agent_name_2: string;
  dialogue: string;
}

interface DashboardProps {
  metrics: MetricPoint[];
  agents?: AgentState[];
  interactions: Interaction[];
  isSimulating: boolean;
  onStartSimulation: () => void;
  onPauseSimulation: () => void;
  onStepSimulation: () => void;
  onResetSimulation: () => void;
  onInjectCrisis?: (type: string, desc: string) => void;
  activePolicyName: string;
  activePolicyParams: any;
  policyAnalysis: any;
}

export const Dashboard: React.FC<DashboardProps> = ({
  metrics,
  interactions,
  isSimulating,
  onStartSimulation,
  onPauseSimulation,
  onStepSimulation,
  onResetSimulation,
  activePolicyName,
  activePolicyParams,
  policyAnalysis
}) => {
  const [diffusionTrace, setDiffusionTrace] = useState<any>(null);
  const [logSearchQuery, setLogSearchQuery] = useState("");

  React.useEffect(() => {
    axios.get(`${API_BASE}/api/simulation/diffusion-trace`)
      .then(res => setDiffusionTrace(res.data))
      .catch(err => console.debug("Trace poll:", err));
  }, [metrics.length]);

  const handleCycleDiffusion = () => {
    axios.get(`${API_BASE}/api/simulation/diffusion-trace?cycle=true`)
      .then(res => setDiffusionTrace(res.data))
      .catch(err => console.debug("Trace cycle:", err));
  };

  const filteredInteractions = interactions.filter(interaction => {
    if (!logSearchQuery.trim()) return true;
    const q = logSearchQuery.toLowerCase();
    return (
      interaction.dialogue?.toLowerCase().includes(q) ||
      interaction.agent_name_1?.toLowerCase().includes(q) ||
      interaction.agent_name_2?.toLowerCase().includes(q) ||
      `day ${interaction.step}`.includes(q)
    );
  });

  const latestMetric = metrics[metrics.length - 1] || {
    approval_rate: 0,
    economic_stress: 0,
    compliance_rate: 0,
    social_trust: 0,
    unrest_index: 0,
    step: 0
  };

  return (
    <div className="space-y-6">
      {/* Simulation Controls & Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-xl gap-4">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-sky-400">Simulation Active Policy</span>
          <h2 className="text-2xl font-bold tracking-tight text-white">{activePolicyName || "No Policy Applied"}</h2>
          <p className="text-sm text-slate-400 mt-1">
            Day <span className="text-white font-mono font-bold text-base">{latestMetric.step}</span> of the simulation.
            {activePolicyParams && ` Params: ${JSON.stringify(activePolicyParams)}`}
          </p>
        </div>
        
        <div className="flex items-center gap-3">
          <button
            onClick={onResetSimulation}
            className="flex items-center justify-center p-3 rounded-xl bg-slate-800 border border-slate-700 hover:bg-slate-700 text-rose-400 transition-all active:scale-95"
            title="Reset Simulation to Day 0"
          >
            <RotateCcw size={20} />
          </button>
          
          <button
            onClick={onStepSimulation}
            disabled={isSimulating}
            className="flex items-center justify-center p-3 rounded-xl bg-slate-800 border border-slate-700 hover:bg-slate-700 disabled:opacity-50 text-slate-300 transition-all active:scale-95"
            title="Advance Single Day"
          >
            <ChevronRight size={20} />
          </button>
          
          {isSimulating ? (
            <button
              onClick={onPauseSimulation}
              className="flex items-center gap-2 px-5 py-3 rounded-xl bg-amber-600 hover:bg-amber-500 text-white font-semibold transition-all active:scale-95 shadow-lg shadow-amber-900/20"
            >
              <Pause size={18} />
              <span>Pause Sim</span>
            </button>
          ) : (
            <button
              onClick={onStartSimulation}
              className="flex items-center gap-2 px-5 py-3 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-semibold transition-all active:scale-95 shadow-lg shadow-sky-900/20"
            >
              <Play size={18} />
              <span>Play Sim</span>
            </button>
          )}
        </div>
      </div>

      {/* Synthetic Town Representation & Multi-Round Cascade Banner */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="p-4 bg-gradient-to-r from-sky-950/40 via-slate-900 to-indigo-950/40 border border-sky-850/50 rounded-xl flex items-center justify-between shadow-md">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-sky-600/20 text-sky-400 border border-sky-500/30 rounded-xl">
              <Users size={20} />
            </div>
            <div>
              <h3 className="text-xs font-bold text-white uppercase tracking-wider">Synthetic Town Population Model</h3>
              <p className="text-xs text-sky-300/80 font-mono mt-0.5">
                <span className="text-white font-bold">1,000 Citizens</span> (20 Primary LLM Reasoning Agents + 980 Statistically Modeled)
              </p>
            </div>
          </div>
          <span className="hidden sm:inline-block px-2.5 py-1 text-[10px] font-extrabold uppercase bg-sky-500/20 text-sky-300 border border-sky-400/30 rounded-md">
            Full Simulation
          </span>
        </div>

        <div className="p-4 bg-gradient-to-r from-indigo-950/40 via-slate-900 to-purple-950/40 border border-indigo-850/50 rounded-xl flex items-center justify-between shadow-md">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-indigo-600/20 text-indigo-400 border border-indigo-500/30 rounded-xl">
              <Zap size={20} />
            </div>
            <div>
              <h3 className="text-xs font-bold text-white uppercase tracking-wider">Multi-Round Social Propagation</h3>
              <p className="text-xs text-indigo-300/80 font-mono mt-0.5">
                Top-Affected Agents React First &rarr; Views Cascade Across Network Edges
              </p>
            </div>
          </div>
          <span className="hidden sm:inline-block px-2.5 py-1 text-[10px] font-extrabold uppercase bg-indigo-500/20 text-indigo-300 border border-indigo-400/30 rounded-md">
            Network Flow
          </span>
        </div>
      </div>


      {/* Policy Analyzer Structured Impact Graph */}
      {policyAnalysis && (
        <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-xl space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <Zap size={18} className="text-sky-400" />
              <h3 className="text-xs font-extrabold text-white uppercase tracking-wider">Policy Impact Graph (AI-Analyzed)</h3>
            </div>
            <span className="px-3 py-1 text-xs font-bold bg-sky-500/10 text-sky-400 border border-sky-500/20 rounded-full">
              Category: {policyAnalysis.category}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-xs text-slate-300">
            {/* Left: Affected Domains & Stakeholders */}
            <div className="space-y-3">
              <div>
                <span className="text-slate-500 font-bold block uppercase tracking-wider mb-1">Affected Life Domains</span>
                <div className="flex flex-wrap gap-1.5">
                  {policyAnalysis.affected_domains?.map((dom: string, i: number) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-sky-950/30 text-sky-400 border border-sky-900/30 font-medium">
                      {dom}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <span className="text-slate-500 font-bold block uppercase tracking-wider mb-1">Primary Affected Groups</span>
                <div className="flex flex-wrap gap-1.5">
                  {policyAnalysis.affected_groups?.map((grp: string, i: number) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-slate-950 text-slate-400 border border-slate-850 font-medium">
                      {grp}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Middle: Positive & Negative Impacts */}
            <div className="md:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="p-4 bg-emerald-950/15 border border-emerald-900/20 rounded-xl space-y-1.5">
                <span className="text-emerald-400 font-bold uppercase tracking-wider text-[10px] block">Expected Direct Benefits</span>
                <ul className="list-disc list-inside space-y-1 text-slate-400 leading-relaxed font-mono">
                  {policyAnalysis.positive_impacts?.map((imp: string, i: number) => (
                    <li key={i} className="text-[11px]">{imp}</li>
                  ))}
                </ul>
              </div>

              <div className="p-4 bg-rose-950/15 border border-rose-900/20 rounded-xl space-y-1.5">
                <span className="text-rose-400 font-bold uppercase tracking-wider text-[10px] block">Potential Systemic Costs</span>
                <ul className="list-disc list-inside space-y-1 text-slate-400 leading-relaxed font-mono">
                  {policyAnalysis.negative_impacts?.map((imp: string, i: number) => (
                    <li key={i} className="text-[11px]">{imp}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* Bottom: Timeline Dynamics */}
          {((policyAnalysis.short_term_effects && policyAnalysis.short_term_effects.length > 0) || 
            (policyAnalysis.long_term_effects && policyAnalysis.long_term_effects.length > 0)) && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-4 border-t border-slate-800 text-[10px] font-mono">
              <div>
                <span className="text-slate-500 font-bold uppercase tracking-wider block mb-1">Short-term Adaptation</span>
                <p className="text-slate-400 leading-relaxed">{policyAnalysis.short_term_effects?.[0]}</p>
              </div>
              <div>
                <span className="text-slate-500 font-bold uppercase tracking-wider block mb-1">Long-term Evolution</span>
                <p className="text-slate-400 leading-relaxed">{policyAnalysis.long_term_effects?.[0]}</p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {/* Card 1: Approval */}
        <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg relative overflow-hidden">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-sm text-slate-400 font-medium">Policy Approval Rate</p>
              <h3 className="text-3xl font-extrabold text-white mt-2 font-mono">{latestMetric.approval_rate}%</h3>
            </div>
            <div className="p-3 bg-sky-500/10 text-sky-400 rounded-xl">
              <Heart size={20} />
            </div>
          </div>
          <div className="mt-4 flex items-center gap-2">
            <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
              <div className="bg-sky-500 h-full transition-all duration-500" style={{ width: `${latestMetric.approval_rate}%` }}></div>
            </div>
          </div>
        </div>

        {/* Card 2: Stress */}
        <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg relative overflow-hidden">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-sm text-slate-400 font-medium">Economic Stress</p>
              <h3 className="text-3xl font-extrabold text-white mt-2 font-mono">{latestMetric.economic_stress}%</h3>
            </div>
            <div className="p-3 bg-rose-500/10 text-rose-400 rounded-xl">
              <AlertTriangle size={20} />
            </div>
          </div>
          <div className="mt-4 flex items-center gap-2">
            <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
              <div className="bg-rose-500 h-full transition-all duration-500" style={{ width: `${latestMetric.economic_stress}%` }}></div>
            </div>
          </div>
        </div>

        {/* Card 3: Compliance */}
        <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg relative overflow-hidden">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-sm text-slate-400 font-medium">Compliance Rate</p>
              <h3 className="text-3xl font-extrabold text-white mt-2 font-mono">{latestMetric.compliance_rate}%</h3>
            </div>
            <div className="p-3 bg-emerald-500/10 text-emerald-400 rounded-xl">
              <TrendingUp size={20} />
            </div>
          </div>
          <div className="mt-4 flex items-center gap-2">
            <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
              <div className="bg-emerald-500 h-full transition-all duration-500" style={{ width: `${latestMetric.compliance_rate}%` }}></div>
            </div>
          </div>
        </div>

        {/* Card 4: Trust */}
        <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg relative overflow-hidden">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-sm text-slate-400 font-medium">Social Trust Index</p>
              <h3 className="text-3xl font-extrabold text-white mt-2 font-mono">{latestMetric.social_trust}%</h3>
            </div>
            <div className="p-3 bg-violet-500/10 text-violet-400 rounded-xl">
              <Users size={20} />
            </div>
          </div>
          <div className="mt-4 flex items-center gap-2">
            <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
              <div className="bg-violet-500 h-full transition-all duration-500" style={{ width: `${latestMetric.social_trust}%` }}></div>
            </div>
          </div>
        </div>
      </div>

      {/* Expanded Simulation Log Feed (Full Width & Enlarged) */}
      <div className="p-6 md:p-8 bg-slate-900 border border-slate-800 rounded-2xl shadow-xl flex flex-col min-h-[620px]">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-5 border-b border-slate-800 gap-4">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-sky-500/10 text-sky-400 rounded-xl border border-sky-500/20">
              <MessageSquare size={22} />
            </div>
            <div>
              <h3 className="text-xl font-bold text-white flex items-center gap-2">
                <span>Simulation Log Feed</span>
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse"></span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Real-time deliberations, inter-agent discussions, and social sentiment contagion
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Search filter input */}
            <div className="relative">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
              <input
                type="text"
                placeholder="Search dialogues..."
                value={logSearchQuery}
                onChange={(e) => setLogSearchQuery(e.target.value)}
                className="pl-8 pr-3 py-1.5 bg-slate-950 border border-slate-800 rounded-xl text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-sky-500 font-mono w-48 sm:w-64"
              />
            </div>

            <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-950 border border-slate-800 text-xs font-mono text-slate-400">
              <Radio size={14} className="text-emerald-400 animate-pulse" />
              <span>{interactions.length} Interactions</span>
            </div>
          </div>
        </div>
        
        <div className="flex-1 overflow-y-auto mt-6 space-y-4 pr-1 min-h-[460px] max-h-[700px]">
          {/* Peer Influence Event Highlight */}
          {diffusionTrace && (
            <div className="p-5 bg-gradient-to-r from-sky-950/80 via-indigo-950/70 to-slate-900 border border-sky-500/40 rounded-2xl space-y-3 shadow-lg shadow-sky-950/40">
              <div className="flex flex-wrap justify-between items-center text-xs gap-2">
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-1 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 text-[10px] font-bold uppercase tracking-wider flex items-center gap-2 font-mono">
                    <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping"></span>
                    Active Peer Influence Event
                  </span>
                  <button
                    onClick={handleCycleDiffusion}
                    title="Cycle through active peer influence events from this round"
                    className="text-[11px] font-mono px-2.5 py-1 rounded-lg bg-emerald-950/80 hover:bg-emerald-800 text-emerald-300 border border-emerald-500/40 hover:border-emerald-400 transition flex items-center gap-1.5 shadow"
                  >
                    <RefreshCw size={12} />
                    <span>Cycle ({diffusionTrace.event_index || 1}/{diffusionTrace.total_events || 1})</span>
                  </button>
                </div>
                <span className="text-sky-300 font-mono text-xs font-bold px-2 py-0.5 bg-sky-900/40 rounded-lg border border-sky-700/40">
                  {diffusionTrace.edge_metadata?.edge_type ? diffusionTrace.edge_metadata.edge_type.toUpperCase() : "COWORKER"} (Weight = {diffusionTrace.edge_metadata?.effective_weight?.toFixed(3) || "0.520"})
                </span>
              </div>

              <div className="text-sm font-semibold text-white flex flex-wrap items-center gap-x-2 gap-y-1">
                <span className="text-amber-400 font-bold">{diffusionTrace.influencer?.name || "Dr. Suresh Iyer"}</span>
                <span className="text-slate-400 font-normal">persuaded</span>
                <span className="text-sky-400 font-bold">{diffusionTrace.recipient?.name || "Kavita Rao"}</span>
                <div className="inline-flex items-center gap-2 font-mono text-xs ml-2">
                  <span className="text-slate-400">Stance:</span>
                  <span className="text-slate-300 font-semibold">{Number(diffusionTrace.recipient?.pre_stance ?? 35.0).toFixed(1)}</span>
                  <span className="text-slate-500">➔</span>
                  <span className="text-white font-bold">{Number(diffusionTrace.recipient?.post_stance ?? 47.5).toFixed(1)}</span>
                  <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold text-xs border border-emerald-500/30">
                    Δ {Number(diffusionTrace.recipient?.delta ?? 12.5) >= 0 ? `+${Number(diffusionTrace.recipient?.delta ?? 12.5).toFixed(1)}` : Number(diffusionTrace.recipient?.delta ?? 12.5).toFixed(1)}
                  </span>
                </div>
              </div>

              {diffusionTrace.dialogue && (
                <p className="text-xs text-slate-200 font-mono leading-relaxed bg-slate-950/90 p-4 rounded-xl border border-slate-800 whitespace-pre-line">
                  "{diffusionTrace.dialogue}"
                </p>
              )}
            </div>
          )}

          {filteredInteractions.length > 0 ? (
            filteredInteractions.map((interaction, i) => (
              <div key={i} className="p-4 bg-slate-950 rounded-xl border border-slate-800/80 hover:border-slate-700 transition space-y-2.5">
                <div className="flex justify-between items-center text-xs">
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-0.5 bg-sky-500/10 text-sky-400 border border-sky-500/20 rounded-md font-bold text-[11px] font-mono">
                      Day {interaction.step}
                    </span>
                    <span className="font-semibold text-slate-300">
                      {interaction.agent_name_1 && interaction.agent_name_2 ? (
                        <>
                          <span className="text-sky-300">{interaction.agent_name_1}</span>
                          <span className="text-slate-500 mx-1.5 font-normal">in conversation with</span>
                          <span className="text-indigo-300">{interaction.agent_name_2}</span>
                        </>
                      ) : (
                        <span className="text-sky-400">Citizen Deliberation</span>
                      )}
                    </span>
                  </div>
                  <span className="text-slate-500 font-mono text-[11px]">#{interactions.length - i}</span>
                </div>
                <p className="text-xs text-slate-300 font-medium leading-relaxed whitespace-pre-line font-mono pl-3 border-l-2 border-slate-800">
                  {interaction.dialogue}
                </p>
              </div>
            ))
          ) : (
            <div className="flex flex-col items-center justify-center py-20 text-slate-500 text-center px-4">
              <MessageSquare size={36} className="text-slate-700 mb-3" />
              <p className="text-base font-semibold text-slate-400">
                {logSearchQuery.trim() ? "No matching dialogues found." : "No dialogues logged yet."}
              </p>
              <p className="text-xs mt-1 text-slate-600 max-w-md">
                {logSearchQuery.trim() 
                  ? "Try clearing your search query to see all logs."
                  : "Advance or play the simulation to watch citizens meet, discuss policy impacts, and influence each other's opinions."}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
