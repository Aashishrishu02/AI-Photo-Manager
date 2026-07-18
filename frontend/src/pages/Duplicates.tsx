import { useEffect, useState } from 'react';
import { Layers, CheckCircle, Trash2, ShieldAlert, Sparkles, RefreshCw } from 'lucide-react';

interface DuplicatePhoto {
  id: string;
  file_name: string;
  file_size: number;
  mime_type: string;
  width: number;
  height: number;
  captured_at: string;
  storage_type: string;
  quality_score: number | null;
  blur_score: number | null;
  distance_to_primary?: number;
}

interface DuplicateGroup {
  type: 'exact' | 'near';
  hash?: string;
  primary_id?: string;
  photos: DuplicatePhoto[];
}

export default function Duplicates() {
  const [exactGroups, setExactGroups] = useState<DuplicateGroup[]>([]);
  const [nearGroups, setNearGroups] = useState<DuplicateGroup[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchDuplicates = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/duplicates');
      if (res.ok) {
        const data = await res.json();
        setExactGroups(data.exact || []);
        setNearGroups(data.near || []);
      }
    } catch (err) {
      console.error("Error fetching duplicates:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDuplicates();
  }, []);

  const formatSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  const handleResolveGroup = async (photoIds: string[], strategy: string) => {
    try {
      const res = await fetch('/api/duplicates/resolve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          photo_ids: photoIds,
          strategy: strategy
        })
      });
      if (res.ok) {
        alert("Duplicate group resolved successfully!");
        fetchDuplicates();
      }
    } catch (err) {
      console.error("Error resolving duplicate group:", err);
    }
  };

  const handleDeleteIndividual = async (photoId: string) => {
    if (!confirm("Move this duplicate copy to trash?")) return;
    try {
      const res = await fetch(`/api/photos/${photoId}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        fetchDuplicates();
      }
    } catch (err) {
      console.error("Error deleting individual photo:", err);
    }
  };

  const renderGroup = (group: DuplicateGroup, idx: number) => {
    const photoIds = group.photos.map(p => p.id);
    return (
      <div key={idx} className="glass-panel p-6 rounded-xl border border-white/5 space-y-4 animate-fadeIn">
        <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 border-b border-white/5 pb-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className={`px-2 py-0.5 text-[10px] font-bold uppercase rounded ${group.type === 'exact' ? 'bg-red-500/20 text-red-400 border border-red-500/25' : 'bg-purple-500/20 text-purple-400 border border-purple-500/25'}`}>
                {group.type === 'exact' ? 'Exact Duplicate (SHA256)' : 'Near Duplicate (Visual Match)'}
              </span>
              {group.hash && <span className="text-[10px] font-mono text-slate-500">SHA: {group.hash.substring(0, 12)}</span>}
            </div>
            <p className="text-xs text-slate-400">Total size: {formatSize(group.photos.reduce((sum, p) => sum + p.file_size, 0))}</p>
          </div>

          {/* Action buttons */}
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => handleResolveGroup(photoIds, 'keep_best_quality')}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-white/5 border border-white/10 hover:border-purple-500/30 text-[11px] font-semibold rounded-lg transition-all"
            >
              <Sparkles className="w-3.5 h-3.5 text-purple-400" />
              <span>Keep Best Quality</span>
            </button>
            <button
              onClick={() => handleResolveGroup(photoIds, 'keep_newest')}
              className="px-3 py-1.5 bg-white/5 border border-white/10 hover:border-purple-500/30 text-[11px] font-semibold rounded-lg transition-all"
            >
              Keep Newest
            </button>
            <button
              onClick={() => handleResolveGroup(photoIds, 'delete_all_but_one')}
              className="px-3 py-1.5 bg-red-600/10 hover:bg-red-600/20 border border-red-500/20 text-red-300 text-[11px] font-semibold rounded-lg transition-all"
            >
              Merge (Delete copies)
            </button>
          </div>
        </div>

        {/* Photos grid list */}
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-6">
          {group.photos.map((photo) => (
            <div key={photo.id} className="relative rounded-lg overflow-hidden border border-white/5 bg-white/2.5 group flex flex-col justify-between">
              {/* Photo preview wrapper */}
              <div className="relative h-48 bg-black/30 overflow-hidden">
                <img
                  src={`/api/photos/${photo.id}/file`}
                  alt={photo.file_name}
                  className="w-full h-full object-cover"
                />
                
                <button
                  onClick={() => handleDeleteIndividual(photo.id)}
                  className="absolute top-2 right-2 p-2 bg-red-600/90 text-white rounded-lg opacity-0 group-hover:opacity-100 transition-opacity hover:bg-red-500 shadow-md"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>

              {/* Photo Metadata Details */}
              <div className="p-3 text-xs space-y-2 flex-1 flex flex-col justify-between">
                <div className="space-y-1">
                  <div className="font-semibold text-white truncate">{photo.file_name}</div>
                  <div className="text-slate-400">Size: {formatSize(photo.file_size)} | {photo.width}×{photo.height}</div>
                  <div className="text-[10px] text-slate-500">Date: {photo.captured_at ? new Date(photo.captured_at).toLocaleDateString() : 'Unknown'}</div>
                </div>

                <div className="flex gap-2 items-center justify-between pt-2 border-t border-white/5 text-[10px] text-slate-400">
                  <span>Source: <strong className="text-slate-300 text-[9px] font-semibold">{photo.storage_type}</strong></span>
                  {photo.quality_score !== null && (
                    <span className="flex items-center gap-0.5">
                      Quality: <strong className="text-purple-400">{Math.round(photo.quality_score * 100)}%</strong>
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Header controls */}
      <div className="flex items-center justify-between glass-panel p-4 rounded-xl">
        <div className="flex items-center gap-2">
          <Layers className="w-5 h-5 text-purple-400" />
          <h2 className="text-lg font-semibold">Duplicate Library Manager</h2>
        </div>
        
        <button
          onClick={fetchDuplicates}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-white/5 hover:bg-white/10 rounded-lg border border-white/10 text-xs font-semibold"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh</span>
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-24">
          <RefreshCw className="w-8 h-8 animate-spin text-purple-500" />
        </div>
      ) : exactGroups.length === 0 && nearGroups.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-24 glass-panel rounded-xl text-center space-y-4">
          <CheckCircle className="w-12 h-12 text-teal-400" />
          <div className="space-y-1">
            <h3 className="text-base font-semibold text-white">Your library is clean!</h3>
            <p className="text-xs text-slate-400">No duplicate or near-duplicate copies identified in your photo collections.</p>
          </div>
        </div>
      ) : (
        <div className="space-y-8">
          {/* Warn notice */}
          <div className="flex gap-3 p-4 rounded-xl border border-amber-500/20 bg-amber-500/10 text-amber-300 text-xs">
            <ShieldAlert className="w-5 h-5 flex-shrink-0" />
            <p className="leading-relaxed">
              Trashing duplicate photos moves them to the **Trash Folder**. They can be recovered within 30 days or purged permanently. We recommend reviewing near-duplicates closely before bulk trashing.
            </p>
          </div>

          {/* Exact Groups section */}
          {exactGroups.length > 0 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider">Exact matches (SHA256 identical)</h3>
              {exactGroups.map((group, idx) => renderGroup(group, idx))}
            </div>
          )}

          {/* Near Groups section */}
          {nearGroups.length > 0 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider">Near-duplicates (Visual similarity)</h3>
              {nearGroups.map((group, idx) => renderGroup(group, idx))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
