import React from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';
import { Play, Pause, ChevronRight, TrendingUp, AlertTriangle, Users, Heart, Zap, RotateCcw } from 'lucide-react';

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
  agents: AgentState[];
  interactions: Interaction[];
  isSimulating: boolean;
  onStartSimulation: () => void;
  onPauseSimulation: () => void;
  onStepSimulation: () => void;
  onResetSimulation: () => void;
  onInjectCrisis: (type: string, desc: string) => void;
  activePolicyName: string;
  activePolicyParams: any;
  policyAnalysis: any;
}

export const Dashboard: React.FC<DashboardProps> = ({
  metrics,
  agents,
  interactions,
  isSimulating,
  onStartSimulation,
  onPauseSimulation,
  onStepSimulation,
  onResetSimulation,
  onInjectCrisis,
  activePolicyName,
  activePolicyParams,
  policyAnalysis
}) => {
  const [crisisType, setCrisisType] = React.useState("terrorist_attack");
  const [crisisDesc, setCrisisDesc] = React.useState("A coordinated security threat strikes local metropolitan markets, triggering lockdown protocols.");

  const handleCrisisTypeChange = (type: string) => {
    setCrisisType(type);
    if (type === "terrorist_attack") {
      setCrisisDesc("A coordinated security threat strikes local metropolitan markets, triggering lockdown protocols.");
    } else if (type === "exam_leak") {
      setCrisisDesc("Massive leakage of state exams is uncovered, triggering public outcry and student protests.");
    } else if (type === "natural_disaster") {
      setCrisisDesc("Extreme monsoon rainfall triggers flood damage in residential hamlets, washing away crops and assets.");
    } else {
      setCrisisDesc("Enter custom crisis text here...");
    }
  };

  const handleInject = () => {
    if (crisisDesc.trim()) {
      onInjectCrisis(crisisType, crisisDesc);
    }
  };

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

      {/* Main Panel: Charts & Feed */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Charts: 2/3 width */}
        <div className="lg:col-span-2 p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col justify-between">
          <div>
            <h3 className="text-lg font-bold text-white">Societal Macro Trends</h3>
            <p className="text-xs text-slate-400 mt-1">Timeline representation of simulation parameters</p>
          </div>
          
          <div className="h-80 w-full mt-6">
            {metrics.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={metrics} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="step" stroke="#94a3b8" tickFormatter={(tick) => `Day ${tick}`} />
                  <YAxis stroke="#94a3b8" domain={[0, 100]} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }} />
                  <Legend verticalAlign="top" height={36} />
                  <Line type="monotone" dataKey="approval_rate" name="Approval" stroke="#0284c7" strokeWidth={2.5} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                  <Line type="monotone" dataKey="economic_stress" name="Stress" stroke="#f43f5e" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="compliance_rate" name="Compliance" stroke="#10b981" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="social_trust" name="Social Trust" stroke="#8b5cf6" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-full text-slate-500">
                Start simulation to populate metrics charts.
              </div>
            )}
          </div>
        </div>

        {/* Live Logs: 1/3 width */}
        <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col h-[460px]">
          <div>
            <h3 className="text-lg font-bold text-white">Simulation Log Feed</h3>
            <p className="text-xs text-slate-400 mt-1">Real-time interactions and agent dialogues</p>
          </div>
          
          <div className="flex-1 overflow-y-auto mt-6 space-y-4 pr-1">
            {interactions.length > 0 ? (
              interactions.map((interaction, i) => (
                <div key={i} className="p-3 bg-slate-950 rounded-xl border border-slate-800/80 space-y-2">
                  <div className="flex justify-between items-center text-xs">
                    <span className="font-semibold text-sky-400">Day {interaction.step} — Discussion</span>
                    <span className="text-slate-500 font-mono">#{interactions.length - i}</span>
                  </div>
                  <p className="text-xs text-slate-300 font-medium leading-relaxed whitespace-pre-line font-mono">
                    {interaction.dialogue}
                  </p>
                </div>
              ))
            ) : (
              <div className="flex flex-col items-center justify-center h-full text-slate-500 text-center px-4">
                <p className="text-sm">No dialogues logged yet.</p>
                <p className="text-xs mt-1 text-slate-600">Advance the simulation days to trigger social meetings and agent discussions.</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Crisis / Shock Event Injector */}
      <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg">
        <div className="mb-4">
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <Zap size={20} className="text-amber-500 animate-pulse" />
            <span>Crisis & Shock Event Injector</span>
          </h3>
          <p className="text-xs text-slate-400 mt-1">Inject a sudden societal shock event to stress-test your policy's resilience.</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-4">
          {/* Select Preset */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Select Crisis Type</label>
            <select
              value={crisisType}
              onChange={(e) => handleCrisisTypeChange(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 px-3 py-2.5 rounded-xl text-xs text-slate-200 focus:outline-none focus:border-sky-500 font-mono"
            >
              <option value="terrorist_attack">Terrorist Attack (Security threat)</option>
              <option value="exam_leak">Exam Paper Leakage (Institutional trust failure)</option>
              <option value="natural_disaster">Natural Disaster (Economic damage flood)</option>
              <option value="custom">Custom Crisis Event (Text-described shock)</option>
            </select>
          </div>

          {/* Description / Custom text */}
          <div className="md:col-span-2 space-y-2 flex flex-col justify-end">
            <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Crisis Description / Context</label>
            <div className="flex gap-3">
              <input
                type="text"
                disabled={crisisType !== "custom"}
                value={crisisDesc}
                onChange={(e) => setCrisisDesc(e.target.value)}
                className="flex-1 bg-slate-950 border border-slate-805 px-4 py-2.5 rounded-xl text-xs text-slate-200 focus:outline-none focus:border-sky-500 font-mono disabled:opacity-50"
              />
              <button
                onClick={handleInject}
                className="px-5 py-2.5 bg-amber-600 hover:bg-amber-500 text-white text-xs font-bold rounded-xl transition-all shadow-md active:scale-95 whitespace-nowrap"
              >
                Inject Shock
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Agents Snapshot Grid */}
      <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg">
        <div className="mb-4">
          <h3 className="text-lg font-bold text-white">Citizen Quick Panel</h3>
          <p className="text-xs text-slate-400 mt-1">Snapshot of current agent stress and approval stances</p>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {agents.slice(0, 6).map((agent) => (
            <div key={agent.agent_id} className="p-4 bg-slate-950 rounded-xl border border-slate-800 flex items-start gap-4">
              <div className="flex-1 min-w-0">
                <h4 className="text-sm font-bold text-white truncate">{agent.name}</h4>
                <p className="text-xs text-slate-400 truncate">{agent.occupation}</p>
                <p className="text-xs text-slate-300 italic mt-2 line-clamp-2">"{agent.opinion}"</p>
              </div>
              <div className="flex flex-col gap-2 text-right">
                <div className="text-xs">
                  <span className="text-slate-400 mr-1">Stress:</span>
                  <span className={`font-semibold font-mono ${agent.stress > 60 ? 'text-rose-400' : 'text-emerald-400'}`}>
                    {agent.stress.toFixed(0)}%
                  </span>
                </div>
                <div className="text-xs">
                  <span className="text-slate-400 mr-1">Approve:</span>
                  <span className={`font-semibold font-mono ${agent.approval > 50 ? 'text-sky-400' : 'text-slate-400'}`}>
                    {agent.approval.toFixed(0)}%
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
