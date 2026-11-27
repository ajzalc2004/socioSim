import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { LayoutDashboard, Users, Sliders, Landmark, Network, BookOpen, RefreshCw } from 'lucide-react';
import { Dashboard } from './components/Dashboard';
import { AgentNetwork } from './components/AgentNetwork';
import { PolicySandbox } from './components/PolicySandbox';
import { PolicyLibraryView } from './components/PolicyLibraryView';
import { Network3DView } from './components/Network3DView';
import { API_BASE } from './config';
import { PREBUILT_POLICY_LIBRARY } from './data/policyLibraryData';
import type { PolicyLibraryItem } from './data/policyLibraryData';

export default function App() {
  const [activeTab, setActiveTab] = useState<string>('dashboard');
  const [simulationList, setSimulationList] = useState<any[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null);
  
  // Data for the current selected run
  const [currentRun, setCurrentRun] = useState<any>(null);
  const [metrics, setMetrics] = useState<any[]>([]);
  const [agents, setAgents] = useState<any[]>([]);
  const [interactions, setInteractions] = useState<any[]>([]);
  
  // Policy library & sandbox selection bridge
  const [selectedLibraryPolicy, setSelectedLibraryPolicy] = useState<PolicyLibraryItem | null>(null);

  // Backend status monitor
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);
  const [checkingBackend, setCheckingBackend] = useState<boolean>(false);

  // Simulation play state
  const [isSimulating, setIsSimulating] = useState(false);
  const [isStepping, setIsStepping] = useState(false);
  const [deploying, setDeploying] = useState(false);
  
  const isSimulatingRef = useRef(isSimulating);
  const isSteppingRef = useRef(false);

  useEffect(() => {
    isSimulatingRef.current = isSimulating;
  }, [isSimulating]);

  useEffect(() => {
    isSteppingRef.current = isStepping;
  }, [isStepping]);

  // Check backend health
  const checkHealth = async () => {
    setCheckingBackend(true);
    try {
      await axios.get(`${API_BASE}/api/health`, { timeout: 3000 });
      setBackendOnline(true);
    } catch {
      setBackendOnline(false);
    } finally {
      setCheckingBackend(false);
    }
  };

  // Fetch list of all simulations
  const fetchSimulations = (selectFirst: boolean = false) => {
    axios.get(`${API_BASE}/api/simulations`)
      .then(response => {
        setBackendOnline(true);
        setSimulationList(response.data);
        if (response.data.length > 0) {
          if (selectFirst || !selectedRunId) {
            setSelectedRunId(response.data[0].id);
          }
        }
      })
      .catch(err => {
        console.error("Error loading runs:", err);
        setBackendOnline(false);
      });
  };

  // Preset policies and comprehensive policy library
  const [presetPolicies, setPresetPolicies] = useState<any[]>([]);
  const [policyLibrary, setPolicyLibrary] = useState<{ [category: string]: PolicyLibraryItem[] }>(PREBUILT_POLICY_LIBRARY);

  useEffect(() => {
    checkHealth();

    axios.get(`${API_BASE}/api/policies`)
      .then(response => setPresetPolicies(response.data))
      .catch(err => console.error("Error fetching presets:", err));

    axios.get(`${API_BASE}/api/policy-library`)
      .then(response => {
        if (response.data && Object.keys(response.data).length > 0) {
          setPolicyLibrary(response.data);
        }
      })
      .catch(err => console.error("Error fetching policy library:", err));

    fetchSimulations(true);
  }, []);

  // Fetch current simulation state when selected run changes
  useEffect(() => {
    if (selectedRunId) {
      const runMeta = simulationList.find(r => r.id === selectedRunId);
      if (runMeta) {
        setCurrentRun(runMeta);
      }
      
      axios.get(`${API_BASE}/api/simulations/${selectedRunId}/metrics`)
        .then(res => setMetrics(res.data))
        .catch(err => console.error(err));

      axios.get(`${API_BASE}/api/simulations/${selectedRunId}/agents?representative_only=true`)
        .then(res => setAgents(res.data))
        .catch(err => console.error(err));

      axios.get(`${API_BASE}/api/simulations/${selectedRunId}/interactions`)
        .then(res => setInteractions(res.data))
        .catch(err => console.error(err));
    }
  }, [selectedRunId, simulationList]);

  // Continuous playback loop when isSimulating is true
  useEffect(() => {
    let timeoutId: any = null;

    const runLoop = async () => {
      if (!isSimulatingRef.current || !selectedRunId || isSteppingRef.current) return;
      
      await handleStepSimulation();
      
      if (isSimulatingRef.current) {
        timeoutId = setTimeout(runLoop, 600);
      }
    };

    if (isSimulating && !isStepping) {
      runLoop();
    }

    return () => {
      if (timeoutId) clearTimeout(timeoutId);
    };
  }, [isSimulating, selectedRunId]);

  // Advance simulation by 1 day
  const handleStepSimulation = async () => {
    if (!selectedRunId || isSteppingRef.current) return;
    setIsStepping(true);
    isSteppingRef.current = true;

    try {
      await axios.post(`${API_BASE}/api/simulations/${selectedRunId}/step`);
      
      const listRes = await axios.get(`${API_BASE}/api/simulations`);
      setSimulationList(listRes.data);

      const metricsRes = await axios.get(`${API_BASE}/api/simulations/${selectedRunId}/metrics`);
      setMetrics(metricsRes.data);

      const agentsRes = await axios.get(`${API_BASE}/api/simulations/${selectedRunId}/agents?representative_only=true`);
      setAgents(agentsRes.data);

      const interactionsRes = await axios.get(`${API_BASE}/api/simulations/${selectedRunId}/interactions`);
      setInteractions(interactionsRes.data);
    } catch (err) {
      console.error("Step progression error:", err);
      setIsSimulating(false);
    } finally {
      setIsStepping(false);
      isSteppingRef.current = false;
    }
  };

  const handleInjectCrisis = (type: string, desc: string) => {
    if (!selectedRunId) return;
    axios.post(`${API_BASE}/api/simulations/${selectedRunId}/crisis`, {
      crisis_type: type,
      description: desc
    })
      .then(() => {
        axios.get(`${API_BASE}/api/simulations`)
          .then(res => {
            setSimulationList(res.data);
          });
      })
      .catch(err => console.error("Crisis injection error:", err));
  };

  const handleResetSimulation = () => {
    if (!selectedRunId) return;
    setIsSimulating(false);
    
    axios.post(`${API_BASE}/api/simulations/${selectedRunId}/reset`)
      .then(() => {
        axios.get(`${API_BASE}/api/simulations`)
          .then(res => {
            setSimulationList(res.data);
          });
          
        axios.get(`${API_BASE}/api/simulations/${selectedRunId}/metrics`)
          .then(res => setMetrics(res.data))
          .catch(err => console.error(err));
          
        axios.get(`${API_BASE}/api/simulations/${selectedRunId}/agents?representative_only=true`)
          .then(res => setAgents(res.data))
          .catch(err => console.error(err));

        axios.get(`${API_BASE}/api/simulations/${selectedRunId}/interactions`)
          .then(res => setInteractions(res.data))
          .catch(err => console.error(err));
      })
      .catch(err => console.error("Reset simulation error:", err));
  };

  // Deploy new policy
  const handleDeployPolicy = (name: string, policyName: string, params: any) => {
    setDeploying(true);
    axios.post(`${API_BASE}/api/simulations`, {
      name,
      policy_name: policyName,
      policy_params: params
    })
      .then(response => {
        setSelectedRunId(response.data.id);
        fetchSimulations();
        setDeploying(false);
        setActiveTab('dashboard');
      })
      .catch(err => {
        console.error("Policy deploy error:", err);
        setDeploying(false);
      });
  };

  // Switch to Sandbox with policy loaded
  const handleSelectPolicyForSandbox = (policy: PolicyLibraryItem) => {
    setSelectedLibraryPolicy(policy);
    setActiveTab('policies');
  };

  const totalPolicyCount = Object.values(policyLibrary || {}).reduce((acc, list) => acc + list.length, 0);

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      {/* Sidebar navigation */}
      <aside className="w-64 bg-slate-900 border-r border-slate-800 shrink-0 flex flex-col justify-between p-6">
        <div className="space-y-7">
          {/* Brand Logo */}
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-sky-600 text-white rounded-xl shadow-md shadow-sky-900/30">
              <Landmark size={22} />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white leading-none">KRATOS</h1>
              <span className="text-[10px] font-bold text-sky-400 tracking-widest uppercase">Policy Simulator</span>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="space-y-1.5">
            <button
              onClick={() => setActiveTab('dashboard')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition-all ${
                activeTab === 'dashboard'
                  ? 'bg-sky-600 text-white shadow-lg shadow-sky-900/25'
                  : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
              }`}
            >
              <LayoutDashboard size={18} />
              <span>Control Panel</span>
            </button>

            <button
              onClick={() => setActiveTab('library')}
              className={`w-full flex items-center justify-between px-4 py-3 rounded-xl text-sm font-semibold transition-all ${
                activeTab === 'library'
                  ? 'bg-sky-600 text-white shadow-lg shadow-sky-900/25'
                  : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
              }`}
            >
              <div className="flex items-center gap-3">
                <BookOpen size={18} />
                <span>Policy Library</span>
              </div>
              <span className={`text-[10px] font-bold font-mono px-1.5 py-0.5 rounded ${
                activeTab === 'library' ? 'bg-sky-500 text-white' : 'bg-slate-800 text-sky-400'
              }`}>
                {totalPolicyCount}
              </span>
            </button>

            <button
              onClick={() => setActiveTab('agents')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition-all ${
                activeTab === 'agents'
                  ? 'bg-sky-600 text-white shadow-lg shadow-sky-900/25'
                  : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
              }`}
            >
              <Users size={18} />
              <span>Citizen profiles</span>
            </button>

            <button
              onClick={() => setActiveTab('policies')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition-all ${
                activeTab === 'policies'
                  ? 'bg-sky-600 text-white shadow-lg shadow-sky-900/25'
                  : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
              }`}
            >
              <Sliders size={18} />
              <span>Policy Sandbox</span>
            </button>



            <button
              onClick={() => setActiveTab('network3d')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition-all ${
                activeTab === 'network3d'
                  ? 'bg-sky-600 text-white shadow-lg shadow-sky-900/25'
                  : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
              }`}
            >
              <Network size={18} />
              <span>3D Network Graph</span>
            </button>
          </nav>
        </div>

        {/* Bottom Section: Active Run + Backend Status */}
        <div className="space-y-4 pt-6 border-t border-slate-800">
          {/* Active Simulation Run Selector */}
          <div className="space-y-1.5">
            <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block">Active Simulation Run</label>
            <select
              value={selectedRunId || ""}
              onChange={(e) => {
                setIsSimulating(false);
                setSelectedRunId(Number(e.target.value));
              }}
              className="w-full bg-slate-950 border border-slate-800 px-3 py-2 rounded-xl text-xs text-slate-200 focus:outline-none focus:border-sky-500 font-mono"
            >
              {simulationList.length === 0 ? (
                <option value="">No runs created yet</option>
              ) : (
                simulationList.map((sim) => (
                  <option key={sim.id} value={sim.id}>
                    {sim.name} (Day {sim.steps})
                  </option>
                ))
              )}
            </select>
          </div>

          {/* Backend Status Badge */}
          <div className="p-3 bg-slate-950 rounded-xl border border-slate-850 flex items-center justify-between text-xs">
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${
                backendOnline === true ? 'bg-emerald-500 shadow shadow-emerald-500/50' :
                backendOnline === false ? 'bg-rose-500' : 'bg-amber-500 animate-pulse'
              }`} />
              <div className="font-mono text-[11px]">
                <div className="text-white font-semibold">
                  {backendOnline === true ? 'Backend Online' :
                   backendOnline === false ? 'Backend Offline' : 'Connecting...'}
                </div>
                <div className="text-slate-500 text-[10px]">Port 8001</div>
              </div>
            </div>

            <button
              onClick={() => { checkHealth(); fetchSimulations(); }}
              disabled={checkingBackend}
              title="Refresh connection"
              className="p-1.5 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition"
            >
              <RefreshCw size={13} className={checkingBackend ? 'animate-spin' : ''} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main content body */}
      <main className="flex-1 overflow-y-auto p-8 max-w-7xl mx-auto w-full">
        {activeTab === 'dashboard' && (
          <Dashboard
            metrics={metrics}
            agents={agents}
            interactions={interactions}
            isSimulating={isSimulating}
            onStartSimulation={() => setIsSimulating(true)}
            onPauseSimulation={() => setIsSimulating(false)}
            onStepSimulation={handleStepSimulation}
            onResetSimulation={handleResetSimulation}
            onInjectCrisis={handleInjectCrisis}
            activePolicyName={currentRun?.policy_name || ""}
            activePolicyParams={currentRun?.policy_params || null}
            policyAnalysis={currentRun?.policy_analysis || null}
          />
        )}

        {activeTab === 'library' && (
          <PolicyLibraryView
            policyLibrary={policyLibrary}
            onSelectPolicyForSandbox={handleSelectPolicyForSandbox}
            onDeployPolicy={handleDeployPolicy}
            deploying={deploying}
          />
        )}

        {activeTab === 'agents' && (
          <AgentNetwork
            agents={agents}
            selectedRunId={selectedRunId}
          />
        )}

        {activeTab === 'policies' && (
          <PolicySandbox
            presetPolicies={presetPolicies}
            policyLibrary={policyLibrary}
            onDeployPolicy={handleDeployPolicy}
            deploying={deploying}
            selectedLibraryPolicy={selectedLibraryPolicy}
          />
        )}



        {activeTab === 'network3d' && (
          <Network3DView
            selectedRunId={selectedRunId}
          />
        )}
      </main>
    </div>
  );
}
