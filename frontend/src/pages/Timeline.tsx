import { useEffect, useState } from 'react';
import { Calendar, RefreshCw } from 'lucide-react';

interface TimelineGroup {
  date_label: string;
  count: number;
  cover_photo_id: string | null;
}

interface TimelineProps {
  onPhotoClick: (photoId: string) => void;
  onNavigateToGalleryWithFilter: (category: string, dateLabel: string) => void;
}

export default function Timeline({ onPhotoClick }: TimelineProps) {
  const [groups, setGroups] = useState<TimelineGroup[]>([]);
  const [viewMode, setViewMode] = useState<string>('day'); // 'year' | 'month' | 'day'
  const [loading, setLoading] = useState(true);

  const fetchTimeline = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/timeline?view_mode=${viewMode}`);
      if (res.ok) {
        const data = await res.json();
        setGroups(data);
      }
    } catch (err) {
      console.error("Error fetching timeline:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTimeline();
  }, [viewMode]);

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Timeline Controls */}
      <div className="flex items-center justify-between glass-panel p-4 rounded-xl">
        <div className="flex items-center gap-2">
          <Calendar className="w-5 h-5 text-purple-400" />
          <h2 className="text-lg font-semibold">Chronological History</h2>
        </div>
        
        <div className="flex bg-white/5 border border-white/10 rounded-lg p-0.5">
          {['day', 'month', 'year'].map((mode) => (
            <button
              key={mode}
              onClick={() => setViewMode(mode)}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md uppercase transition-colors ${viewMode === mode ? 'bg-purple-500/20 text-purple-400 border border-purple-500/10' : 'text-slate-400 hover:text-white'}`}
            >
              {mode === 'day' ? 'Days' : mode === 'month' ? 'Months' : 'Years'}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-24">
          <RefreshCw className="w-8 h-8 animate-spin text-purple-500" />
        </div>
      ) : groups.length > 0 ? (
        <div className="relative pl-6 border-l border-white/10 space-y-8 max-w-2xl mx-auto">
          {groups.map((group, idx) => (
            <div key={idx} className="relative group animate-fadeIn">
              {/* Timeline Dot marker */}
              <div className="absolute -left-[31px] top-1.5 w-4 h-4 rounded-full border border-purple-500 bg-[#090a0f] timeline-dot shadow-sm" />
              
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-4 rounded-xl glass-card transition-transform hover:translate-x-1 duration-200">
                <div className="space-y-1">
                  <h3 className="text-lg font-bold text-white tracking-wide">
                    {viewMode === 'day' 
                      ? new Date(group.date_label).toLocaleDateString(undefined, { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })
                      : viewMode === 'month' 
                      ? new Date(group.date_label + "-02").toLocaleDateString(undefined, { year: 'numeric', month: 'long' }) // append day to parse safely
                      : group.date_label
                    }
                  </h3>
                  <p className="text-xs text-slate-400 font-medium">
                    {group.count} {group.count === 1 ? 'photo' : 'photos'} captured in this period
                  </p>
                </div>
                
                {group.cover_photo_id && (
                  <button 
                    onClick={() => onPhotoClick(group.cover_photo_id!)}
                    className="relative overflow-hidden w-28 h-20 rounded-lg border border-white/10 group cursor-pointer hover:border-purple-500/40"
                  >
                    <img
                      src={`/api/photos/${group.cover_photo_id}/file`}
                      alt="Cover"
                      className="w-full h-full object-cover transition-transform group-hover:scale-110 duration-300"
                    />
                    <div className="absolute inset-0 bg-black/30 group-hover:bg-transparent transition-colors flex items-center justify-center text-[10px] font-bold text-white uppercase tracking-wider">
                      Browse
                    </div>
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="py-24 text-center glass-panel rounded-xl text-slate-400 text-sm">
          No dated photo history found.
        </div>
      )}
    </div>
  );
}
