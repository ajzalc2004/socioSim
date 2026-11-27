import React, { useState } from 'react';
import { BookOpen, Search, Filter, Play, Sliders, CheckCircle2, AlertTriangle, Users, BarChart3, Sparkles } from 'lucide-react';
import type { PolicyLibraryItem } from '../data/policyLibraryData';

interface PolicyLibraryViewProps {
  policyLibrary: { [category: string]: PolicyLibraryItem[] };
  onSelectPolicyForSandbox: (policy: PolicyLibraryItem) => void;
  onDeployPolicy: (name: string, policyName: string, params: any) => void;
  deploying: boolean;
}

export const PolicyLibraryView: React.FC<PolicyLibraryViewProps> = ({
  policyLibrary,
  onSelectPolicyForSandbox,
  onDeployPolicy,
  deploying
}) => {
  const [activeCategory, setActiveCategory] = useState<string>("All Categories");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [selectedSeverity, setSelectedSeverity] = useState<string>("All");
  const [deployConfirmPolicy, setDeployConfirmPolicy] = useState<PolicyLibraryItem | null>(null);
  const [customScenarioName, setCustomScenarioName] = useState<string>("");

  const categories = Object.keys(policyLibrary || {});
  const totalPoliciesCount = Object.values(policyLibrary || {}).reduce((acc, list) => acc + list.length, 0);

  // Filter items
  const filteredItems: (PolicyLibraryItem & { category: string })[] = [];
  const query = searchQuery.toLowerCase().trim();

  Object.entries(policyLibrary || {}).forEach(([cat, items]) => {
    if (activeCategory !== "All Categories" && activeCategory !== cat) return;

    items.forEach(item => {
      if (selectedSeverity !== "All" && item.severity !== selectedSeverity) return;

      if (query) {
        const matchesName = item.name.toLowerCase().includes(query);
        const matchesDesc = item.description.toLowerCase().includes(query);
        const matchesTrade = item.trade_offs.toLowerCase().includes(query);
        const matchesStakeholder = item.stakeholders.some(s => s.toLowerCase().includes(query));
        if (!matchesName && !matchesDesc && !matchesTrade && !matchesStakeholder) return;
      }

      filteredItems.push({ ...item, category: cat });
    });
  });

  const handleQuickDeploy = (item: PolicyLibraryItem) => {
    setDeployConfirmPolicy(item);
    setCustomScenarioName(`${item.name} Simulation`);
  };

  const confirmDeploy = () => {
    if (!deployConfirmPolicy) return;
    const finalName = customScenarioName.trim() || `${deployConfirmPolicy.name} Simulation`;
    onDeployPolicy(finalName, "Custom Policy", { description: deployConfirmPolicy.description });
    setDeployConfirmPolicy(null);
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-900 to-sky-950/40 border border-slate-800 p-6 md:p-8 rounded-2xl shadow-xl">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-500/10 border border-sky-500/30 text-sky-400 text-xs font-semibold">
              <Sparkles size={14} />
              <span>Standard Policy Catalog</span>
            </div>
            <h2 className="text-2xl md:text-3xl font-bold tracking-tight text-white flex items-center gap-3">
              <BookOpen className="text-sky-400" size={28} />
              <span>Policy Scenario Library</span>
            </h2>
            <p className="text-sm text-slate-400 max-w-2xl leading-relaxed">
              Explore pre-built policy stress tests modeled on real socioeconomic legislation across 15 domains.
              Select any directive to customize levers or deploy directly to the 1,000-citizen simulator.
            </p>
          </div>

          <div className="flex items-center gap-4 bg-slate-950/80 border border-slate-800 p-4 rounded-xl shrink-0">
            <div className="text-center px-3 border-r border-slate-800">
              <div className="text-2xl font-bold text-sky-400 font-mono">{totalPoliciesCount}</div>
              <div className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Scenarios</div>
            </div>
            <div className="text-center px-3 border-r border-slate-800">
              <div className="text-2xl font-bold text-white font-mono">{categories.length}</div>
              <div className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Domains</div>
            </div>
            <div className="text-center px-3">
              <div className="text-2xl font-bold text-emerald-400 font-mono">1,000</div>
              <div className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Agents / Run</div>
            </div>
          </div>
        </div>

        {/* Search & Filters Controls */}
        <div className="mt-6 pt-6 border-t border-slate-800 flex flex-col md:flex-row items-stretch md:items-center gap-4">
          {/* Search Bar */}
          <div className="relative flex-1">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
            <input
              type="text"
              placeholder="Search by policy name, keyword, stakeholder, or trade-off..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 pl-10 pr-4 py-3 rounded-xl text-xs md:text-sm text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-sky-500 font-mono transition-all"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery("")}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-slate-500 hover:text-slate-300 font-mono"
              >
                Clear
              </button>
            )}
          </div>

          {/* Severity Filter */}
          <div className="flex items-center gap-2 shrink-0">
            <Filter size={16} className="text-slate-400" />
            <span className="text-xs font-semibold text-slate-400">Severity:</span>
            <div className="flex p-1 bg-slate-950 border border-slate-800 rounded-xl">
              {["All", "Major", "Moderate", "Minor"].map(sev => (
                <button
                  key={sev}
                  onClick={() => setSelectedSeverity(sev)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                    selectedSeverity === sev
                      ? 'bg-sky-600 text-white shadow-sm'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {sev}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Main Grid: Category Sidebar + Policy Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Category List */}
        <div className="lg:col-span-1 p-5 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col h-[700px]">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <span className="text-xs font-bold text-white uppercase tracking-wider">Policy Domains</span>
            <span className="text-[10px] font-mono text-slate-500">
              {filteredItems.length} matched
            </span>
          </div>

          <div className="flex-1 overflow-y-auto space-y-1.5 mt-3 pr-1">
            <button
              onClick={() => setActiveCategory("All Categories")}
              className={`w-full px-3.5 py-2.5 rounded-xl border text-xs font-bold text-left flex items-center justify-between transition-all ${
                activeCategory === "All Categories"
                  ? 'bg-sky-600/15 border-sky-500 text-sky-400 font-extrabold shadow-sm'
                  : 'bg-slate-950 border-slate-850 text-slate-400 hover:bg-slate-800 hover:text-white'
              }`}
            >
              <span>All Categories</span>
              <span className="text-[10px] font-mono opacity-70">{totalPoliciesCount}</span>
            </button>

            {categories.map(cat => {
              const count = (policyLibrary[cat] || []).length;
              return (
                <button
                  key={cat}
                  onClick={() => setActiveCategory(cat)}
                  className={`w-full px-3.5 py-2.5 rounded-xl border text-xs font-bold text-left flex items-center justify-between transition-all ${
                    activeCategory === cat
                      ? 'bg-sky-600/15 border-sky-500 text-sky-400 font-extrabold shadow-sm'
                      : 'bg-slate-950 border-slate-850 text-slate-400 hover:bg-slate-800 hover:text-white'
                  }`}
                >
                  <span className="truncate pr-2">{cat}</span>
                  <span className="text-[10px] font-mono opacity-70 shrink-0">{count}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Policy Cards Grid */}
        <div className="lg:col-span-3 space-y-4 flex flex-col h-[700px]">
          <div className="flex items-center justify-between px-1">
            <div className="text-xs text-slate-400">
              Showing <span className="font-bold text-white">{filteredItems.length}</span> policy scenarios in{' '}
              <span className="text-sky-400 font-bold">{activeCategory}</span>
              {selectedSeverity !== "All" && ` (${selectedSeverity} impact)`}
            </div>
          </div>

          {filteredItems.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center p-12 bg-slate-900 border border-slate-800 rounded-2xl text-slate-500">
              <AlertTriangle className="w-12 h-12 text-slate-600 mb-3" />
              <h4 className="text-base font-bold text-slate-300">No policy scenarios match your filters</h4>
              <p className="text-xs text-slate-500 mt-1">Try resetting the search keyword or selecting "All Categories".</p>
              <button
                onClick={() => { setSearchQuery(""); setActiveCategory("All Categories"); setSelectedSeverity("All"); }}
                className="mt-4 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold rounded-xl transition"
              >
                Reset All Filters
              </button>
            </div>
          ) : (
            <div className="flex-1 overflow-y-auto pr-1 grid grid-cols-1 md:grid-cols-2 gap-4">
              {filteredItems.map((item, idx) => (
                <div
                  key={`${item.category}-${item.name}-${idx}`}
                  className="p-5 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col justify-between space-y-4 hover:border-slate-700 hover:shadow-sky-950/10 transition-all group"
                >
                  <div className="space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="text-[10px] font-bold text-sky-400 uppercase tracking-wider block mb-1">
                          {item.category}
                        </span>
                        <h4 className="text-base font-bold text-white group-hover:text-sky-300 transition-colors leading-snug">
                          {item.name}
                        </h4>
                      </div>
                      <span
                        className={`px-2.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider border shrink-0 ${
                          item.severity === "Major"
                            ? "bg-rose-500/10 text-rose-400 border-rose-500/25"
                            : item.severity === "Moderate"
                            ? "bg-amber-500/10 text-amber-400 border-amber-500/25"
                            : "bg-sky-500/10 text-sky-400 border-sky-500/25"
                        }`}
                      >
                        {item.severity} Impact
                      </span>
                    </div>

                    <p className="text-xs text-slate-300 leading-relaxed font-mono">
                      {item.description}
                    </p>

                    {/* Stakeholders & Trade-offs */}
                    <div className="space-y-2 pt-2 border-t border-slate-800 text-xs">
                      <div>
                        <div className="flex items-center gap-1.5 text-slate-400 text-[10px] font-bold uppercase tracking-wider mb-1">
                          <Users size={12} className="text-sky-400" />
                          <span>Key Stakeholders</span>
                        </div>
                        <div className="flex flex-wrap gap-1">
                          {item.stakeholders.map((sh, sIdx) => (
                            <span
                              key={sIdx}
                              className="px-2 py-0.5 rounded bg-slate-950 text-slate-300 border border-slate-800 text-[10px]"
                            >
                              {sh}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div className="bg-slate-950/70 p-3 rounded-xl border border-slate-850 space-y-1">
                        <div className="flex items-center gap-1.5 text-amber-400/90 text-[10px] font-bold uppercase tracking-wider">
                          <AlertTriangle size={12} />
                          <span>Societal Trade-off</span>
                        </div>
                        <p className="text-slate-400 text-[11px] leading-relaxed font-mono">
                          {item.trade_offs}
                        </p>
                      </div>

                      <div>
                        <div className="flex items-center gap-1.5 text-slate-400 text-[10px] font-bold uppercase tracking-wider mb-1">
                          <BarChart3 size={12} className="text-emerald-400" />
                          <span>Suggested Stress Metrics</span>
                        </div>
                        <div className="flex flex-wrap gap-1">
                          {item.suggested_metrics.map((sm, mIdx) => (
                            <span
                              key={mIdx}
                              className="px-2 py-0.5 rounded bg-emerald-950/20 text-emerald-400 border border-emerald-900/30 text-[10px] font-mono"
                            >
                              {sm}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Action Buttons */}
                  <div className="pt-2 border-t border-slate-800/80 grid grid-cols-2 gap-2">
                    <button
                      onClick={() => onSelectPolicyForSandbox(item)}
                      className="flex items-center justify-center gap-1.5 py-2.5 px-3 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold rounded-xl border border-slate-700/60 transition shadow-sm active:scale-95"
                    >
                      <Sliders size={14} className="text-sky-400" />
                      <span>Customize Levers</span>
                    </button>

                    <button
                      onClick={() => handleQuickDeploy(item)}
                      disabled={deploying}
                      className="flex items-center justify-center gap-1.5 py-2.5 px-3 bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-white text-xs font-bold rounded-xl transition shadow-md shadow-sky-950/30 active:scale-95"
                    >
                      <Play size={14} />
                      <span>Deploy Run</span>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Quick Deploy Confirmation Modal */}
      {deployConfirmPolicy && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 max-w-lg w-full space-y-4 shadow-2xl animate-in fade-in zoom-in-95">
            <div className="flex items-start justify-between">
              <div>
                <span className="text-[10px] font-bold text-sky-400 uppercase tracking-wider block">Confirm Simulation Run</span>
                <h3 className="text-lg font-bold text-white mt-0.5">{deployConfirmPolicy.name}</h3>
              </div>
              <button
                onClick={() => setDeployConfirmPolicy(null)}
                className="text-slate-400 hover:text-white p-1 text-sm font-mono"
              >
                ✕
              </button>
            </div>

            <p className="text-xs text-slate-300 font-mono leading-relaxed bg-slate-950 p-3 rounded-xl border border-slate-850">
              {deployConfirmPolicy.description}
            </p>

            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Scenario Label</label>
              <input
                type="text"
                value={customScenarioName}
                onChange={(e) => setCustomScenarioName(e.target.value)}
                placeholder="Scenario Name..."
                className="w-full bg-slate-950 border border-slate-800 px-4 py-2.5 rounded-xl text-xs text-slate-200 focus:outline-none focus:border-sky-500 font-mono"
              />
            </div>

            <div className="flex justify-end gap-3 pt-4 border-t border-slate-800">
              <button
                onClick={() => setDeployConfirmPolicy(null)}
                className="px-4 py-2.5 rounded-xl text-xs font-bold text-slate-400 hover:text-white bg-slate-800 hover:bg-slate-750 transition"
              >
                Cancel
              </button>
              <button
                onClick={confirmDeploy}
                disabled={deploying}
                className="px-5 py-2.5 rounded-xl text-xs font-bold text-white bg-sky-600 hover:bg-sky-500 disabled:opacity-50 flex items-center gap-2 shadow-lg shadow-sky-950/40 transition active:scale-95"
              >
                <CheckCircle2 size={16} />
                <span>{deploying ? 'Deploying...' : 'Start 1,000-Agent Simulation'}</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
