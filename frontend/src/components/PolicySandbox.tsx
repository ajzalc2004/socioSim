import React, { useState } from 'react';
import { Sliders, CheckCircle, Info, BookOpen } from 'lucide-react';

interface PresetPolicy {
  name: string;
  description: string;
  params: any;
}

interface PolicyLibraryItem {
  name: string;
  description: string;
  severity: string;
  stakeholders: string[];
  trade_offs: string;
  suggested_metrics: string[];
}

interface PolicySandboxProps {
  presetPolicies: PresetPolicy[];
  policyLibrary: { [category: string]: PolicyLibraryItem[] };
  onDeployPolicy: (name: string, policyName: string, params: any) => void;
  deploying: boolean;
  selectedLibraryPolicy?: PolicyLibraryItem | null;
}

export const PolicySandbox: React.FC<PolicySandboxProps> = ({
  presetPolicies,
  policyLibrary,
  onDeployPolicy,
  deploying,
  selectedLibraryPolicy
}) => {
  const [viewMode, setViewMode] = useState<'levers' | 'library'>('levers');
  const [selectedPolicyName, setSelectedPolicyName] = useState<string>("Universal Basic Income");
  const [scenarioName, setScenarioName] = useState<string>("");
  const [activeCategory, setActiveCategory] = useState<string>("Economy & Taxation");

  React.useEffect(() => {
    if (selectedLibraryPolicy) {
      setSelectedPolicyName("Custom Policy");
      setScenarioName(`${selectedLibraryPolicy.name} Scenario`);
      setCustomDesc(selectedLibraryPolicy.description);
      setViewMode('levers');
    }
  }, [selectedLibraryPolicy]);
  const [searchQuery, setSearchQuery] = useState<string>("");
  
  // Custom slider values mapped to selected policy
  const [ubiTransfer, setUbiTransfer] = useState(1500);
  const [ubiTaxIncrease, setUbiTaxIncrease] = useState(5.0);
  const [fuelCut, setFuelCut] = useState(25);
  const [gstIncrease, setGstIncrease] = useState(3.0);
  const [elecTariff, setElecTariff] = useState(20);
  const [curfewHours, setCurfewHours] = useState(8);
  const [customDesc, setCustomDesc] = useState("Provide free clean drinking water connections to all slum households.");

  const selectedPolicy = presetPolicies.find(p => p.name === selectedPolicyName);

  const handleSelectPolicy = (name: string, description: string) => {
    setSelectedPolicyName(name);
    setScenarioName(`${name} Scenario`);
    if (name !== "Universal Basic Income" && 
        name !== "Fuel Subsidy Reduction" && 
        name !== "GST Rate Increase" && 
        name !== "Electricity Tariff Revision" && 
        name !== "Curfew Implementation") {
      setCustomDesc(description);
    }
  };

  const handleSelectFromLibrary = (item: PolicyLibraryItem) => {
    // 1. Switch back to levers mode
    setViewMode('levers');
    // 2. Select Custom Policy and populate details
    setSelectedPolicyName("Custom Policy");
    setScenarioName(item.name);
    setCustomDesc(item.description);
  };

  const handleDeploy = () => {
    let params: any = {};
    if (selectedPolicyName === "Universal Basic Income") {
      params = { monthly_transfer: ubiTransfer, tax_rate_increase: ubiTaxIncrease };
    } else if (selectedPolicyName === "Fuel Subsidy Reduction") {
      params = { reduction_pct: fuelCut };
    } else if (selectedPolicyName === "GST Rate Increase") {
      params = { increase_pct: gstIncrease };
    } else if (selectedPolicyName === "Electricity Tariff Revision") {
      params = { tariff_increase_pct: elecTariff };
    } else if (selectedPolicyName === "Curfew Implementation") {
      params = { curfew_hours: curfewHours };
    } else {
      params = { description: customDesc };
    }

    const finalName = scenarioName.trim() || `${selectedPolicyName} Scenario`;
    onDeployPolicy(finalName, selectedPolicyName, params);
  };

  return (
    <div className="space-y-6">
      {/* View Mode Toggle Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-slate-900 border border-slate-800 p-6 rounded-2xl shadow-lg">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Sliders size={22} className="text-sky-400" />
            <span>Policy Laboratory</span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">Explore sandbox levers or deploy from the policy scenario library</p>
        </div>
        
        <div className="flex p-1 bg-slate-950 border border-slate-800 rounded-xl">
          <button
            onClick={() => setViewMode('levers')}
            className={`px-4 py-2 rounded-lg text-xs font-bold transition-all ${
              viewMode === 'levers'
                ? 'bg-sky-600 text-white shadow-md'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            Configure Levers
          </button>
          <button
            onClick={() => setViewMode('library')}
            className={`px-4 py-2 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${
              viewMode === 'library'
                ? 'bg-sky-600 text-white shadow-md'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <BookOpen size={14} />
            <span>Policy Library (100+)</span>
          </button>
        </div>
      </div>

      {viewMode === 'levers' ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left: Policy Presets Picker */}
          <div className="lg:col-span-1 p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col h-[580px]">
            <div>
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">Policy Directives</h3>
              <p className="text-xs text-slate-400 mt-1">Select a macro policy directive to modify and deploy</p>
            </div>

            <div className="flex-1 overflow-y-auto mt-6 space-y-3 pr-1">
              {/* Highlighted Custom Policy Option */}
              <button
                onClick={() => handleSelectPolicy("Custom Policy", customDesc)}
                className={`w-full p-4 rounded-xl border text-left transition-all ${
                  selectedPolicyName === "Custom Policy"
                    ? 'bg-gradient-to-r from-sky-600/20 to-indigo-600/20 border-sky-400 shadow-lg shadow-sky-950/40 ring-1 ring-sky-500/50'
                    : 'bg-slate-950 border-sky-900/40 hover:bg-slate-800 hover:border-sky-500/50'
                }`}
              >
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-extrabold text-white flex items-center gap-1.5">
                    <span className="text-sky-400 font-mono">✨</span> Custom Policy
                  </h4>
                  <span className="px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-sky-500/20 text-sky-300 border border-sky-400/30">
                    AI Analyzed
                  </span>
                </div>
                <p className="text-xs text-sky-200/80 mt-1.5 leading-relaxed">
                  Input any custom policy directive in plain text. The AI engine parses societal shock vectors for 1,000 citizens.
                </p>
              </button>

              <div className="text-[10px] font-bold text-slate-500 uppercase tracking-wider pt-2 pb-1">Preset Standard Levers</div>

              {presetPolicies.filter(p => p.name !== "Custom Policy").map((policy) => (
                <button
                  key={policy.name}
                  onClick={() => handleSelectPolicy(policy.name, policy.description)}
                  className={`w-full p-4 rounded-xl border text-left transition-all ${
                    selectedPolicyName === policy.name
                      ? 'bg-sky-600/10 border-sky-500 shadow-md shadow-sky-950/20'
                      : 'bg-slate-950 border-slate-850 hover:bg-slate-800 hover:border-slate-700'
                  }`}
                >
                  <h4 className="text-sm font-bold text-white leading-snug">{policy.name}</h4>
                  <p className="text-xs text-slate-400 mt-1 leading-relaxed line-clamp-2">{policy.description}</p>
                </button>
              ))}
            </div>
          </div>

          {/* Right: Policy Sliders & Deploy Sandbox */}
          <div className="lg:col-span-2 p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col justify-between min-h-[580px]">
            <div className="space-y-6">
              <div>
                <h3 className="text-lg font-bold text-white flex items-center gap-2">
                  <Sliders size={20} className="text-sky-400" />
                  <span>Configure Policy Levers</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">Adjust policy parameters to simulate stress outcomes</p>
              </div>

              {/* Scenario Name Input */}
              <div className="space-y-2">
                <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Scenario Label</label>
                <input
                  type="text"
                  placeholder={`e.g. UBI @ ₹${ubiTransfer} with ${ubiTaxIncrease}% Tax`}
                  value={scenarioName}
                  onChange={(e) => setScenarioName(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 px-4 py-3 rounded-xl text-sm text-slate-200 focus:outline-none focus:border-sky-500 font-mono"
                />
              </div>

              <div className="p-4 bg-slate-950 border border-slate-850 rounded-xl flex items-start gap-3">
                <Info size={18} className="text-sky-400 mt-0.5 shrink-0" />
                <p className="text-xs text-slate-400 leading-relaxed">
                  {selectedPolicy?.description}
                </p>
              </div>

              {/* Render parameters based on selected policy */}
              <div className="space-y-6 border-t border-slate-800 pt-6">
                {selectedPolicyName === "Universal Basic Income" && (
                  <>
                    <div className="space-y-2">
                      <div className="flex justify-between text-xs font-bold">
                        <span className="text-slate-400 uppercase tracking-wider">Monthly Transfer Amount</span>
                        <span className="text-sky-400 font-mono">₹{ubiTransfer} / month</span>
                      </div>
                      <input
                        type="range"
                        min="500"
                        max="5000"
                        step="100"
                        value={ubiTransfer}
                        onChange={(e) => setUbiTransfer(parseInt(e.target.value))}
                        className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-sky-500"
                      />
                      <div className="flex justify-between text-[10px] text-slate-600 font-mono">
                        <span>₹500</span>
                        <span>₹5000</span>
                      </div>
                    </div>

                    <div className="space-y-2">
                      <div className="flex justify-between text-xs font-bold">
                        <span className="text-slate-400 uppercase tracking-wider">High Earner Income Tax Surcharge</span>
                        <span className="text-sky-400 font-mono">{ubiTaxIncrease}%</span>
                      </div>
                      <input
                        type="range"
                        min="0"
                        max="20"
                        step="0.5"
                        value={ubiTaxIncrease}
                        onChange={(e) => setUbiTaxIncrease(parseFloat(e.target.value))}
                        className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-sky-500"
                      />
                      <div className="flex justify-between text-[10px] text-slate-600 font-mono">
                        <span>0% (No Surcharge)</span>
                        <span>20%</span>
                      </div>
                    </div>
                  </>
                )}

                {selectedPolicyName === "Fuel Subsidy Reduction" && (
                  <div className="space-y-2">
                    <div className="flex justify-between text-xs font-bold">
                      <span className="text-slate-400 uppercase tracking-wider">Fuel Price Subsidy Cut</span>
                      <span className="text-rose-400 font-mono">-{fuelCut}% (Price Hike)</span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      step="5"
                      value={fuelCut}
                      onChange={(e) => setFuelCut(parseInt(e.target.value))}
                      className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-rose-500"
                    />
                    <div className="flex justify-between text-[10px] text-slate-600 font-mono">
                      <span>0% (No change)</span>
                      <span>100% (Complete subsidy removal)</span>
                    </div>
                  </div>
                )}

                {selectedPolicyName === "GST Rate Increase" && (
                  <div className="space-y-2">
                    <div className="flex justify-between text-xs font-bold">
                      <span className="text-slate-400 uppercase tracking-wider">General GST Tax Hike</span>
                      <span className="text-rose-400 font-mono">+{gstIncrease}% Increase</span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="15"
                      step="0.5"
                      value={gstIncrease}
                      onChange={(e) => setGstIncrease(parseFloat(e.target.value))}
                      className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-rose-500"
                    />
                    <div className="flex justify-between text-[10px] text-slate-600 font-mono">
                      <span>0% (Baseline GST)</span>
                      <span>+15% GST Hike</span>
                    </div>
                  </div>
                )}

                {selectedPolicyName === "Electricity Tariff Revision" && (
                  <div className="space-y-2">
                    <div className="flex justify-between text-xs font-bold">
                      <span className="text-slate-400 uppercase tracking-wider">Tariff Rate adjustment</span>
                      <span className={`font-mono ${elecTariff < 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                        {elecTariff >= 0 ? `+${elecTariff}% Hike` : `${elecTariff}% Subsidy`}
                      </span>
                    </div>
                    <input
                      type="range"
                      min="-50"
                      max="100"
                      step="5"
                      value={elecTariff}
                      onChange={(e) => setElecTariff(parseInt(e.target.value))}
                      className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-sky-500"
                    />
                    <div className="flex justify-between text-[10px] text-slate-600 font-mono">
                      <span>-50% (Subsidy)</span>
                      <span>0% (Normal)</span>
                      <span>+100% (Double Tariffs)</span>
                    </div>
                  </div>
                )}

                {selectedPolicyName === "Curfew Implementation" && (
                  <div className="space-y-2">
                    <div className="flex justify-between text-xs font-bold">
                      <span className="text-slate-400 uppercase tracking-wider">Lockdown/Curfew Hours</span>
                      <span className="text-amber-400 font-mono">{curfewHours} hours / day</span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="24"
                      step="1"
                      value={curfewHours}
                      onChange={(e) => setCurfewHours(parseInt(e.target.value))}
                      className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500"
                    />
                    <div className="flex justify-between text-[10px] text-slate-600 font-mono">
                      <span>0 hrs (No curfew)</span>
                      <span>24 hrs (Full Lockdown)</span>
                    </div>
                  </div>
                )}

                {selectedPolicyName !== "Universal Basic Income" &&
                 selectedPolicyName !== "Fuel Subsidy Reduction" &&
                 selectedPolicyName !== "GST Rate Increase" &&
                 selectedPolicyName !== "Electricity Tariff Revision" &&
                 selectedPolicyName !== "Curfew Implementation" && (
                  <div className="space-y-4">
                    <div className="flex justify-between items-center">
                      <label className="text-xs font-bold text-slate-300 uppercase tracking-wider block">Custom Policy Directive Prompt</label>
                      <span className="text-[10px] text-sky-400 font-mono font-bold">Local LLM / Gemini Dynamic Graph Parsing</span>
                    </div>

                    <textarea
                      rows={5}
                      placeholder="Type your custom policy directive in plain text (e.g., 'Provide free solar panels to farmers and impose a 5% carbon tax on heavy factories')..."
                      value={customDesc}
                      onChange={(e) => setCustomDesc(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-750 focus:border-sky-400 px-4 py-3.5 rounded-xl text-xs text-slate-100 focus:outline-none font-mono leading-relaxed shadow-inner"
                    />

                    {/* Quick Sample Policy Starters */}
                    <div className="space-y-2">
                      <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block">Try Quick Sample Templates</span>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                        <button
                          type="button"
                          onClick={() => {
                            setScenarioName("Solar Irrigation Subsidy");
                            setCustomDesc("Provide 100% state subsidy on solar-powered irrigation water pumps for small and marginal farmers across all agricultural districts.");
                          }}
                          className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 hover:border-sky-500 text-left transition-all group"
                        >
                          <span className="font-bold text-sky-400 block text-[11px]">☀️ Solar Irrigation Subsidy</span>
                          <span className="text-[10px] text-slate-400 font-mono line-clamp-1">100% subsidy on solar water pumps for farmers</span>
                        </button>

                        <button
                          type="button"
                          onClick={() => {
                            setScenarioName("Rural Tech Youth Stipend");
                            setCustomDesc("Provide ₹3,000 monthly stipend and free AI laptops for college students and rural youth participating in digital skill bootcamps.");
                          }}
                          className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 hover:border-sky-500 text-left transition-all group"
                        >
                          <span className="font-bold text-sky-400 block text-[11px]">💻 Tech Stipend for Youth</span>
                          <span className="text-[10px] text-slate-400 font-mono line-clamp-1">₹3,000 monthly stipend + laptops for students</span>
                        </button>

                        <button
                          type="button"
                          onClick={() => {
                            setScenarioName("Universal Free Medicines");
                            setCustomDesc("Provide free OPD consultations, diagnostics, and essential medicines at all primary health centers for families earning under ₹5 Lakh.");
                          }}
                          className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 hover:border-sky-500 text-left transition-all group"
                        >
                          <span className="font-bold text-sky-400 block text-[11px]">🩺 Free Public Healthcare</span>
                          <span className="text-[10px] text-slate-400 font-mono line-clamp-1">Free OPD, tests & medicines for families</span>
                        </button>

                        <button
                          type="button"
                          onClick={() => {
                            setScenarioName("EV Gig Worker Subsidy");
                            setCustomDesc("Waive 100% road tax and offer ₹25,000 direct subsidy for delivery workers and auto drivers purchasing electric two-wheelers.");
                          }}
                          className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 hover:border-sky-500 text-left transition-all group"
                        >
                          <span className="font-bold text-sky-400 block text-[11px]">⚡ Electric Vehicle Subsidies</span>
                          <span className="text-[10px] text-slate-400 font-mono line-clamp-1">₹25,000 EV grant for gig delivery workers</span>
                        </button>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Deploy Action Bar */}
            <div className="border-t border-slate-800 pt-6 mt-6 flex justify-end">
              <button
                onClick={handleDeploy}
                disabled={deploying}
                className="flex items-center gap-2 px-6 py-4 bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-white font-bold rounded-xl transition-all shadow-lg shadow-sky-950/30 active:scale-95"
              >
                <CheckCircle size={18} />
                <span>
                  {deploying 
                    ? 'AI Analyzing Policy...' 
                    : selectedPolicyName === "Custom Policy" 
                      ? '✨ Analyze Custom Policy & Deploy Sim' 
                      : 'Deploy Policy & Start Sim'}
                </span>
              </button>
            </div>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Library Category Selector */}
          <div className="lg:col-span-1 p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col h-[650px]">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4">Policy Domains</h3>
            <div className="flex-1 overflow-y-auto space-y-2 pr-1">
              {Object.keys(policyLibrary || {}).map((cat) => (
                <button
                  key={cat}
                  onClick={() => {
                    setActiveCategory(cat);
                    setSearchQuery("");
                  }}
                  className={`w-full px-4 py-3 rounded-xl border text-[11px] font-bold text-left transition-all ${
                    activeCategory === cat && !searchQuery
                      ? 'bg-sky-600/10 border-sky-500 text-sky-400 font-extrabold'
                      : 'bg-slate-950 border-slate-850 text-slate-400 hover:bg-slate-800 hover:text-white'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          {/* Library Content Grid */}
          <div className="lg:col-span-3 space-y-6 flex flex-col h-[650px]">
            {/* Search and Header */}
            <div className="p-6 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col sm:flex-row justify-between items-center gap-4">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider shrink-0">
                {searchQuery ? `Search Results: "${searchQuery}"` : activeCategory}
              </h3>
              <input
                type="text"
                placeholder="Search 100+ policy scenarios..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full sm:w-80 bg-slate-950 border border-slate-800 px-4 py-2.5 rounded-xl text-xs text-slate-200 focus:outline-none focus:border-sky-500 font-mono"
              />
            </div>

            {/* Cards Grid Scrollable Container */}
            <div className="flex-1 overflow-y-auto pr-1 grid grid-cols-1 md:grid-cols-2 gap-4">
              {(() => {
                let items: any[] = [];
                if (searchQuery) {
                  const query = searchQuery.toLowerCase();
                  Object.entries(policyLibrary || {}).forEach(([cat, list]: [string, any]) => {
                    list.forEach((item: any) => {
                      if (item.name.toLowerCase().includes(query) || item.description.toLowerCase().includes(query)) {
                        items.push({ ...item, cat });
                      }
                    });
                  });
                } else {
                  items = (policyLibrary || {})[activeCategory] || [];
                }

                if (items.length === 0) {
                  return (
                    <div className="col-span-full flex flex-col items-center justify-center p-12 bg-slate-900 border border-slate-800 rounded-2xl text-slate-500 h-80">
                      No policy scenarios match your search query.
                    </div>
                  );
                }

                return items.map((item, idx) => (
                  <div key={idx} className="p-5 bg-slate-900 border border-slate-800 rounded-2xl shadow-lg flex flex-col justify-between space-y-4 hover:border-slate-700 transition-all">
                    <div className="space-y-2">
                      <div className="flex justify-between items-start gap-2">
                        <h4 className="text-sm font-bold text-white leading-snug">{item.name}</h4>
                        <span className={`px-2 py-0.5 rounded text-[8px] font-bold uppercase tracking-wider border shrink-0 ${
                          item.severity === "Major" ? "bg-rose-500/10 text-rose-400 border-rose-500/20" :
                          item.severity === "Moderate" ? "bg-amber-500/10 text-amber-400 border-amber-500/20" :
                          "bg-sky-500/10 text-sky-400 border-sky-500/20"
                        }`}>
                          {item.severity}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 leading-relaxed font-mono line-clamp-3">{item.description}</p>
                    </div>

                    <div className="space-y-2 text-[10px] border-t border-slate-800 pt-3">
                      <div>
                        <span className="text-slate-500 font-bold uppercase tracking-wider block mb-1">Key Stakeholders</span>
                        <div className="flex flex-wrap gap-1">
                          {item.stakeholders.map((sh: string, i: number) => (
                            <span key={i} className="px-1.5 py-0.5 rounded bg-slate-950 text-slate-400 border border-slate-850 font-medium">
                              {sh}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-850">
                        <span className="text-amber-550/80 font-bold uppercase tracking-wider block mb-0.5 text-[8px]">Simulation Trade-off</span>
                        <p className="text-slate-400 font-mono text-[9px] leading-relaxed">{item.trade_offs}</p>
                      </div>

                      <div>
                        <span className="text-slate-500 font-bold uppercase tracking-wider block mb-1">Suggested Metrics</span>
                        <div className="flex flex-wrap gap-1">
                          {item.suggested_metrics.map((sm: string, i: number) => (
                            <span key={i} className="px-1.5 py-0.5 rounded bg-sky-950/20 text-sky-400 border border-sky-950/30 font-medium">
                              {sm}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>

                    <button
                      onClick={() => handleSelectFromLibrary(item)}
                      className="w-full py-2.5 bg-sky-600 hover:bg-sky-500 text-white font-bold text-xs rounded-xl transition-all shadow-md active:scale-95 text-center block"
                    >
                      Select & Customize
                    </button>
                  </div>
                ));
              })()}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
