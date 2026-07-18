import { useEffect, useState } from 'react';
import { Users, Edit2, Trash2, GitMerge, ArrowLeft, RefreshCw } from 'lucide-react';

interface PersonItem {
  id: string;
  name: string;
  face_count: number;
  cover_face_id: string | null;
}

interface PhotoItem {
  id: string;
  file_name: string;
  captured_at: string;
  category: string;
}

interface PeopleProps {
  onPhotoClick: (photoId: string) => void;
}

export default function People({ onPhotoClick }: PeopleProps) {
  const [people, setPeople] = useState<PersonItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPerson, setSelectedPerson] = useState<PersonItem | null>(null);
  const [personPhotos, setPersonPhotos] = useState<PhotoItem[]>([]);
  const [photosLoading, setPhotosLoading] = useState(false);
  
  // Modals / Edit state
  const [editingName, setEditingName] = useState(false);
  const [newName, setNewName] = useState('');
  const [showMergeModal, setShowMergeModal] = useState(false);
  const [mergeTargetId, setMergeTargetId] = useState('');

  const fetchPeople = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/people');
      if (res.ok) {
        const data = await res.json();
        setPeople(data);
      }
    } catch (err) {
      console.error("Error fetching people:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPeople();
  }, []);

  const selectPerson = async (person: PersonItem) => {
    setSelectedPerson(person);
    setEditingName(false);
    setNewName(person.name);
    setPhotosLoading(true);
    try {
      const res = await fetch(`/api/people/${person.id}/photos`);
      if (res.ok) {
        const data = await res.json();
        setPersonPhotos(data);
      }
    } catch (err) {
      console.error("Error loading photos for person:", err);
    } finally {
      setPhotosLoading(false);
    }
  };

  const handleRename = async () => {
    if (!selectedPerson || !newName.trim()) return;
    try {
      const res = await fetch(`/api/people/${selectedPerson.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newName })
      });
      if (res.ok) {
        setSelectedPerson({ ...selectedPerson, name: newName });
        fetchPeople();
        setEditingName(false);
      }
    } catch (err) {
      console.error("Error renaming person:", err);
    }
  };

  const handleDelete = async (personId: string) => {
    if (!confirm("Are you sure you want to delete this person? This does not delete their photos, it just ungroups their face cluster.")) return;
    try {
      const res = await fetch(`/api/people/${personId}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        if (selectedPerson?.id === personId) {
          setSelectedPerson(null);
        }
        fetchPeople();
      }
    } catch (err) {
      console.error("Error deleting person:", err);
    }
  };

  const handleMerge = async () => {
    if (!selectedPerson || !mergeTargetId) return;
    try {
      const res = await fetch('/api/people/merge', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          source_person_id: selectedPerson.id,
          target_person_id: mergeTargetId
        })
      });
      if (res.ok) {
        await res.json();
        alert("People merged successfully!");
        setShowMergeModal(false);
        setSelectedPerson(null);
        fetchPeople();
      }
    } catch (err) {
      console.error("Error merging people:", err);
    }
  };

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Dynamic Header */}
      {!selectedPerson ? (
        <div className="flex items-center justify-between glass-panel p-4 rounded-xl">
          <div className="flex items-center gap-2">
            <Users className="w-5 h-5 text-purple-400" />
            <h2 className="text-lg font-semibold">People & Portraits Collection</h2>
          </div>
          
          <button 
            onClick={fetchPeople}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-white/5 hover:bg-white/10 rounded-lg border border-white/10 text-xs font-semibold"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Re-cluster</span>
          </button>
        </div>
      ) : (
        <button
          onClick={() => setSelectedPerson(null)}
          className="flex items-center gap-2 text-xs font-bold text-slate-400 hover:text-white uppercase tracking-wider bg-white/5 border border-white/10 px-3 py-1.5 rounded-lg"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to People</span>
        </button>
      )}

      {/* Main rendering area */}
      {loading ? (
        <div className="flex items-center justify-center py-24">
          <RefreshCw className="w-8 h-8 animate-spin text-purple-500" />
        </div>
      ) : !selectedPerson ? (
        /* GRID OF PEOPLE CLUSTERS */
        people.length > 0 ? (
          <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 lg:grid-cols-8 gap-6 justify-items-center">
            {people.map((person) => (
              <div
                key={person.id}
                className="flex flex-col items-center space-y-3 cursor-pointer group text-center"
              >
                <div 
                  onClick={() => selectPerson(person)}
                  className="relative w-24 h-24 rounded-full overflow-hidden border-2 border-white/10 group-hover:border-purple-500 group-hover:scale-105 transition-all shadow-md"
                >
                  {person.cover_face_id ? (
                    <img
                      src={`/api/people/faces/${person.cover_face_id}/thumbnail`}
                      alt={person.name}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <div className="w-full h-full bg-purple-500/10 flex items-center justify-center text-purple-400 font-bold">
                      ?
                    </div>
                  )}
                </div>
                
                <div className="space-y-0.5">
                  <div className="text-sm font-semibold truncate max-w-[110px] text-white group-hover:text-purple-300">
                    {person.name}
                  </div>
                  <div className="text-[10px] text-slate-400">
                    {person.face_count} {person.face_count === 1 ? 'photo' : 'photos'}
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="py-24 text-center glass-panel rounded-xl text-slate-400 text-sm">
            No portrait face clusters found. Add directories with human photos and trigger sync.
          </div>
        )
      ) : (
        /* DETAILED DRILLDOWN GALLERY FOR A SPECIFIC PERSON */
        <div className="space-y-6">
          <div className="glass-panel p-6 rounded-xl flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div className="flex items-center gap-4">
              <div className="w-20 h-20 rounded-full overflow-hidden border-2 border-purple-500/50">
                {selectedPerson.cover_face_id ? (
                  <img
                    src={`/api/people/faces/${selectedPerson.cover_face_id}/thumbnail`}
                    alt={selectedPerson.name}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <div className="w-full h-full bg-purple-500/10" />
                )}
              </div>
              
              <div className="space-y-2">
                {editingName ? (
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={newName}
                      onChange={(e) => setNewName(e.target.value)}
                      className="px-3 py-1 bg-white/5 border border-white/10 rounded focus:outline-none focus:border-purple-500 text-sm text-white"
                      autoFocus
                    />
                    <button onClick={handleRename} className="px-3 py-1 bg-purple-600 rounded text-xs text-white">Save</button>
                    <button onClick={() => setEditingName(false)} className="px-3 py-1 bg-white/5 border border-white/10 rounded text-xs">Cancel</button>
                  </div>
                ) : (
                  <div className="flex items-center gap-2">
                    <h3 className="text-xl font-bold text-white">{selectedPerson.name}</h3>
                    <button onClick={() => setEditingName(true)} className="p-1 text-slate-400 hover:text-white">
                      <Edit2 className="w-4 h-4" />
                    </button>
                  </div>
                )}
                <p className="text-xs text-slate-400 font-medium">All photos containing this face cluster</p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={() => setShowMergeModal(true)}
                className="flex items-center gap-1.5 px-3 py-2 bg-purple-600/20 text-purple-300 hover:bg-purple-600/30 rounded-lg border border-purple-500/20 text-xs font-semibold"
              >
                <GitMerge className="w-4 h-4" />
                <span>Merge Cluster</span>
              </button>
              <button
                onClick={() => handleDelete(selectedPerson.id)}
                className="flex items-center gap-1.5 px-3 py-2 bg-red-600/20 text-red-300 hover:bg-red-600/30 rounded-lg border border-red-500/20 text-xs font-semibold"
              >
                <Trash2 className="w-4 h-4" />
                <span>Ungroup Person</span>
              </button>
            </div>
          </div>

          {/* Photos Grid */}
          {photosLoading ? (
            <div className="flex justify-center py-12">
              <RefreshCw className="w-6 h-6 animate-spin text-purple-500" />
            </div>
          ) : personPhotos.length > 0 ? (
            <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 gap-4">
              {personPhotos.map((photo) => (
                <div
                  key={photo.id}
                  onClick={() => onPhotoClick(photo.id)}
                  className="relative group overflow-hidden rounded-xl border border-white/5 bg-white/5 aspect-square cursor-pointer hover:border-purple-500/30"
                >
                  <img
                    src={`/api/photos/${photo.id}/file`}
                    alt={photo.file_name}
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                  />
                  <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 flex items-center justify-center text-white text-[10px] font-bold uppercase tracking-wider transition-opacity">
                    View Info
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12 text-slate-400 text-sm">No photos match this person.</div>
          )}
        </div>
      )}

      {/* MERGE MODAL POPUP */}
      {showMergeModal && (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center p-4 z-50">
          <div className="glass-panel p-6 rounded-xl max-w-sm w-full space-y-6 animate-zoomIn">
            <div className="space-y-1">
              <h3 className="text-lg font-bold text-white">Merge Face Clusters</h3>
              <p className="text-xs text-slate-400">Combine "{selectedPerson?.name}" into another identified person's cluster.</p>
            </div>
            
            <div className="space-y-2">
              <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Merge Target Person</label>
              <select
                value={mergeTargetId}
                onChange={(e) => setMergeTargetId(e.target.value)}
                className="w-full bg-[#0a0b10] border border-white/10 rounded-lg p-2.5 text-sm text-white focus:outline-none focus:border-purple-500"
              >
                <option value="">Select target person...</option>
                {people
                  .filter((p) => p.id !== selectedPerson?.id)
                  .map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.face_count} faces)
                    </option>
                  ))}
              </select>
            </div>

            <div className="flex justify-end gap-3 pt-4 border-t border-white/5">
              <button
                onClick={() => setShowMergeModal(false)}
                className="px-4 py-2 border border-white/10 rounded-lg text-xs hover:bg-white/5 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleMerge}
                disabled={!mergeTargetId}
                className="px-4 py-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white rounded-lg text-xs font-bold transition-colors"
              >
                Confirm Merge
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
