import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { LayoutDashboard, Users, Sliders, GitCompare, Landmark, Network } from 'lucide-react';
import { Dashboard } from './components/Dashboard';
import { AgentNetwork } from './components/AgentNetwork';
import { PolicySandbox } from './components/PolicySandbox';
import { ScenarioComparison } from './components/ScenarioComparison';
import { Network3DView } from './components/Network3DView';

export default function App() {
  const [activeTab, setActiveTab] = useState<string>('dashboard');
  const [simulationList, setSimulationList] = useState<any[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null);
  
  // Data for the current selected run
  const [currentRun, setCurrentRun] = useState<any>(null);
  const [metrics, setMetrics] = useState<any[]>([]);
  const [agents, setAgents] = useState<any[]>([]);
  const [interactions, setInteractions] = useState<any[]>([]);
  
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

  // Fetch list of all simulations
  const fetchSimulations = (selectFirst: boolean = false) => {
    axios.get('http://localhost:8000/api/simulations')
      .then(response => {
        setSimulationList(response.data);
        if (response.data.length > 0) {
          if (selectFirst || !selectedRunId) {
            setSelectedRunId(response.data[0].id);
          }
        }
      })
      .catch(err => console.error("Error loading runs:", err));
  };

  // Fetch static preset policies
  const [presetPolicies, setPresetPolicies] = useState<any[]>([]);
  const [policyLibrary, setPolicyLibrary] = useState<any>({});
  useEffect(() => {
    axios.get('http://localhost:8000/api/policies')
      .then(response => setPresetPolicies(response.data))
      .catch(err => console.error("Error fetching presets:", err));
    axios.get('http://localhost:8000/api/policy-library')
      .then(response => setPolicyLibrary(response.data))
      .catch(err => console.error("Error fetching policy library:", err));
    fetchSimulations(true);
  }, []);

  // Fetch current simulation state when selected run changes
  useEffect(() => {
    if (selectedRunId) {
      // Find run metadata
      const runMeta = simulationList.find(r => r.id === selectedRunId);
      if (runMeta) {
        setCurrentRun(runMeta);
      }
      
      // Load metrics
      axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/metrics`)
        .then(res => setMetrics(res.data))
        .catch(err => console.error(err));

      // Load agents (only representative agents for list selectors and quick views)
      axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/agents?representative_only=true`)
        .then(res => setAgents(res.data))
        .catch(err => console.error(err));

      // Load interactions
      axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/interactions`)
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
      await axios.post(`http://localhost:8000/api/simulations/${selectedRunId}/step`);
      
      // Refresh runs data (updating step counts) and reload run data
      const listRes = await axios.get('http://localhost:8000/api/simulations');
      setSimulationList(listRes.data);

      // Fetch fresh metrics, agents, and interactions immediately for real-time UI updates
      const metricsRes = await axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/metrics`);
      setMetrics(metricsRes.data);

      const agentsRes = await axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/agents?representative_only=true`);
      setAgents(agentsRes.data);

      const interactionsRes = await axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/interactions`);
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
    axios.post(`http://localhost:8000/api/simulations/${selectedRunId}/crisis`, {
      crisis_type: type,
      description: desc
    })
      .then(() => {
        axios.get('http://localhost:8000/api/simulations')
          .then(res => {
            setSimulationList(res.data);
          });
      })
      .catch(err => console.error("Crisis injection error:", err));
  };

  const handleResetSimulation = () => {
    if (!selectedRunId) return;
    setIsSimulating(false);
    
    axios.post(`http://localhost:8000/api/simulations/${selectedRunId}/reset`)
      .then(() => {
        // Refresh simulation list
        axios.get('http://localhost:8000/api/simulations')
          .then(res => {
            setSimulationList(res.data);
          });
          
        // Fetch fresh Day 0 metrics, agents, and interactions immediately
        axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/metrics`)
          .then(res => setMetrics(res.data))
          .catch(err => console.error(err));
          
        axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/agents?representative_only=true`)
          .then(res => setAgents(res.data))
          .catch(err => console.error(err));

        axios.get(`http://localhost:8000/api/simulations/${selectedRunId}/interactions`)
          .then(res => setInteractions(res.data))
          .catch(err => console.error(err));
      })
      .catch(err => console.error("Reset simulation error:", err));
  };

  // Deploy new policy
  const handleDeployPolicy = (name: string, policyName: string, params: any) => {
    setDeploying(true);
    axios.post('http://localhost:8000/api/simulations', {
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

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      {/* Sidebar navigation */}
      <aside className="w-64 bg-slate-900 border-r border-slate-800 shrink-0 flex flex-col justify-between p-6">
        <div className="space-y-8">
          {/* Brand Logo */}
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-sky-600 text-white rounded-xl shadow-md shadow-sky-900/30">
              <Landmark size={22} />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white leading-none">SocioSim</h1>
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
              onClick={() => setActiveTab('compare')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition-all ${
                activeTab === 'compare'
                  ? 'bg-sky-600 text-white shadow-lg shadow-sky-900/25'
                  : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
              }`}
            >
              <GitCompare size={18} />
              <span>Compare runs</span>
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

        {/* Bottom selector: Simulation Run */}
        <div className="space-y-2 pt-6 border-t border-slate-800">
          <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block">Active Simulation Run</label>
          <select
            value={selectedRunId || ""}
            onChange={(e) => {
              setIsSimulating(false);
              setSelectedRunId(Number(e.target.value));
            }}
            className="w-full bg-slate-950 border border-slate-800 px-3 py-2 rounded-xl text-xs text-slate-200 focus:outline-none focus:border-sky-500 font-mono"
          >
            {simulationList.map((sim) => (
              <option key={sim.id} value={sim.id}>
                {sim.name} (Day {sim.steps})
              </option>
            ))}
          </select>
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
          />
        )}

        {activeTab === 'compare' && (
          <ScenarioComparison
            simulationList={simulationList}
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
