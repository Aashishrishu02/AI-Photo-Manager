import { useEffect, useState } from 'react';
import { Image, Trash2, HardDrive, Users, FileText, ShoppingBag, Dog, Plane, RefreshCw, Layers } from 'lucide-react';

interface StatsData {
  total_images: number;
  trash_images: number;
  storage_used_bytes: number;
  people_count: number;
  document_count: number;
  receipt_count: number;
  pet_count: number;
  travel_count: number;
  exact_duplicates_count: number;
  recently_imported: Array<{
    id: string;
    file_name: string;
    category: string;
    created_at: string;
  }>;
}

interface DashboardProps {
  onNavigate: (tab: string) => void;
}

export default function Dashboard({ onNavigate }: DashboardProps) {
  const [stats, setStats] = useState<StatsData | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchStats = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/stats');
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (err) {
      console.error("Error fetching stats:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const formatSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-120px)]">
        <RefreshCw className="w-8 h-8 animate-spin text-purple-500" />
      </div>
    );
  }

  const statCards = [
    { title: 'Total Images', value: stats?.total_images || 0, icon: Image, color: 'text-blue-400', bg: 'bg-blue-500/10', tab: 'photos' },
    { title: 'Trash Folder', value: stats?.trash_images || 0, icon: Trash2, color: 'text-red-400', bg: 'bg-red-500/10', tab: 'trash' },
    { title: 'Storage Used', value: formatSize(stats?.storage_used_bytes || 0), icon: HardDrive, color: 'text-emerald-400', bg: 'bg-emerald-500/10', tab: 'settings' },
    { title: 'Face Clusters', value: stats?.people_count || 0, icon: Users, color: 'text-purple-400', bg: 'bg-purple-500/10', tab: 'people' },
  ];

  const categoryStats = [
    { name: 'Documents', count: stats?.document_count || 0, icon: FileText, color: 'text-amber-400' },
    { name: 'Receipts', count: stats?.receipt_count || 0, icon: ShoppingBag, color: 'text-rose-400' },
    { name: 'Pets', count: stats?.pet_count || 0, icon: Dog, color: 'text-indigo-400' },
    { name: 'Travel', count: stats?.travel_count || 0, icon: Plane, color: 'text-cyan-400' },
  ];

  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Welcome banner */}
      <div className="relative overflow-hidden rounded-2xl glass-panel p-8">
        <div className="absolute top-0 right-0 w-80 h-80 bg-purple-600/10 rounded-full blur-3xl -z-10" />
        <div className="absolute bottom-0 left-10 w-60 h-60 bg-teal-600/10 rounded-full blur-3xl -z-10" />
        <h1 className="text-3xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-purple-400 to-teal-400">
          AI-Powered Photo Engine
        </h1>
        <p className="mt-2 text-slate-400 max-w-xl">
          Organize, search, and analyze your photos automatically using state-of-the-art CLIP categorization, EasyOCR indexing, and FaceNet recognition.
        </p>
      </div>

      {/* Primary stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {statCards.map((card, i) => (
          <button
            key={i}
            onClick={() => onNavigate(card.tab)}
            className="flex items-center justify-between p-6 rounded-xl glass-card transition-all text-left w-full group"
          >
            <div className="space-y-1">
              <span className="text-sm font-medium text-slate-400">{card.title}</span>
              <div className="text-2xl font-bold">{card.value}</div>
            </div>
            <div className={`p-3 rounded-lg ${card.bg} ${card.color} group-hover:scale-110 transition-transform`}>
              <card.icon className="w-6 h-6" />
            </div>
          </button>
        ))}
      </div>

      {/* Category breakdown & duplicates */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Category analysis */}
        <div className="lg:col-span-2 glass-panel p-6 rounded-xl space-y-6">
          <h3 className="text-lg font-semibold tracking-wide">Category Distribution</h3>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {categoryStats.map((cat, i) => (
              <div key={i} className="p-4 rounded-lg bg-white/5 border border-white/5 flex flex-col items-center justify-center space-y-2">
                <cat.icon className={`w-8 h-8 ${cat.color}`} />
                <span className="text-xs font-semibold text-slate-400">{cat.name}</span>
                <span className="text-xl font-bold">{cat.count}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Duplicates block */}
        <div className="glass-panel p-6 rounded-xl flex flex-col justify-between">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold">Clean Library</h3>
              <Layers className="w-5 h-5 text-purple-400" />
            </div>
            <p className="text-sm text-slate-400">
              Identify and resolve exact matches (SHA256) and burst shot near-duplicates (pHash + CLIP cosine similarity) to clean storage space.
            </p>
          </div>
          
          <div className="mt-6 p-4 rounded-lg bg-purple-500/10 border border-purple-500/20 flex justify-between items-center">
            <div>
              <div className="text-sm text-slate-400">Exact Duplicates</div>
              <div className="text-2xl font-bold text-purple-300">{stats?.exact_duplicates_count || 0}</div>
            </div>
            <button
              onClick={() => onNavigate('duplicates')}
              className="px-4 py-2 bg-purple-600 hover:bg-purple-500 active:bg-purple-700 transition-colors text-xs font-semibold rounded-lg"
            >
              Resolve
            </button>
          </div>
        </div>
      </div>

      {/* Recently Imported */}
      <div className="glass-panel p-6 rounded-xl space-y-4">
        <h3 className="text-lg font-semibold">Recently Processed</h3>
        {stats?.recently_imported && stats.recently_imported.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-white/10 text-slate-400">
                  <th className="py-2">File Name</th>
                  <th className="py-2">Auto Category</th>
                  <th className="py-2">Import Time</th>
                  <th className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                {stats.recently_imported.map((item) => (
                  <tr key={item.id} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                    <td className="py-3 font-medium">{item.file_name}</td>
                    <td className="py-3">
                      <span className="px-2 py-0.5 text-xs font-semibold rounded bg-white/10 text-slate-300">
                        {item.category || 'Processing'}
                      </span>
                    </td>
                    <td className="py-3 text-slate-400">
                      {new Date(item.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 text-right">
                      <button
                        onClick={() => onNavigate('photos')}
                        className="text-purple-400 hover:text-purple-300 text-xs font-semibold"
                      >
                        View in Gallery
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="py-8 text-center text-slate-400 text-sm">
            No photos indexed yet. Go to <button onClick={() => onNavigate('settings')} className="text-purple-400 hover:underline">Settings</button> to scan directories or trigger simulated imports.
          </div>
        )}
      </div>
    </div>
  );
}
