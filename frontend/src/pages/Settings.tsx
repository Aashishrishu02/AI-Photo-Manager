import React, { useEffect, useState } from 'react';
import { Settings as SettingsIcon, FolderOpen, RefreshCw, Trash2, CheckCircle2, Play } from 'lucide-react';

interface SyncSource {
  id: string;
  type: string;
  path_or_account: string;
  last_sync_at: string | null;
  status: string;
}

export default function Settings() {
  const [sources, setSources] = useState<SyncSource[]>([]);
  const [localPath, setLocalPath] = useState('');
  const [googleAccount, setGoogleAccount] = useState('demo_account@gmail.com');
  const [loading, setLoading] = useState(false);

  const fetchSources = async () => {
    try {
      const res = await fetch('/api/sync/sources');
      if (res.ok) {
        const data = await res.json();
        setSources(data);
      }
    } catch (err) {
      console.error("Error fetching sync sources:", err);
    }
  };

  useEffect(() => {
    fetchSources();
    // Poll sources every 5 seconds to show active sync states (SYNCING, IDLE)
    const interval = setInterval(fetchSources, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleAddLocal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!localPath.trim()) return;
    setLoading(true);
    try {
      const res = await fetch('/api/import/local', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: localPath.trim() })
      });
      if (res.ok) {
        setLocalPath('');
        fetchSources();
      }
    } catch (err) {
      console.error("Error adding local source:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleSimulateGoogle = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/import/google', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          account: googleAccount,
          simulate: true
        })
      });
      if (res.ok) {
        fetchSources();
      }
    } catch (err) {
      console.error("Error simulating google photos import:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteSource = async (sourceId: string) => {
    try {
      const res = await fetch(`/api/sync/sources/${sourceId}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        fetchSources();
      }
    } catch (err) {
      console.error("Error deleting source:", err);
    }
  };

  const handleManualSync = async (sourceId: string) => {
    try {
      await fetch(`/api/sync/sources/${sourceId}/trigger`, {
        method: 'POST'
      });
      fetchSources();
    } catch (err) {
      console.error("Error triggering manual sync:", err);
    }
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto animate-fadeIn">
      {/* Header controls */}
      <div className="flex items-center gap-2 border-b border-white/5 pb-4">
        <SettingsIcon className="w-6 h-6 text-purple-400" />
        <h2 className="text-xl font-bold text-white">System Settings & Connections</h2>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {/* Local Folder mount */}
        <div className="glass-panel p-6 rounded-xl space-y-4">
          <div className="flex items-center gap-2">
            <FolderOpen className="w-5 h-5 text-purple-400" />
            <h3 className="font-semibold text-white">Index Local Folder</h3>
          </div>
          <p className="text-xs text-slate-400 leading-relaxed">
            Scan directories recursively. Supported extensions: JPEG, PNG, WEBP, GIF. Provide the absolute system folder path.
          </p>
          
          <form onSubmit={handleAddLocal} className="space-y-3 pt-2">
            <input
              type="text"
              placeholder="/app/data/uploads (or custom folder path)"
              value={localPath}
              onChange={(e) => setLocalPath(e.target.value)}
              className="w-full bg-[#0a0b10] border border-white/10 rounded-lg p-2.5 text-sm text-white focus:outline-none focus:border-purple-500"
            />
            <button
              type="submit"
              disabled={loading || !localPath.trim()}
              className="w-full px-4 py-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white rounded-lg text-xs font-bold transition-colors"
            >
              Add and Scan Path
            </button>
          </form>
        </div>

        {/* Google Photos Simulator */}
        <div className="glass-panel p-6 rounded-xl space-y-4 justify-between flex flex-col">
          <div>
            <div className="flex items-center gap-2">
              <RefreshCw className="w-5 h-5 text-teal-400" />
              <h3 className="font-semibold text-white">Google Photos Sync Portal</h3>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed mt-2">
              Connect to your Google Photos Library. To test the processing pipeline instantly without OAuth configuration, trigger the **Developer Sync Simulator**.
            </p>
          </div>
          
          <div className="space-y-3 pt-4">
            <input
              type="email"
              value={googleAccount}
              onChange={(e) => setGoogleAccount(e.target.value)}
              placeholder="developer@gmail.com"
              className="w-full bg-[#0a0b10] border border-white/10 rounded-lg p-2.5 text-sm text-white focus:outline-none focus:border-purple-500"
            />
            <button
              type="button"
              onClick={handleSimulateGoogle}
              disabled={loading}
              className="w-full px-4 py-2 bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white rounded-lg text-xs font-bold transition-colors"
            >
              Simulate Google Photos Import
            </button>
          </div>
        </div>
      </div>

      {/* Sync Sources status list */}
      <div className="glass-panel p-6 rounded-xl space-y-4">
        <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider">Sync Source Statuses</h3>
        
        {sources.length > 0 ? (
          <div className="divide-y divide-white/5">
            {sources.map((s) => (
              <div key={s.id} className="py-4 flex flex-col sm:flex-row justify-between sm:items-center gap-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className={`px-2 py-0.5 text-[9px] font-bold uppercase rounded ${s.type === 'LOCAL_DIR' ? 'bg-purple-500/20 text-purple-400' : 'bg-teal-500/20 text-teal-400'}`}>
                      {s.type === 'LOCAL_DIR' ? 'Local Drive' : 'Google Photos'}
                    </span>
                    <span className="text-sm font-semibold text-white">{s.path_or_account}</span>
                  </div>
                  <div className="text-[10px] text-slate-500">
                    Last sync: {s.last_sync_at ? new Date(s.last_sync_at).toLocaleString() : 'Never'}
                  </div>
                </div>

                <div className="flex items-center gap-4">
                  <div className="flex items-center gap-1.5">
                    {s.status === 'SYNCING' ? (
                      <span className="flex items-center gap-1 text-[10px] text-yellow-400 font-semibold">
                        <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                        Scanning...
                      </span>
                    ) : s.status === 'FAILED' ? (
                      <span className="text-[10px] text-red-400 font-semibold">Failed</span>
                    ) : (
                      <span className="flex items-center gap-1 text-[10px] text-emerald-400 font-semibold">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        Completed
                      </span>
                    )}
                  </div>

                  <div className="flex gap-2">
                    <button
                      onClick={() => handleManualSync(s.id)}
                      disabled={s.status === 'SYNCING'}
                      className="p-1.5 bg-white/5 border border-white/10 hover:border-purple-500/30 text-purple-400 rounded-lg disabled:opacity-50"
                      title="Sync Now"
                    >
                      <Play className="w-3.5 h-3.5 fill-purple-400/20" />
                    </button>
                    <button
                      onClick={() => handleDeleteSource(s.id)}
                      className="p-1.5 bg-red-600/10 border border-red-500/10 hover:bg-red-600/20 text-red-400 rounded-lg"
                      title="Remove source"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="py-8 text-center text-slate-500 text-xs italic">
            No registered local directories or Google Photos accounts.
          </div>
        )}
      </div>
    </div>
  );
}
