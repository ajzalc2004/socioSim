import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { User, DollarSign, Activity, FileText, Share2, Users, Briefcase, Heart } from 'lucide-react';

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

interface EgoNode {
  id: string;
  name: string;
  occupation: string;
  stress: number;
  approval: number;
  is_representative: number;
}

interface EgoEdge {
  source: string;
  target: string;
  type: string;
}

interface EgoNetworkData {
  ego: EgoNode;
  nodes: EgoNode[];
  edges: EgoEdge[];
}

export const AgentNetwork: React.FC<AgentNetworkProps> = ({ agents, selectedRunId }) => {
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);
  const [agentHistory, setAgentHistory] = useState<any>(null);
  const [egoData, setEgoData] = useState<EgoNetworkData | null>(null);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [loadingEgo, setLoadingEgo] = useState(false);
  const [occupationStats, setOccupationStats] = useState<any[]>([]);

  // Default selection
  useEffect(() => {
    // Select the first representative agent
    const reps = agents.filter(a => a.is_representative === 1);
    if (reps.length > 0 && !selectedAgentId) {
      setSelectedAgentId(reps[0].agent_id);
    } else if (agents.length > 0 && !selectedAgentId) {
      setSelectedAgentId(agents[0].agent_id);
    }
  }, [agents]);

  // Load history and Ego network when selection changes
  useEffect(() => {
    if (selectedAgentId && selectedRunId) {
      setLoadingHistory(true);
      setLoadingEgo(true);
      
      // Fetch history details
      axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/agent/${selectedAgentId}`)
        .then(response => {
          setAgentHistory(response.data);
          setLoadingHistory(false);
        })
        .catch(err => {
          console.error(err);
          setLoadingHistory(false);
        });

      // Fetch ego network
      axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/agent/${selectedAgentId}/ego`)
        .then(response => {
          setEgoData(response.data);
          setLoadingEgo(false);
        })
        .catch(err => {
          console.error(err);
          setLoadingEgo(false);
        });
    }
  }, [selectedAgentId, selectedRunId]);

  // Compute Occupation aggregates across all 1000 agents
  useEffect(() => {
    if (selectedRunId) {
      axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/agents`)
        .then(response => {
          const allAgents: AgentState[] = response.data;
          
          // Group by occupation
          const groups: { [key: string]: { count: number; sum_app: number; sum_stress: number } } = {};
          allAgents.forEach(a => {
            // Simplify occupation titles for readability
            let occ = a.occupation;
            if (occ.includes("Farmer")) occ = "Farmer";
            else if (occ.includes("Teacher")) occ = "Teacher";
            else if (occ.includes("Driver")) occ = "Auto Driver";
            else if (occ.includes("IT")) occ = "IT Engineer";
            else if (occ.includes("Worker")) occ = "Construction Worker";
            else if (occ.includes("Startup")) occ = "Founder";
            else if (occ.includes("Tailoring") || occ.includes("Tailor")) occ = "Tailor";
            else if (occ.includes("Pensioner") || occ.includes("Post Office")) occ = "Pensioner";
            else if (occ.includes("Student")) occ = "Student";
            else if (occ.includes("Delivery")) occ = "Delivery Partner";
            else if (occ.includes("Domestic")) occ = "Domestic Help";
            
            if (!groups[occ]) {
              groups[occ] = { count: 0, sum_app: 0, sum_stress: 0 };
            }
            groups[occ].count += 1;
            groups[occ].sum_app += a.approval;
            groups[occ].sum_stress += a.stress;
          });
          
          const stats = Object.keys(groups).map(k => ({
            name: k,
            count: groups[k].count,
            approval: Math.round(groups[k].sum_app / groups[k].count),
            stress: Math.round(groups[k].sum_stress / groups[k].count)
          }));
          
          setOccupationStats(stats.sort((a, b) => b.stress - a.stress));
        })
        .catch(err => console.error(err));
    }
  }, [selectedRunId, agents]);

  const activeAgent = agents.find(a => a.agent_id === selectedAgentId) || (egoData ? egoData.ego : null);
  
  // Localized profile and latest dynamic metrics fetched from the agentHistory payload
  const profileData = agentHistory?.profile || null;
  const latestState = agentHistory?.timeline && agentHistory.timeline.length > 0 
    ? agentHistory.timeline[agentHistory.timeline.length - 1] 
    : null;

  // SVG Ego Network Generator Constants
  const width = 500;
  const height = 400;
  const cx = width / 2;
  const cy = height / 2;

  // Position nodes radially
  const getRadialNodes = () => {
    if (!egoData || egoData.nodes.length === 0) return [];
    
    const nodes = [...egoData.nodes];
    const egoNode = nodes.find(n => n.id === selectedAgentId);
    const neighbors = nodes.filter(n => n.id !== selectedAgentId);
    
    const positionedNodes = [];
    
    // 1. Center Ego node
    if (egoNode) {
      positionedNodes.push({
        ...egoNode,
        x: cx,
        y: cy,
        r: 22,
        color: '#0ea5e9' // sky-500
      });
    }
    
    // 2. Position outer neighbors
    const count = neighbors.length;
    const radius = 130;
    
    neighbors.forEach((node, idx) => {
      const angle = (idx * 2 * Math.PI) / count;
      const x = cx + radius * Math.cos(angle);
      const y = cy + radius * Math.sin(angle);
      
      // Stance color
      let color = '#94a3b8'; // grey
      if (node.approval > 65) color = '#10b981'; // green-500
      else if (node.approval < 35) color = '#ef4444'; // red-500
      
      positionedNodes.push({
        ...node,
        x,
        y,
        r: node.is_representative ? 15 : 10,
        color
      });
    });
    
    return positionedNodes;
  };

  const getRelationColor = (type: string) => {
    switch (type) {
      case 'family': return '#22c55e'; // green-500
      case 'friend': return '#eab308'; // yellow-500
      case 'coworker': return '#3b82f6'; // blue-500
      case 'union': return '#a855f7'; // purple-500
      default: return '#64748b';
    }
  };

  const positionedNodes = getRadialNodes();
  const nodeMap = new Map(positionedNodes.map(n => [n.id, n]));

  return (
    <div className="space-y-6">
      {/* Top Section: List & Bios */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Representative Selector */}
        <div className="lg:col-span-1 p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col h-[650px]">
          <div>
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <Users size={18} className="text-sky-400" />
              <span>Key Citizens (Reps)</span>
            </h3>
            <p className="text-xs text-slate-400 mt-1">Select an opinion leader to view their social networks</p>
          </div>
          
          <div className="flex-1 overflow-y-auto mt-6 space-y-2 pr-1">
            {agents.filter(a => a.is_representative === 1).map((agent) => (
              <button
                key={agent.agent_id}
                onClick={() => setSelectedAgentId(agent.agent_id)}
                className={`w-full p-4 rounded-xl border text-left flex items-center justify-between transition-all ${
                  selectedAgentId === agent.agent_id
                    ? 'bg-sky-600/10 border-sky-500 shadow-md shadow-sky-950/20'
                    : 'bg-slate-950 border-slate-850 hover:bg-slate-800 hover:border-slate-700'
                }`}
              >
                <div>
                  <h4 className="text-sm font-bold text-white">{agent.name}</h4>
                  <p className="text-xs text-slate-400 mt-0.5">{agent.occupation}</p>
                </div>
                <div className="text-right border-l border-slate-800 pl-3">
                  <div className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Approval</div>
                  <div className="text-xs font-bold text-sky-400 font-mono">
                    {agent.approval.toFixed(0)}%
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Right: Detailed Stance Panel */}
        <div className="lg:col-span-2 space-y-6">
          {activeAgent ? (
            <>
              {/* Header Bio */}
              <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg">
                <div className="flex flex-col md:flex-row justify-between items-start gap-4">
                  <div className="flex items-center gap-4">
                    <div className="p-4 bg-sky-500/10 text-sky-400 rounded-2xl">
                      <User size={32} />
                    </div>
                    <div>
                      <h3 className="text-xl font-bold text-white">{profileData?.name || activeAgent.name}</h3>
                      <p className="text-sm text-sky-400">{profileData?.occupation || activeAgent.occupation}</p>
                      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400 mt-2">
                        {profileData?.age ? <span>Age: <strong className="text-slate-200">{profileData.age}</strong></span> : null}
                        {profileData?.gender ? <span>Gender: <strong className="text-slate-200">{profileData.gender}</strong></span> : null}
                        {profileData?.state ? <span>State: <strong className="text-slate-200">{profileData.state}</strong></span> : null}
                        {profileData?.religion ? <span>Religion: <strong className="text-slate-200">{profileData.religion}</strong></span> : null}
                        {profileData?.location ? <span>Ward: <strong className="text-slate-200">{profileData.location}</strong></span> : null}
                      </div>
                    </div>
                  </div>
                  
                  <div className="bg-slate-950 border border-slate-800 px-4 py-3 rounded-xl text-xs space-y-1 w-full md:w-auto font-mono">
                    <div className="text-slate-500 font-medium">Agent Network Code</div>
                    <div className="font-bold text-sky-400">{selectedAgentId}</div>
                  </div>
                </div>

                {profileData && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6 pt-6 border-t border-slate-800 text-xs">
                    <div>
                      <span className="text-slate-500 font-bold block uppercase tracking-wider">Primary Concerns</span>
                      <p className="text-slate-300 mt-1 leading-relaxed">{profileData.goals}</p>
                    </div>
                    <div>
                      <span className="text-slate-500 font-bold block uppercase tracking-wider">Demographic Personality</span>
                      <p className="text-slate-300 mt-1 leading-relaxed">{profileData.personality}</p>
                    </div>
                  </div>
                )}
              </div>

              {/* Cognitive & Budgets Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-4">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <DollarSign size={16} className="text-emerald-400" />
                    <span>Family Budget Pool</span>
                  </h4>
                  
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div className="p-3 bg-slate-950 rounded-xl border border-slate-800">
                      <span className="text-[10px] text-slate-500 block uppercase font-bold tracking-wider">Income</span>
                      <span className="text-sm font-bold text-white font-mono">₹{latestState?.income ?? profileData?.income ?? 0}</span>
                    </div>
                    <div className="p-3 bg-slate-950 rounded-xl border border-slate-800">
                      <span className="text-[10px] text-slate-500 block uppercase font-bold tracking-wider">Expenses</span>
                      <span className="text-sm font-bold text-white font-mono">₹{latestState?.expenses ?? profileData?.expenses ?? 0}</span>
                    </div>
                    <div className="p-3 bg-slate-950 rounded-xl border border-slate-800">
                      <span className="text-[10px] text-slate-500 block uppercase font-bold tracking-wider">Savings Share</span>
                      <span className="text-sm font-bold text-white font-mono">₹{latestState?.cash ?? profileData?.savings ?? 0}</span>
                    </div>
                  </div>

                  <div className="flex justify-between text-xs pt-2">
                    <span className="text-slate-400">Net Household Savings flow:</span>
                    <span className={`font-bold font-mono ${((latestState?.income ?? 0) - (latestState?.expenses ?? 0)) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      ₹{((latestState?.income ?? 0) - (latestState?.expenses ?? 0)).toFixed(2)} / month
                    </span>
                  </div>
                </div>

                <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-3">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <Activity size={16} className="text-sky-400" />
                    <span>State Indices</span>
                  </h4>
                  
                  <div className="space-y-3 text-xs">
                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-slate-400 font-medium">Policy Approval</span>
                        <span className="font-bold text-sky-400 font-mono">{(latestState?.approval ?? activeAgent.approval).toFixed(0)}%</span>
                      </div>
                      <div className="w-full bg-slate-950 h-2 rounded-full overflow-hidden">
                        <div className="bg-sky-500 h-full transition-all" style={{ width: `${latestState?.approval ?? activeAgent.approval}%` }}></div>
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-slate-400 font-medium">Stress Level</span>
                        <span className="font-bold text-rose-400 font-mono">{(latestState?.stress ?? activeAgent.stress).toFixed(0)}%</span>
                      </div>
                      <div className="w-full bg-slate-950 h-2 rounded-full overflow-hidden">
                        <div className="bg-rose-500 h-full transition-all" style={{ width: `${latestState?.stress ?? activeAgent.stress}%` }}></div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Cognitive Reasoning Internal State */}
              {latestState && (latestState.direct_impact || latestState.affected_domains) && (
                <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-4">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <Share2 size={16} className="text-sky-400" />
                    <span>Cognitive Reasoning Stance</span>
                  </h4>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                    <div className="p-4 bg-slate-950 rounded-xl border border-slate-850 space-y-1">
                      <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block">Direct Impact Level</span>
                      <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold inline-block mt-1 ${
                        latestState.direct_impact === "High" ? "bg-rose-500/10 text-rose-400 border border-rose-500/20" :
                        latestState.direct_impact === "Medium" ? "bg-amber-500/10 text-amber-400 border border-amber-500/20" :
                        latestState.direct_impact === "Low" ? "bg-yellow-500/10 text-yellow-400 border border-yellow-500/20" :
                        "bg-slate-800 text-slate-400"
                      }`}>
                        {latestState.direct_impact || "None"}
                      </span>
                    </div>

                    <div className="p-4 bg-slate-950 rounded-xl border border-slate-850 space-y-2">
                      <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block">Affected Life Domains</span>
                      <div className="flex flex-wrap gap-1.5 mt-1">
                        {latestState.affected_domains && latestState.affected_domains.length > 0 ? (
                          latestState.affected_domains.map((dom: string, i: number) => (
                            <span key={i} className="px-2 py-0.5 rounded bg-sky-950/40 text-sky-400 border border-sky-900/30 font-semibold text-[10px]">
                              {dom}
                            </span>
                          ))
                        ) : (
                          <span className="text-slate-600 italic">No specific domains flagged</span>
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
                    <Heart size={16} className="text-rose-450 text-rose-400" />
                    <span>Internal Belief System (Values Priorities)</span>
                  </h4>
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-xs">
                    {Object.entries(profileData.values).map(([valKey, valWeight]: [string, any]) => {
                      const formattedName = valKey.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
                      return (
                        <div key={valKey} className="p-3 bg-slate-950 rounded-xl border border-slate-850 space-y-1">
                          <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block leading-tight">{formattedName}</span>
                          <div className="flex justify-between items-center mt-1">
                            <span className="font-bold text-white font-mono">{(valWeight * 100).toFixed(0)}%</span>
                            <span className={`w-2 h-2 rounded-full ${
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

              {/* Render Opinion if available */}
              {latestState?.opinion && (
                <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg space-y-4">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <FileText size={16} className="text-sky-400" />
                    <span>Diary Reflection</span>
                  </h4>
                  <div className="p-4 bg-slate-950 border border-slate-850 rounded-xl space-y-3">
                    <div>
                      <div className="text-[10px] text-sky-400 font-bold uppercase tracking-wider mb-1 font-mono">Opinion Statement</div>
                      <p className="text-sm text-slate-200 font-mono leading-relaxed">"{latestState.opinion}"</p>
                    </div>
                    {latestState.action && (
                      <div className="border-t border-slate-900 pt-3">
                        <div className="text-[10px] text-emerald-400 font-bold uppercase tracking-wider mb-1 font-mono">Action Plan</div>
                        <p className="text-sm text-slate-200 font-mono">"{latestState.action}"</p>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="flex items-center justify-center p-12 bg-slate-900 border border-slate-800 rounded-2xl h-80 text-slate-500">
              Select a citizen to view details.
            </div>
          )}
        </div>
      </div>

      {/* Bottom Section: Ego Network & Demographic Statistics */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Ego Network Visualizer: 2/3 width */}
        <div className="lg:col-span-2 p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col justify-between">
          <div>
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <Share2 size={20} className="text-sky-400" />
              <span>Ego-Network Graph Visualizer</span>
            </h3>
            <p className="text-xs text-slate-400 mt-1">
              Showing direct relationships of focused agent. Clicking outer nodes traverses the 1000-citizen web.
            </p>
          </div>

          <div className="flex flex-col md:flex-row items-center gap-6 mt-6">
            {/* SVG container */}
            <div className="bg-slate-950 rounded-2xl border border-slate-855 overflow-hidden flex items-center justify-center w-full md:w-[500px] h-[400px] relative shadow-inner">
              {loadingEgo ? (
                <div className="text-sm text-slate-500">Recalculating network links...</div>
              ) : egoData && positionedNodes.length > 0 ? (
                <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`}>
                  {/* Draw edges lines */}
                  {egoData.edges.map((edge, i) => {
                    const sourceNode = nodeMap.get(edge.source);
                    const targetNode = nodeMap.get(edge.target);
                    if (!sourceNode || !targetNode) return null;
                    return (
                      <line
                        key={i}
                        x1={sourceNode.x}
                        y1={sourceNode.y}
                        x2={targetNode.x}
                        y2={targetNode.y}
                        stroke={getRelationColor(edge.type)}
                        strokeWidth={edge.type === 'family' ? 2.5 : 1.5}
                        strokeOpacity={0.65}
                      />
                    );
                  })}

                  {/* Draw nodes circles */}
                  {positionedNodes.map((node) => (
                    <g key={node.id} className="cursor-pointer group" onClick={() => setSelectedAgentId(node.id)}>
                      <circle
                        cx={node.x}
                        cy={node.y}
                        r={node.r}
                        fill={node.color}
                        stroke="#0f172a"
                        strokeWidth={2}
                        className="transition-all duration-300 hover:scale-125 hover:stroke-white"
                      />
                      {/* Node labels for representatives or central nodes */}
                      {(node.is_representative || node.id === selectedAgentId) && (
                        <text
                          x={node.x}
                          y={node.y + node.r + 14}
                          fill="#f8fafc"
                          fontSize="9"
                          fontWeight="bold"
                          textAnchor="middle"
                          className="pointer-events-none select-none font-mono"
                        >
                          {node.name.split(" ")[0]}
                        </text>
                      )}
                      {/* Hover Tooltip equivalent inside SVG */}
                      <title>{`${node.name}\n${node.occupation}\nStress: ${node.stress.toFixed(0)}%\nApproval: ${node.approval.toFixed(0)}%`}</title>
                    </g>
                  ))}
                </svg>
              ) : (
                <div className="text-sm text-slate-500">No network data.</div>
              )}
            </div>

            {/* Network Legend */}
            <div className="flex-1 space-y-4">
              <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Relationship Legend</span>
              <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                <div className="flex items-center gap-2">
                  <div className="w-3 h-1 bg-[#22c55e]"></div>
                  <span className="text-slate-300">Family (0.4 influence)</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-1 bg-[#eab308]"></div>
                  <span className="text-slate-300">Friend (0.3 influence)</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-1 bg-[#3b82f6]"></div>
                  <span className="text-slate-300">Coworker (0.2 influence)</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-1 bg-[#a855f7]"></div>
                  <span className="text-slate-300">Union (0.15 influence)</span>
                </div>
              </div>

              <div className="p-4 bg-slate-950 border border-slate-850 rounded-xl space-y-2 mt-4">
                <span className="text-[10px] text-sky-400 font-bold block uppercase tracking-wider">Social Stance Colors</span>
                <div className="flex items-center gap-4 text-xs font-mono">
                  <div className="flex items-center gap-1.5">
                    <div className="w-2.5 h-2.5 rounded-full bg-[#10b981]"></div>
                    <span>Approve (&gt;65%)</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-2.5 h-2.5 rounded-full bg-[#ef4444]"></div>
                    <span>Oppose (&lt;35%)</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-2.5 h-2.5 rounded-full bg-[#94a3b8]"></div>
                    <span>Neutral</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Occupation Aggregates: 1/3 width */}
        <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col h-[500px]">
          <div>
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <Briefcase size={20} className="text-sky-400" />
              <span>Demographic Averages</span>
            </h3>
            <p className="text-xs text-slate-400 mt-1">Aggregated approval vs stress metrics across the 1000 agents</p>
          </div>

          <div className="flex-1 overflow-y-auto mt-6 space-y-3 pr-1">
            {occupationStats.map((stat, i) => (
              <div key={i} className="p-3 bg-slate-950 rounded-xl border border-slate-850 space-y-2">
                <div className="flex justify-between items-center text-xs">
                  <span className="font-bold text-white truncate max-w-[140px]">{stat.name}</span>
                  <span className="text-slate-500 text-[10px] font-mono">n={stat.count}</span>
                </div>
                
                <div className="grid grid-cols-2 gap-4 text-[11px] font-mono">
                  <div>
                    <div className="flex justify-between text-slate-400 mb-0.5">
                      <span>Approval:</span>
                      <span className="font-bold text-sky-400">{stat.approval}%</span>
                    </div>
                    <div className="w-full bg-slate-900 h-1.5 rounded-full overflow-hidden">
                      <div className="bg-sky-500 h-full" style={{ width: `${stat.approval}%` }}></div>
                    </div>
                  </div>
                  
                  <div>
                    <div className="flex justify-between text-slate-400 mb-0.5">
                      <span>Stress:</span>
                      <span className={`font-bold ${stat.stress > 55 ? 'text-rose-400' : 'text-emerald-400'}`}>{stat.stress}%</span>
                    </div>
                    <div className="w-full bg-slate-900 h-1.5 rounded-full overflow-hidden">
                      <div className="bg-rose-500 h-full" style={{ width: `${stat.stress}%` }}></div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Stance history timeline of selected agent */}
      <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg">
        <h4 className="text-sm font-bold text-white mb-4">Focused Agent Trajectory Timeline</h4>
        
        <div className="h-60 w-full">
          {loadingHistory ? (
            <div className="flex items-center justify-center h-full text-slate-500 text-sm">
              Loading agent history...
            </div>
          ) : agentHistory?.timeline && agentHistory.timeline.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={agentHistory.timeline} margin={{ top: 5, right: 10, left: -25, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="step" stroke="#94a3b8" tickFormatter={(tick) => `Day ${tick}`} />
                <YAxis stroke="#94a3b8" domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }} />
                <Line type="monotone" dataKey="approval" name="Approval" stroke="#0284c7" strokeWidth={2} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="stress" name="Stress" stroke="#f43f5e" strokeWidth={2} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="sentiment" name="Sentiment" stroke="#10b981" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-full text-slate-500 text-sm">
              No timeline steps recorded. Advance the simulation.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
