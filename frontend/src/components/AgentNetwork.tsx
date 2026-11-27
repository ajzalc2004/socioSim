import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { User, DollarSign, Activity, FileText, Share2, Users, Heart, Search, Brain } from 'lucide-react';
import { API_BASE } from '../config';
import { DEMOGRAPHIC_PERSONAS } from '../data/citizenPersonasData';
import type { CitizenPersona } from '../data/citizenPersonasData';

interface AgentState {
  agent_id: string;
  name: string;
  occupation: string;
  stress: number;
  sentiment: number;
  approval: number;
  opinion: string;
  action: string;
  is_representative: number;
  direct_impact?: string;
  affected_domains?: string[];
}

interface AgentNetworkProps {
  agents: AgentState[];
  selectedRunId: number | null;
}

export const AgentNetwork: React.FC<AgentNetworkProps> = ({ agents, selectedRunId }) => {
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);
  const [agentHistory, setAgentHistory] = useState<any>(null);
  const [memoryAudit, setMemoryAudit] = useState<any>(null);
  const [loadingMemoryAudit, setLoadingMemoryAudit] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [stanceFilter, setStanceFilter] = useState<string>("All");

  // Determine effective agent pool: live agents or rich demographic baseline personas
  const isLiveRun = agents && agents.length > 0;
  const effectiveAgents: AgentState[] = isLiveRun
    ? agents
    : DEMOGRAPHIC_PERSONAS.map(p => ({
        agent_id: p.id,
        name: p.name,
        occupation: p.occupation,
        stress: 25.0,
        sentiment: 65.0,
        approval: 50.0,
        opinion: `Demographic Baseline: As a ${p.occupation} in ${p.location}, my priorities are ${p.goals}`,
        action: `Balancing monthly household budget of ₹${p.expenses.toLocaleString()}.`,
        is_representative: 1,
        direct_impact: "Baseline",
        affected_domains: ["Daily Routine", "Finances"],
      }));

  // Default selection
  useEffect(() => {
    if (effectiveAgents.length > 0) {
      const exists = effectiveAgents.some(a => a.agent_id === selectedAgentId);
      if (!selectedAgentId || !exists) {
        const firstRep = effectiveAgents.find(a => a.is_representative === 1);
        setSelectedAgentId(firstRep ? firstRep.agent_id : effectiveAgents[0].agent_id);
      }
    }
  }, [effectiveAgents, selectedAgentId]);

  // Load history when selection changes
  useEffect(() => {
    if (selectedAgentId && selectedRunId) {
      // Fetch history details
      axios.get(`${API_BASE}/api/simulations/${selectedRunId}/agent/${selectedAgentId}`)
        .then(response => {
          setAgentHistory(response.data);
        })
        .catch(err => {
          console.error("Error fetching agent history:", err);
          setAgentHistory(null);
        });
    } else {
      setAgentHistory(null);
    }
  }, [selectedAgentId, selectedRunId]);

  // Load Memory Recall Audit breakdown for selected agent
  useEffect(() => {
    if (selectedAgentId) {
      setLoadingMemoryAudit(true);
      const url = selectedRunId
        ? `${API_BASE}/api/agent/${selectedAgentId}/memory-audit?run_id=${selectedRunId}`
        : `${API_BASE}/api/agent/${selectedAgentId}/memory-audit`;
      axios.get(url)
        .then(response => {
          setMemoryAudit(response.data);
          setLoadingMemoryAudit(false);
        })
        .catch(err => {
          console.debug("Error fetching memory audit:", err);
          setMemoryAudit(null);
          setLoadingMemoryAudit(false);
        });
    } else {
      setMemoryAudit(null);
      setLoadingMemoryAudit(false);
    }
  }, [selectedAgentId, selectedRunId]);



  const activeAgent: AgentState | null = effectiveAgents.find(a => a.agent_id === selectedAgentId) || effectiveAgents[0] || null;
  
  // Find matching demographic persona fallback
  const matchingPersona: CitizenPersona | undefined = DEMOGRAPHIC_PERSONAS.find(p => 
    p.id === selectedAgentId || 
    `agent_${p.id}` === selectedAgentId ||
    (activeAgent && p.name.toLowerCase() === activeAgent.name.toLowerCase())
  );

  // Localized profile and latest dynamic metrics fetched from the agentHistory payload or persona
  const profileData = agentHistory?.profile || (matchingPersona ? {
    agent_id: matchingPersona.id,
    name: matchingPersona.name,
    occupation: matchingPersona.occupation,
    age: matchingPersona.age,
    gender: matchingPersona.gender,
    location: matchingPersona.location,
    state: matchingPersona.state || "Kerala",
    religion: matchingPersona.religion || "Hindu",
    goals: matchingPersona.goals,
    personality: matchingPersona.personality,
    income: matchingPersona.income,
    expenses: matchingPersona.expenses,
    savings: matchingPersona.savings,
    values: matchingPersona.values || {
      personal_freedom: 0.6,
      national_security: 0.5,
      economic_growth: 0.65,
      environmental_protection: 0.5,
      education_quality: 0.7,
      social_welfare: 0.75
    },
    is_representative: 1
  } : null);

  const latestState = agentHistory?.timeline && agentHistory.timeline.length > 0 
    ? agentHistory.timeline[agentHistory.timeline.length - 1] 
    : (activeAgent ? {
        income: profileData?.income || 25000,
        expenses: profileData?.expenses || 18000,
        cash: profileData?.savings || 35000,
        stress: activeAgent.stress,
        sentiment: activeAgent.sentiment,
        approval: activeAgent.approval,
        opinion: activeAgent.opinion,
        action: activeAgent.action,
        direct_impact: activeAgent.direct_impact || "Indirectly",
        affected_domains: activeAgent.affected_domains || ["Finances", "Daily Routine"]
      } : null);

  // Filtered list of agents on the left panel
  const filteredAgents = effectiveAgents.filter(a => {
    if (a.is_representative !== 1) return false;
    
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const matchName = a.name.toLowerCase().includes(q);
      const matchOcc = a.occupation.toLowerCase().includes(q);
      if (!matchName && !matchOcc) return false;
    }

    if (stanceFilter === "Supporting" && a.approval < 55) return false;
    if (stanceFilter === "Opposing" && a.approval > 45) return false;
    if (stanceFilter === "High Stress" && a.stress < 40) return false;

    return true;
  });

  return (
    <div className="space-y-6">
      {/* Top Banner Context Notification */}
      <div className="bg-slate-900 border border-slate-800 p-4 md:p-6 rounded-2xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-lg">
        <div className="flex items-center gap-3">
          <div className="p-3 bg-sky-500/10 text-sky-400 rounded-xl shrink-0">
            <Users size={24} />
          </div>
          <div>
            <h2 className="text-xl font-bold text-white flex items-center gap-2">
              <span>Citizen Demographic Profiles & Stance Networks</span>
              <span className={`text-[10px] font-mono px-2 py-0.5 rounded-full uppercase tracking-wider font-bold ${
                isLiveRun 
                  ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' 
                  : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
              }`}>
                {isLiveRun ? `Live Simulation #Run ${selectedRunId}` : 'Demographic Baseline Catalog'}
              </span>
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              {isLiveRun 
                ? 'Inspecting real-time cognitive reasoning, social diffusion, and budget reactions from active simulation run.'
                : 'Showing 20 representative demographic archetypes with census-grounded baseline budgets, belief systems, and life goals.'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <div className="bg-slate-950 border border-slate-800 px-3 py-1.5 rounded-xl text-xs font-mono text-slate-300">
            <span className="text-slate-500">Total Society:</span> <strong className="text-white">1,000 Agents</strong>
          </div>
        </div>
      </div>

      {/* Top Section: List & Bios */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Representative Selector */}
        <div className="lg:col-span-1 p-5 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col h-[700px]">
          <div>
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Users size={18} className="text-sky-400" />
                <span>Representative Citizens ({filteredAgents.length})</span>
              </h3>
            </div>
            <p className="text-xs text-slate-400 mt-1">Key opinion leaders representing core demographic sectors</p>
          </div>

          {/* Search & Filter Bar */}
          <div className="mt-4 space-y-2">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" size={14} />
              <input
                type="text"
                placeholder="Search citizen or trade..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 pl-9 pr-3 py-2 rounded-xl text-xs text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-sky-500 font-mono"
              />
            </div>

            <div className="flex gap-1 p-1 bg-slate-950 border border-slate-800 rounded-xl text-[10px] font-bold">
              {["All", "Supporting", "Opposing", "High Stress"].map(tab => (
                <button
                  key={tab}
                  onClick={() => setStanceFilter(tab)}
                  className={`flex-1 py-1 rounded-lg transition-all ${
                    stanceFilter === tab
                      ? 'bg-sky-600 text-white shadow-sm'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {tab}
                </button>
              ))}
            </div>
          </div>
          
          <div className="flex-1 overflow-y-auto mt-3 space-y-2 pr-1">
            {filteredAgents.length === 0 ? (
              <div className="text-center py-10 text-xs text-slate-500">
                No citizens match your search filter.
              </div>
            ) : (
              filteredAgents.map((agent) => (
                <button
                  key={agent.agent_id}
                  onClick={() => setSelectedAgentId(agent.agent_id)}
                  className={`w-full p-3.5 rounded-xl border text-left flex items-center justify-between transition-all ${
                    selectedAgentId === agent.agent_id
                      ? 'bg-sky-600/15 border-sky-500 shadow-md shadow-sky-950/20 ring-1 ring-sky-500/40'
                      : 'bg-slate-950 border-slate-850 hover:bg-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div className="min-w-0 pr-2">
                    <h4 className="text-sm font-bold text-white truncate">{agent.name}</h4>
                    <p className="text-xs text-slate-400 mt-0.5 truncate">{agent.occupation}</p>
                  </div>
                  <div className="text-right border-l border-slate-800 pl-3 shrink-0">
                    <div className="text-[9px] text-slate-500 font-bold uppercase tracking-wider">Approval</div>
                    <div className={`text-xs font-bold font-mono ${
                      agent.approval >= 55 ? 'text-emerald-400' :
                      agent.approval <= 45 ? 'text-rose-400' : 'text-amber-400'
                    }`}>
                      {agent.approval.toFixed(0)}%
                    </div>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Right: Detailed Stance Panel */}
        <div className="lg:col-span-2 space-y-6">
          {activeAgent ? (
            <>
              {/* Header Bio */}
              <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg relative overflow-hidden">
                <div className="flex flex-col md:flex-row justify-between items-start gap-4">
                  <div className="flex items-center gap-4">
                    <div className="p-4 bg-sky-500/10 text-sky-400 rounded-2xl border border-sky-500/20">
                      <User size={36} />
                    </div>
                    <div>
                      <h3 className="text-xl md:text-2xl font-bold text-white">{profileData?.name || activeAgent.name}</h3>
                      <p className="text-sm font-semibold text-sky-400">{profileData?.occupation || activeAgent.occupation}</p>
                      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400 mt-2 font-mono">
                        {profileData?.age ? <span>Age: <strong className="text-slate-200">{profileData.age}</strong></span> : null}
                        {profileData?.gender ? <span>Gender: <strong className="text-slate-200">{profileData.gender}</strong></span> : null}
                        {profileData?.state ? <span>State: <strong className="text-slate-200">{profileData.state}</strong></span> : null}
                        {profileData?.religion ? <span>Culture: <strong className="text-slate-200">{profileData.religion}</strong></span> : null}
                        {profileData?.location ? <span>Location: <strong className="text-slate-200">{profileData.location}</strong></span> : null}
                      </div>
                    </div>
                  </div>
                  
                  <div className="bg-slate-950 border border-slate-800 px-4 py-2.5 rounded-xl text-xs space-y-0.5 w-full md:w-auto font-mono">
                    <div className="text-slate-500 text-[10px] font-bold uppercase tracking-wider">Agent Node ID</div>
                    <div className="font-bold text-sky-400">{selectedAgentId}</div>
                  </div>
                </div>

                {profileData && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6 pt-6 border-t border-slate-800 text-xs">
                    <div className="bg-slate-950 p-3.5 rounded-xl border border-slate-850">
                      <span className="text-slate-400 font-bold block uppercase tracking-wider text-[10px]">Primary Life Concerns</span>
                      <p className="text-slate-200 mt-1.5 leading-relaxed font-mono">{profileData.goals}</p>
                    </div>
                    <div className="bg-slate-950 p-3.5 rounded-xl border border-slate-850">
                      <span className="text-slate-400 font-bold block uppercase tracking-wider text-[10px]">Demographic Mindset & Behavior</span>
                      <p className="text-slate-200 mt-1.5 leading-relaxed font-mono">{profileData.personality}</p>
                    </div>
                  </div>
                )}
              </div>

              {/* Cognitive & Budgets Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-4">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <DollarSign size={16} className="text-emerald-400" />
                    <span>Household Monthly Budget</span>
                  </h4>
                  
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div className="p-3 bg-slate-950 rounded-xl border border-slate-800">
                      <span className="text-[10px] text-slate-500 block uppercase font-bold tracking-wider">Income</span>
                      <span className="text-xs md:text-sm font-bold text-white font-mono">₹{Math.round(latestState?.income ?? profileData?.income ?? 0).toLocaleString()}</span>
                    </div>
                    <div className="p-3 bg-slate-950 rounded-xl border border-slate-800">
                      <span className="text-[10px] text-slate-500 block uppercase font-bold tracking-wider">Expenses</span>
                      <span className="text-xs md:text-sm font-bold text-white font-mono">₹{Math.round(latestState?.expenses ?? profileData?.expenses ?? 0).toLocaleString()}</span>
                    </div>
                    <div className="p-3 bg-slate-950 rounded-xl border border-slate-800">
                      <span className="text-[10px] text-slate-500 block uppercase font-bold tracking-wider">Savings Share</span>
                      <span className="text-xs md:text-sm font-bold text-white font-mono">₹{Math.round(latestState?.cash ?? profileData?.savings ?? 0).toLocaleString()}</span>
                    </div>
                  </div>

                  <div className="flex justify-between text-xs pt-1 border-t border-slate-800/80">
                    <span className="text-slate-400">Monthly Net Savings Buffer:</span>
                    <span className={`font-bold font-mono ${((latestState?.income ?? profileData?.income ?? 0) - (latestState?.expenses ?? profileData?.expenses ?? 0)) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      ₹{Math.round((latestState?.income ?? profileData?.income ?? 0) - (latestState?.expenses ?? profileData?.expenses ?? 0)).toLocaleString()} / month
                    </span>
                  </div>
                </div>

                <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-3">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <Activity size={16} className="text-sky-400" />
                    <span>Current Sentiment & Stress Indices</span>
                  </h4>
                  
                  <div className="space-y-3.5 text-xs pt-1">
                    <div>
                      <div className="flex justify-between mb-1.5 font-mono">
                        <span className="text-slate-400 font-medium">Policy Approval Stance</span>
                        <span className="font-bold text-sky-400">{(latestState?.approval ?? activeAgent.approval).toFixed(1)}%</span>
                      </div>
                      <div className="w-full bg-slate-950 h-2.5 rounded-full overflow-hidden border border-slate-800">
                        <div 
                          className="bg-gradient-to-r from-sky-500 to-indigo-500 h-full transition-all duration-500" 
                          style={{ width: `${Math.max(5, Math.min(100, latestState?.approval ?? activeAgent.approval))}%` }}
                        />
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between mb-1.5 font-mono">
                        <span className="text-slate-400 font-medium">Economic Anxiety / Stress</span>
                        <span className="font-bold text-rose-400">{(latestState?.stress ?? activeAgent.stress).toFixed(1)}%</span>
                      </div>
                      <div className="w-full bg-slate-950 h-2.5 rounded-full overflow-hidden border border-slate-800">
                        <div 
                          className="bg-gradient-to-r from-amber-500 to-rose-500 h-full transition-all duration-500" 
                          style={{ width: `${Math.max(5, Math.min(100, latestState?.stress ?? activeAgent.stress))}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Cognitive Reasoning Internal State */}
              {latestState && (
                <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-4">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <Share2 size={16} className="text-sky-400" />
                    <span>Cognitive Reasoning & Affected Domains</span>
                  </h4>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                    <div className="p-4 bg-slate-950 rounded-xl border border-slate-850 space-y-1">
                      <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block">Direct Impact Level</span>
                      <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold inline-block mt-1 ${
                        latestState.direct_impact === "Directly" || latestState.direct_impact === "High" ? "bg-rose-500/10 text-rose-400 border border-rose-500/20" :
                        latestState.direct_impact === "Indirectly" || latestState.direct_impact === "Medium" ? "bg-amber-500/10 text-amber-400 border border-amber-500/20" :
                        "bg-sky-500/10 text-sky-400 border border-sky-500/20"
                      }`}>
                        {latestState.direct_impact || "Indirectly"}
                      </span>
                    </div>

                    <div className="p-4 bg-slate-950 rounded-xl border border-slate-850 space-y-2">
                      <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block">Affected Life Domains</span>
                      <div className="flex flex-wrap gap-1.5 mt-1">
                        {latestState.affected_domains && latestState.affected_domains.length > 0 ? (
                          latestState.affected_domains.map((dom: string, i: number) => (
                            <span key={i} className="px-2 py-0.5 rounded bg-sky-950/40 text-sky-400 border border-sky-900/30 font-semibold text-[10px] font-mono">
                              {dom}
                            </span>
                          ))
                        ) : (
                          <span className="text-slate-500 text-[10px] italic">Daily Routine, General Livelihood</span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Internal Belief System Values Card */}
              {profileData && profileData.values && Object.keys(profileData.values).length > 0 && (
                <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-4">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <Heart size={16} className="text-rose-400" />
                    <span>Internal Belief System (Values Priorities)</span>
                  </h4>
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-xs">
                    {Object.entries(profileData.values).map(([valKey, valWeight]: [string, any]) => {
                      const formattedName = valKey.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
                      return (
                        <div key={valKey} className="p-3 bg-slate-950 rounded-xl border border-slate-850 space-y-1.5">
                          <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block leading-tight">{formattedName}</span>
                          <div className="flex justify-between items-center mt-1">
                            <span className="font-bold text-white font-mono">{(Number(valWeight) * 100).toFixed(0)}%</span>
                            <span className={`w-2.5 h-2.5 rounded-full ${
                              valWeight >= 0.8 ? "bg-emerald-500 shadow shadow-emerald-500/50" :
                              valWeight >= 0.6 ? "bg-sky-500 shadow shadow-sky-500/50" :
                              valWeight >= 0.4 ? "bg-amber-500 shadow shadow-amber-500/50" :
                              "bg-slate-500"
                            }`} />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Character Opinion Statement & Reflection */}
              {latestState?.opinion && (
                <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-4">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <FileText size={16} className="text-sky-400" />
                    <span>Citizen Perspective & Action Reflection</span>
                  </h4>
                  <div className="p-4 bg-slate-950 border border-slate-850 rounded-xl space-y-3">
                    <div>
                      <div className="text-[10px] text-sky-400 font-bold uppercase tracking-wider mb-1 font-mono">Opinion Statement</div>
                      <p className="text-sm text-slate-200 font-mono leading-relaxed">"{latestState.opinion}"</p>
                    </div>
                    {latestState.action && (
                      <div className="border-t border-slate-900 pt-3">
                        <div className="text-[10px] text-emerald-400 font-bold uppercase tracking-wider mb-1 font-mono">Planned Action</div>
                        <p className="text-sm text-slate-200 font-mono">"{latestState.action}"</p>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Memory Recall Stream Card (Graph-Aware Vector Memory Substrate) */}
              <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-4">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-slate-800 pb-3">
                  <div>
                    <h4 className="text-sm font-bold text-white flex items-center gap-2">
                      <Brain size={18} className="text-emerald-400" />
                      <span>Memory Recall Stream (Vector + Graph Substrate)</span>
                    </h4>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Auditable scoring: semantic relevance, recency decay, importance, and social network proximity
                    </p>
                  </div>
                  {memoryAudit && (
                    <div className="flex items-center gap-2">
                      <span className="px-2.5 py-1 rounded-full bg-slate-950 border border-slate-800 text-[11px] font-mono text-slate-300">
                        Evaluated: <strong className="text-sky-400">{memoryAudit.evaluated_memories_count || 0}</strong>
                      </span>
                    </div>
                  )}
                </div>

                {loadingMemoryAudit ? (
                  <div className="p-6 text-center text-xs text-slate-500 font-mono">
                    Querying graph-aware vector memory substrate...
                  </div>
                ) : memoryAudit?.retrieved_memories && memoryAudit.retrieved_memories.length > 0 ? (
                  <div className="space-y-4">
                    {memoryAudit.retrieved_memories.map((mem: any, idx: number) => {
                      const isDirect = mem.provenance === "DIRECT_OBSERVATION";
                      const breakdown = mem.score_breakdown || {};
                      return (
                        <div key={idx} className="p-4 bg-slate-950 rounded-xl border border-slate-800/90 space-y-3">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="flex items-center gap-2">
                              <span className="text-slate-500 font-mono text-xs font-bold">#{idx + 1}</span>
                              <span
                                className={`px-2 py-0.5 rounded text-[10px] font-bold tracking-wider font-mono uppercase ${
                                  isDirect
                                    ? "bg-emerald-950/70 text-emerald-400 border border-emerald-500/30"
                                    : "bg-amber-950/70 text-amber-400 border border-amber-500/30"
                                }`}
                              >
                                [{mem.provenance}]
                              </span>
                            </div>
                            <div className="flex items-center gap-2 font-mono text-xs">
                              <span className="text-slate-400 text-[11px]">Composite Score:</span>
                              <span className="px-2 py-0.5 rounded bg-sky-950/60 text-sky-400 border border-sky-800/40 font-bold">
                                {Number(mem.composite_score || 0).toFixed(3)}
                              </span>
                            </div>
                          </div>

                          <p className="text-xs text-slate-200 font-mono leading-relaxed bg-slate-900/60 p-3 rounded-lg border border-slate-800/60">
                            "{mem.text_content}"
                          </p>

                          {/* 4 Score Component Bars */}
                          <div className="grid grid-cols-2 md:grid-cols-4 gap-2.5 pt-1 text-[10px] font-mono">
                            <div className="p-2 bg-slate-900/80 rounded-lg border border-slate-800/80 space-y-1">
                              <div className="flex justify-between text-slate-400">
                                <span>Semantic Rel</span>
                                <span className="font-bold text-sky-300">{(Number(breakdown.semantic_rel || 0) * 100).toFixed(0)}%</span>
                              </div>
                              <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden border border-slate-800">
                                <div className="bg-sky-400 h-full rounded-full" style={{ width: `${Math.min(100, Math.max(0, Number(breakdown.semantic_rel || 0) * 100))}%` }}></div>
                              </div>
                            </div>

                            <div className="p-2 bg-slate-900/80 rounded-lg border border-slate-800/80 space-y-1">
                              <div className="flex justify-between text-slate-400">
                                <span>Recency Decay</span>
                                <span className="font-bold text-amber-300">{(Number(breakdown.recency_decay || 0) * 100).toFixed(0)}%</span>
                              </div>
                              <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden border border-slate-800">
                                <div className="bg-amber-400 h-full rounded-full" style={{ width: `${Math.min(100, Math.max(0, Number(breakdown.recency_decay || 0) * 100))}%` }}></div>
                              </div>
                            </div>

                            <div className="p-2 bg-slate-900/80 rounded-lg border border-slate-800/80 space-y-1">
                              <div className="flex justify-between text-slate-400">
                                <span>Importance</span>
                                <span className="font-bold text-rose-300">{(Number(breakdown.importance || 0) * 100).toFixed(0)}%</span>
                              </div>
                              <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden border border-slate-800">
                                <div className="bg-rose-400 h-full rounded-full" style={{ width: `${Math.min(100, Math.max(0, Number(breakdown.importance || 0) * 100))}%` }}></div>
                              </div>
                            </div>

                            <div className="p-2 bg-slate-900/80 rounded-lg border border-slate-800/80 space-y-1">
                              <div className="flex justify-between text-slate-400">
                                <span>Graph Prox</span>
                                <span className="font-bold text-emerald-300">
                                  {(Number(breakdown.graph_proximity || 0) * 100).toFixed(0)}% {breakdown.geodesic_distance !== undefined ? `(d=${breakdown.geodesic_distance})` : ''}
                                </span>
                              </div>
                              <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden border border-slate-800">
                                <div className="bg-emerald-400 h-full rounded-full" style={{ width: `${Math.min(100, Math.max(0, Number(breakdown.graph_proximity || 0) * 100))}%` }}></div>
                              </div>
                            </div>
                          </div>
                        </div>
                      );
                    })}


                  </div>
                ) : (
                  <div className="p-4 bg-slate-950 rounded-xl border border-slate-850 text-xs text-slate-500 font-mono text-center">
                    No memories retrieved for this agent context.
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="flex items-center justify-center p-12 bg-slate-900 border border-slate-800 rounded-2xl h-80 text-slate-500">
              Select an agent from the left panel to inspect their detailed profile.
            </div>
          )}
        </div>
      </div>

    </div>
  );
};

