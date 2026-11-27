import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';
import { GitCompare, AlertCircle } from 'lucide-react';
import { API_BASE } from '../config';

interface SimulationListItem {
  id: number;
  name: string;
  policy_name: string;
  created_at: string;
  steps: number;
}

interface ScenarioComparisonProps {
  simulationList: SimulationListItem[];
}

export const ScenarioComparison: React.FC<ScenarioComparisonProps> = ({ simulationList }) => {
  const [runId1, setRunId1] = useState<string>("");
  const [runId2, setRunId2] = useState<string>("");
  const [comparisonData, setComparisonData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (runId1 && runId2) {
      setLoading(true);
      setError(null);
      axios.get(`${API_BASE}/api/simulations/${runId1}/compare/${runId2}`)
        .then(response => {
          // Prepare merged data for charts
          const run1Metrics = response.data.run1.metrics;
          const run2Metrics = response.data.run2.metrics;
          const name1 = response.data.run1.name;
          const name2 = response.data.run2.name;

          // Merge metrics by step index
          const mergedTimeline: any[] = [];
          const maxStep = Math.max(run1Metrics.length, run2Metrics.length);

          for (let step = 0; step < maxStep; step++) {
            const m1 = run1Metrics[step] || {};
            const m2 = run2Metrics[step] || {};
            mergedTimeline.push({
              step,
              // Approval comparison
              approval_1: m1.approval_rate !== undefined ? m1.approval_rate : null,
              approval_2: m2.approval_rate !== undefined ? m2.approval_rate : null,
              // Stress comparison
              stress_1: m1.economic_stress !== undefined ? m1.economic_stress : null,
              stress_2: m2.economic_stress !== undefined ? m2.economic_stress : null,
              // Compliance comparison
              compliance_1: m1.compliance_rate !== undefined ? m1.compliance_rate : null,
              compliance_2: m2.compliance_rate !== undefined ? m2.compliance_rate : null,
              // Unrest comparison
              unrest_1: m1.unrest_index !== undefined ? m1.unrest_index : null,
              unrest_2: m2.unrest_index !== undefined ? m2.unrest_index : null,
            });
          }

          setComparisonData({
            name1,
            name2,
            timeline: mergedTimeline
          });
          setLoading(false);
        })
        .catch(err => {
          console.error("Comparison load error:", err);
          setError("Failed to load comparison data. Make sure both runs have active step records.");
          setLoading(false);
        });
    } else {
      setComparisonData(null);
    }
  }, [runId1, runId2]);

  return (
    <div className="space-y-6">
      {/* Pickers Card */}
      <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-xl space-y-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <GitCompare size={20} className="text-sky-400" />
            <span>Select Scenarios to Compare</span>
          </h3>
          <p className="text-xs text-slate-400 mt-1">Choose two distinct simulation histories to compare societal indicators side-by-side</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-1">
            <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Scenario A</label>
            <select
              value={runId1}
              onChange={(e) => setRunId1(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 px-4 py-3 rounded-xl text-sm text-slate-200 focus:outline-none focus:border-sky-500 font-mono"
            >
              <option value="">-- Choose Run A --</option>
              {simulationList.map((sim) => (
                <option key={sim.id} value={sim.id}>
                  {sim.name} ({sim.policy_name} - Day {sim.steps})
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Scenario B</label>
            <select
              value={runId2}
              onChange={(e) => setRunId2(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 px-4 py-3 rounded-xl text-sm text-slate-200 focus:outline-none focus:border-sky-500 font-mono"
            >
              <option value="">-- Choose Run B --</option>
              {simulationList.map((sim) => (
                <option key={sim.id} value={sim.id}>
                  {sim.name} ({sim.policy_name} - Day {sim.steps})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-rose-950/20 border border-rose-800 text-rose-300 rounded-xl text-xs flex items-center gap-2">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {loading && (
        <div className="flex items-center justify-center p-12 bg-slate-900 border border-slate-800 rounded-2xl h-80 text-slate-500 text-sm">
          Fetching comparative data metrics...
        </div>
      )}

      {/* Comparison Visuals */}
      {!loading && comparisonData && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Chart 1: Approval Rate */}
          <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg">
            <h4 className="text-sm font-bold text-white mb-4">Approval Rate Comparison</h4>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={comparisonData.timeline} margin={{ top: 5, right: 10, left: -25, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="step" stroke="#94a3b8" tickFormatter={(tick) => `Day ${tick}`} />
                  <YAxis stroke="#94a3b8" domain={[0, 100]} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }} />
                  <Legend />
                  <Line type="monotone" dataKey="approval_1" name={comparisonData.name1} stroke="#0284c7" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="approval_2" name={comparisonData.name2} stroke="#f43f5e" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Chart 2: Economic Stress */}
          <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg">
            <h4 className="text-sm font-bold text-white mb-4">Economic Stress Comparison</h4>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={comparisonData.timeline} margin={{ top: 5, right: 10, left: -25, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="step" stroke="#94a3b8" tickFormatter={(tick) => `Day ${tick}`} />
                  <YAxis stroke="#94a3b8" domain={[0, 100]} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }} />
                  <Legend />
                  <Line type="monotone" dataKey="stress_1" name={comparisonData.name1} stroke="#0284c7" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="stress_2" name={comparisonData.name2} stroke="#f43f5e" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Chart 3: Compliance Rate */}
          <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg">
            <h4 className="text-sm font-bold text-white mb-4">Compliance Rate Comparison</h4>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={comparisonData.timeline} margin={{ top: 5, right: 10, left: -25, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="step" stroke="#94a3b8" tickFormatter={(tick) => `Day ${tick}`} />
                  <YAxis stroke="#94a3b8" domain={[0, 100]} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }} />
                  <Legend />
                  <Line type="monotone" dataKey="compliance_1" name={comparisonData.name1} stroke="#0284c7" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="compliance_2" name={comparisonData.name2} stroke="#f43f5e" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Chart 4: Unrest Index */}
          <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg">
            <h4 className="text-sm font-bold text-white mb-4">Societal Unrest Index Comparison</h4>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={comparisonData.timeline} margin={{ top: 5, right: 10, left: -25, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="step" stroke="#94a3b8" tickFormatter={(tick) => `Day ${tick}`} />
                  <YAxis stroke="#94a3b8" domain={[0, 100]} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }} />
                  <Legend />
                  <Line type="monotone" dataKey="unrest_1" name={comparisonData.name1} stroke="#0284c7" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="unrest_2" name={comparisonData.name2} stroke="#f43f5e" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {!comparisonData && !loading && (
        <div className="flex flex-col items-center justify-center p-12 bg-slate-900 border border-slate-800 rounded-2xl h-80 text-slate-500 text-center">
          <GitCompare size={36} className="text-slate-700 mb-2" />
          <p className="text-sm">No comparison active.</p>
          <p className="text-xs text-slate-600 mt-1">Please select both Scenario A and Scenario B above to generate comparative stress metrics.</p>
        </div>
      )}
    </div>
  );
};
