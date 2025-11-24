import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { Shield, Wifi, Lock, Server, Activity, RefreshCw, AlertTriangle, ChevronRight, ChevronDown, Globe, Cpu, Github } from 'lucide-react';

const API_URL = 'http://localhost:8000/api';

const CATEGORIES = {
  "5G": ["Vendor CVEs", "5G Core", "O-RAN", "CISA Alerts", "Threat Intel", "Cloud Native"],
  "Identity": ["Entra"],
  "Network Security": ["Zscaler", "A10 Load Balancer"],
  "Nepal": ["Cyber Security Issues"],
  "AI Security Intel": [
    "Telecom",
    "Prompt Injection",
    "Data Extraction",
    "Adversarial Attacks",
    "Supply Chain Poisoning",
    "AI-Assisted Recon",
    "AI Social Engineering",
    "API & Platform Abuse",
    "Agent Attacks",
    "AI Malware",
    "Credential Automation"
  ]
};

const CATEGORY_ICONS = {
  "5G": Wifi,
  "Identity": Lock,
  "Network Security": Server,
  "Nepal": Globe,
  "AI Security Intel": Cpu
};

function App() {
  const [news, setNews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeCategory, setActiveCategory] = useState('5G');
  const [activeSubcategory, setActiveSubcategory] = useState('All');
  const [expandedCategory, setExpandedCategory] = useState('5G');

  const fetchNews = async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_URL}/news`, { timeout: 5000 });
      if (Array.isArray(res.data)) {
        setNews(res.data);
      } else {
        setNews([]);
      }
    } catch (err) {
      console.error("Failed to fetch news:", err);
      setNews([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchNews();
    const interval = setInterval(fetchNews, 60000);
    return () => clearInterval(interval);
  }, []);

  const toggleCategory = (category) => {
    if (expandedCategory === category) {
      setExpandedCategory(null);
    } else {
      setExpandedCategory(category);
      setActiveCategory(category);
      setActiveSubcategory('All');
    }
  };

  const handleSubcategoryClick = (e, category, sub) => {
    e.stopPropagation();
    setActiveCategory(category);
    setActiveSubcategory(sub);
  };

  const filteredNews = news.filter(item => {
    if (item.category !== activeCategory) return false;
    if (activeSubcategory !== 'All' && item.subcategory !== activeSubcategory) return false;
    return true;
  });

  return (
    <div className="flex h-screen bg-slate-900 text-slate-100 font-sans overflow-hidden">
      {/* Sidebar */}
      <aside className="w-72 bg-slate-950 border-r border-slate-800 flex flex-col overflow-y-auto custom-scrollbar">
        <div className="p-6 border-b border-slate-800 sticky top-0 bg-slate-950 z-10">
          <h1 className="text-xl font-bold bg-gradient-to-r from-red-500 to-orange-500 bg-clip-text text-transparent flex items-center gap-2">
            <Shield className="text-red-500" /> VulnIntel
          </h1>
        </div>

        <nav className="flex-1 p-4 space-y-2">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Dashboards</div>

          {Object.entries(CATEGORIES).map(([category, subcategories]) => {
            const Icon = CATEGORY_ICONS[category];
            const isExpanded = expandedCategory === category;
            const isActive = activeCategory === category;

            return (
              <div key={category} className="space-y-1">
                <button
                  onClick={() => toggleCategory(category)}
                  className={`w-full flex items-center justify-between px-4 py-3 rounded-lg transition-all ${isActive
                    ? 'bg-slate-800 text-white border border-slate-700'
                    : 'text-slate-400 hover:bg-slate-900 hover:text-slate-200'
                    }`}
                >
                  <div className="flex items-center gap-3">
                    <Icon size={18} className={isActive ? "text-blue-400" : ""} />
                    <span className="font-medium">{category}</span>
                  </div>
                  {isExpanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                </button>

                {isExpanded && (
                  <div className="pl-4 space-y-1 border-l-2 border-slate-800 ml-4">
                    <button
                      onClick={(e) => handleSubcategoryClick(e, category, 'All')}
                      className={`w-full text-left px-4 py-2 text-sm rounded-md transition-colors ${activeSubcategory === 'All'
                        ? 'bg-blue-500/10 text-blue-400 font-medium'
                        : 'text-slate-500 hover:text-slate-300 hover:bg-slate-900'
                        }`}
                    >
                      All
                    </button>
                    {subcategories.map((sub) => (
                      <button
                        key={sub}
                        onClick={(e) => handleSubcategoryClick(e, category, sub)}
                        className={`w-full text-left px-4 py-2 text-sm rounded-md transition-colors ${activeSubcategory === sub
                          ? 'bg-blue-500/10 text-blue-400 font-medium'
                          : 'text-slate-500 hover:text-slate-300 hover:bg-slate-900'
                          }`}
                      >
                        {sub}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 sticky bottom-0 bg-slate-950">
          <button
            onClick={fetchNews}
            className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 rounded-lg text-sm transition-colors"
          >
            <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
            Refresh Data
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header className="h-16 border-b border-slate-800 flex items-center justify-between px-8 bg-slate-900/50 backdrop-blur-sm">
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            {activeCategory} <span className="text-slate-600 text-lg font-normal">/ {activeSubcategory}</span>
          </h2>
          <div className="text-sm text-slate-400">
            Last 7 Days
          </div>
        </header>

        {/* News Feed */}
        <div className="flex-1 overflow-y-auto p-8 custom-scrollbar">
          {loading && news.length === 0 ? (
            <div className="flex items-center justify-center h-64 text-slate-500">
              <RefreshCw className="animate-spin mr-2" /> Loading intelligence...
            </div>
          ) : filteredNews.length > 0 ? (
            <div className="grid gap-4">
              {filteredNews.map((item, idx) => (
                <a
                  key={idx}
                  href={item.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block p-5 bg-slate-800/50 border border-slate-700/50 rounded-xl hover:border-slate-600 hover:bg-slate-800 transition-all group"
                >
                  <div className="flex justify-between items-start mb-2">
                    <div className="flex items-center gap-2">
                      <span className={`px-2 py-0.5 text-xs font-bold rounded ${item.source === 'GitHub' ? 'bg-slate-700 text-yellow-400 border border-yellow-500/30' : 'bg-slate-700 text-slate-300'}`}>
                        {item.subcategory}
                      </span>
                      <span className="text-xs text-slate-500">{new Date(item.published).toLocaleDateString()}</span>
                    </div>
                    {item.source === 'GitHub' ? <Github size={16} className="text-white" /> : <ChevronRight size={16} className="text-slate-600 group-hover:text-white transition-colors" />}
                  </div>
                  <h3 className="text-lg font-semibold text-slate-200 group-hover:text-blue-400 transition-colors mb-2">
                    {item.title}
                  </h3>
                  <p className="text-sm text-slate-400 mb-3 line-clamp-3">
                    {item.summary?.replace(/<[^>]*>/g, '') || 'No summary available.'}
                  </p>
                  <div className="text-sm text-slate-500 flex items-center gap-2">
                    {item.source === 'GitHub' && <Github size={12} />}
                    Source: {item.source}
                  </div>
                </a>
              ))}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-slate-500 border-2 border-dashed border-slate-800 rounded-xl">
              <Activity size={48} className="mb-4 opacity-20" />
              <p>No vulnerabilities found for {activeSubcategory} in the last 7 days.</p>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
