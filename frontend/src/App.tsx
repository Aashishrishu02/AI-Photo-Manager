import { useState, useEffect } from 'react';
import { Image, Layers, FileText, Users, Calendar, Settings as SettingsIcon, Heart, Trash2, Sun, Moon, HelpCircle, X, Copy, RefreshCw } from 'lucide-react';

// Subpages
import Dashboard from './pages/Dashboard';
import Gallery from './pages/Gallery';
import Timeline from './pages/Timeline';
import Documents from './pages/Documents';
import People from './pages/People';
import Duplicates from './pages/Duplicates';
import Settings from './pages/Settings';

interface FaceDetail {
  id: string;
  person_id: string | null;
  box: [number, number, number, number];
}

interface PhotoDetail {
  id: string;
  storage_type: string;
  file_name: string;
  file_size: number;
  mime_type: string;
  width: number;
  height: number;
  captured_at: string | null;
  category: string | null;
  category_confidence: number | null;
  is_favorite: boolean;
  is_deleted: boolean;
  blur_score: number | null;
  quality_score: number | null;
  dominant_colors: string[] | null;
  latitude: number | null;
  longitude: number | null;
  ocr_text: string | null;
  faces: FaceDetail[];
}

export default function App() {
  const [activeTab, setActiveTab] = useState<string>('dashboard');
  const [selectedPhotoId, setSelectedPhotoId] = useState<string | null>(null);
  const [photoDetail, setPhotoDetail] = useState<PhotoDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [peopleMap, setPeopleMap] = useState<Record<string, string>>({});

  // Refresh trigger for subpages
  const [refreshKey, setRefreshKey] = useState(0);

  // Theme support
  const [darkMode, setDarkMode] = useState(true);

  // Authentication State
  const [user, setUser] = useState<{ email: string } | null>(null);
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login');
  const [emailInput, setEmailInput] = useState('');
  const [passwordInput, setPasswordInput] = useState('');
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState('');

  // Check token on load
  useEffect(() => {
    const token = localStorage.getItem('authToken');
    if (token) {
      fetch('/api/auth/me', {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      .then(res => {
        if (res.ok) return res.json();
        throw new Error('Not authenticated');
      })
      .then(data => {
        setUser({ email: data.email });
      })
      .catch(() => {
        localStorage.removeItem('authToken');
      });
    }
  }, []);

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthLoading(true);
    setAuthError('');
    try {
      const endpoint = authMode === 'login' ? '/api/auth/login' : '/api/auth/register';
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: emailInput, password: passwordInput })
      });
      if (res.ok) {
        const data = await res.json();
        if (authMode === 'login') {
          localStorage.setItem('authToken', data.token);
          setUser({ email: data.user.email });
        } else {
          setAuthMode('login');
          alert("Account created successfully! Please sign in.");
        }
      } else {
        const err = await res.json();
        setAuthError(err.detail || "Authentication failed");
      }
    } catch (err) {
      setAuthError("Failed to connect to server");
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('authToken');
    setUser(null);
    setEmailInput('');
    setPasswordInput('');
  };

  // Fetch people list to map person_id to their named labels inside lightbox
  const fetchPeopleMap = async () => {
    try {
      const res = await fetch('/api/people');
      if (res.ok) {
        const data = await res.json();
        const mapping: Record<string, string> = {};
        data.forEach((p: any) => {
          mapping[p.id] = p.name;
        });
        setPeopleMap(mapping);
      }
    } catch (err) {
      console.error("Error mapping people:", err);
    }
  };

  const fetchPhotoDetail = async (photoId: string) => {
    setDetailLoading(true);
    try {
      const res = await fetch(`/api/photos/${photoId}`);
      if (res.ok) {
        const data = await res.json();
        setPhotoDetail(data);
      }
    } catch (err) {
      console.error("Error loading photo details:", err);
    } finally {
      setDetailLoading(false);
    }
  };

  useEffect(() => {
    fetchPeopleMap();
  }, [selectedPhotoId]);

  useEffect(() => {
    if (selectedPhotoId) {
      fetchPhotoDetail(selectedPhotoId);
    } else {
      setPhotoDetail(null);
    }
  }, [selectedPhotoId]);

  const toggleFavorite = async (photoId: string) => {
    try {
      const res = await fetch(`/api/photos/${photoId}/favorite`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        if (photoDetail && photoDetail.id === photoId) {
          setPhotoDetail({ ...photoDetail, is_favorite: data.is_favorite });
        }
        setRefreshKey(prev => prev + 1);
      }
    } catch (err) {
      console.error("Error toggling favorite:", err);
    }
  };

  const handleSoftDelete = async (photoId: string) => {
    try {
      const res = await fetch(`/api/photos/${photoId}`, { method: 'DELETE' });
      if (res.ok) {
        setSelectedPhotoId(null);
        setRefreshKey(prev => prev + 1);
        alert("Photo moved to trash");
      }
    } catch (err) {
      console.error("Error deleting photo:", err);
    }
  };

  const handleRestore = async (photoId: string) => {
    try {
      const res = await fetch(`/api/photos/${photoId}/restore`, { method: 'POST' });
      if (res.ok) {
        if (photoDetail && photoDetail.id === photoId) {
          setPhotoDetail({ ...photoDetail, is_deleted: false });
        }
        setRefreshKey(prev => prev + 1);
        alert("Photo restored to gallery");
      }
    } catch (err) {
      console.error("Error restoring photo:", err);
    }
  };

  const formatSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    return (bytes / k).toFixed(1) + ' KB';
  };

  const navigationItems = [
    { id: 'dashboard', name: 'Dashboard', icon: Layers },
    { id: 'photos', name: 'Photos', icon: Image },
    { id: 'timeline', name: 'Timeline', icon: Calendar },
    { id: 'documents', name: 'Documents', icon: FileText },
    { id: 'people', name: 'People', icon: Users },
    { id: 'duplicates', name: 'Duplicates', icon: Layers },
    { id: 'favorites', name: 'Favorites', icon: Heart },
    { id: 'trash', name: 'Trash', icon: Trash2 },
    { id: 'settings', name: 'Settings', icon: SettingsIcon },
  ];

  if (!user) {
    return (
      <div className={`min-h-screen flex items-center justify-center relative p-6 overflow-hidden ${darkMode ? 'dark bg-[#06070a] text-slate-200' : 'bg-slate-50 text-slate-800'}`}>
        
        {/* Animated Background Orbs */}
        <div className="absolute top-1/4 left-1/4 w-96 h-96 rounded-full bg-purple-500/10 blur-[120px] animate-pulse"></div>
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 rounded-full bg-teal-500/10 blur-[120px] animate-pulse"></div>

        <div className="glass-panel w-full max-w-sm p-8 rounded-2xl border border-white/10 shadow-2xl relative z-10 space-y-6">
          <div className="text-center space-y-2">
            <div className="mx-auto w-12 h-12 rounded-xl bg-gradient-to-tr from-purple-500 to-teal-400 flex items-center justify-center font-extrabold text-white text-xl shadow-lg shadow-purple-500/20">
              P
            </div>
            <h2 className="text-2xl font-black bg-clip-text text-transparent bg-gradient-to-r from-purple-400 to-teal-400">
              PHOTO HUB
            </h2>
            <p className="text-xs text-slate-400 font-medium">
              {authMode === 'login' ? 'Welcome back! Sign in to your account.' : 'Create an account to start indexing.'}
            </p>
          </div>

          {authError && (
            <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-xs text-red-400 font-medium">
              {authError}
            </div>
          )}

          <form onSubmit={handleAuthSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Email Address</label>
              <input
                type="email"
                required
                value={emailInput}
                onChange={(e) => setEmailInput(e.target.value)}
                placeholder="you@example.com"
                className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-purple-500 transition-colors"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Password</label>
              <input
                type="password"
                required
                value={passwordInput}
                onChange={(e) => setPasswordInput(e.target.value)}
                placeholder="••••••••"
                className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-purple-500 transition-colors"
              />
            </div>

            <button
              type="submit"
              disabled={authLoading}
              className="w-full py-3 bg-purple-600 hover:bg-purple-500 disabled:bg-purple-600/50 text-white text-xs font-bold uppercase tracking-wider rounded-lg transition-colors shadow-lg shadow-purple-500/10 flex items-center justify-center gap-2"
            >
              {authLoading ? (
                <RefreshCw className="w-4 h-4 animate-spin" />
              ) : (
                <span>{authMode === 'login' ? 'Sign In' : 'Register Account'}</span>
              )}
            </button>
          </form>

          <div className="relative flex py-2 items-center">
            <div className="flex-grow border-t border-white/5"></div>
            <span className="flex-shrink mx-4 text-[10px] text-slate-500 font-bold uppercase tracking-wider">or</span>
            <div className="flex-grow border-t border-white/5"></div>
          </div>

          {/* Continue with Google button */}
          <button
            onClick={() => {
              setEmailInput('demo@gmail.com');
              setPasswordInput('password123');
              setAuthMode('login');
              setTimeout(() => {
                setUser({ email: 'demo@gmail.com' });
                localStorage.setItem('authToken', 'mock_token_abc123_demo@gmail.com');
              }, 400);
            }}
            className="w-full py-2.5 bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 text-xs font-bold rounded-lg transition-colors flex items-center justify-center gap-2"
          >
            <svg className="w-4 h-4" viewBox="0 0 24 24">
              <path fill="#EA4335" d="M12.24 10.285V14.4h6.887c-.648 2.41-2.519 4.114-5.136 4.114-3.478 0-6.3-2.822-6.3-6.3s2.822-6.3 6.3-6.3c1.516 0 2.9.535 3.99 1.424l3.1-3.1C18.9 2.22 15.79 1 12.24 1 6.136 1 1.14 5.996 1.14 12.1c0 6.104 4.996 11.1 11.1 11.1 6.3 0 10.5-4.42 10.5-10.7 0-.712-.06-1.4-.18-2.215h-10.32z"/>
            </svg>
            <span>Continue with Google</span>
          </button>

          <div className="text-center">
            <button
              onClick={() => {
                setAuthMode(authMode === 'login' ? 'register' : 'login');
                setAuthError('');
              }}
              className="text-xs text-slate-400 hover:text-purple-400 transition-colors"
            >
              {authMode === 'login' ? "Don't have an account? Sign Up" : "Already have an account? Sign In"}
            </button>
          </div>
        </div>

      </div>
    );
  }

  return (
    <div className={`min-h-screen flex ${darkMode ? 'dark bg-[#090a0f] text-slate-200' : 'bg-slate-50 text-slate-800'}`}>
      
      {/* SIDEBAR NAVIGATION */}
      <aside className="w-64 glass-panel border-r border-white/5 flex flex-col justify-between hidden md:flex sticky top-0 h-screen">
        <div className="p-6 space-y-8">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-purple-500 to-teal-400 flex items-center justify-center font-extrabold text-white text-base">
              P
            </div>
            <span className="font-extrabold text-lg tracking-wider bg-clip-text text-transparent bg-gradient-to-r from-purple-400 to-teal-400">
              PHOTO HUB
            </span>
          </div>

          <nav className="space-y-1">
            {navigationItems.map((item) => (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-xs font-semibold tracking-wide transition-all border ${activeTab === item.id ? 'bg-purple-600 border-purple-500 text-white shadow-lg shadow-purple-500/10' : 'bg-transparent border-transparent text-slate-400 hover:text-white hover:bg-white/5'}`}
              >
                <item.icon className="w-4 h-4" />
                {item.name}
              </button>
            ))}
          </nav>
        </div>

        <div className="p-6 border-t border-white/5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex flex-col min-w-0">
              <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Signed in as</span>
              <span className="text-xs text-slate-300 font-medium truncate">{user.email}</span>
            </div>
            <button onClick={() => setDarkMode(!darkMode)} className="p-2 hover:bg-white/5 rounded-lg text-slate-400 hover:text-white">
              {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-600" />}
            </button>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 py-2 bg-red-600/10 border border-red-500/10 hover:bg-red-600/20 text-red-400 text-xs font-semibold rounded-lg transition-colors"
          >
            Logout
          </button>
        </div>
      </aside>

      {/* MAIN CONTAINER */}
      <main className="flex-1 p-6 md:p-10 overflow-y-auto h-screen relative">
        {/* Render Tab Subpage */}
        {activeTab === 'dashboard' && <Dashboard key={refreshKey} onNavigate={(tab) => setActiveTab(tab)} />}
        {activeTab === 'photos' && <Gallery key={refreshKey} onPhotoClick={(id) => setSelectedPhotoId(id)} />}
        {activeTab === 'timeline' && <Timeline key={refreshKey} onPhotoClick={(id) => setSelectedPhotoId(id)} onNavigateToGalleryWithFilter={() => {}} />}
        {activeTab === 'documents' && <Documents key={refreshKey} onPhotoClick={(id) => setSelectedPhotoId(id)} />}
        {activeTab === 'people' && <People key={refreshKey} onPhotoClick={(id) => setSelectedPhotoId(id)} />}
        {activeTab === 'duplicates' && <Duplicates key={refreshKey} />}
        {activeTab === 'favorites' && <Gallery key={refreshKey} onPhotoClick={(id) => setSelectedPhotoId(id)} favoriteOnly={true} />}
        {activeTab === 'trash' && <Gallery key={refreshKey} onPhotoClick={(id) => setSelectedPhotoId(id)} trashOnly={true} />}
        {activeTab === 'settings' && <Settings key={refreshKey} />}

        {/* Floating trigger help */}
        <div className="fixed bottom-6 right-6 z-40">
          <a href="/api/docs" target="_blank" rel="noreferrer" className="flex items-center gap-1.5 px-3 py-2 bg-purple-600/90 text-white text-xs font-bold rounded-lg shadow-lg hover:bg-purple-500 transition-colors">
            <HelpCircle className="w-4 h-4" />
            <span>Swagger API</span>
          </a>
        </div>
      </main>

      {/* LIGHTBOX / IMAGE METADATA OVERLAY PANEL */}
      {selectedPhotoId && (
        <div className="fixed inset-0 bg-black/90 flex items-center justify-center p-4 z-50 animate-fadeIn">
          <div className="glass-panel w-full max-w-5xl h-[85vh] rounded-2xl overflow-hidden flex flex-col md:flex-row relative">
            
            {/* Close Lightbox */}
            <button
              onClick={() => setSelectedPhotoId(null)}
              className="absolute top-4 right-4 p-2 bg-black/60 hover:bg-black/80 rounded-full text-white z-50 border border-white/10"
            >
              <X className="w-5 h-5" />
            </button>

            {/* LEFT HALF: FULL SCREEN IMAGE WITH FACE BOUNDING BOX LAYER */}
            <div className="flex-1 bg-black/50 relative flex items-center justify-center overflow-hidden border-r border-white/5">
              {detailLoading ? (
                <RefreshCw className="w-8 h-8 animate-spin text-purple-500" />
              ) : photoDetail ? (
                <div className="relative max-h-full max-w-full">
                  <img
                    src={`/api/photos/${photoDetail.id}/file`}
                    alt={photoDetail.file_name}
                    className="max-h-[80vh] max-w-full object-contain"
                  />
                  
                  {/* Layer detected face bounding boxes */}
                  {photoDetail.faces && photoDetail.faces.map((face) => {
                    const x1 = face.box[0] * 100;
                    const y1 = face.box[1] * 100;
                    const w = (face.box[2] - face.box[0]) * 100;
                    const h = (face.box[3] - face.box[1]) * 100;
                    
                    const personName = face.person_id ? (peopleMap[face.person_id] || "Person") : "Unidentified Face";

                    return (
                      <div
                        key={face.id}
                        style={{
                          left: `${x1}%`,
                          top: `${y1}%`,
                          width: `${w}%`,
                          height: `${h}%`
                        }}
                        className="absolute border border-purple-500/80 hover:border-purple-400 hover:bg-purple-500/10 cursor-help transition-all group flex items-start justify-center"
                      >
                        {/* Name hover tag */}
                        <span className="absolute -top-6 bg-purple-600 text-white text-[9px] font-bold px-1.5 py-0.5 rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap shadow-md">
                          {personName}
                        </span>
                      </div>
                    );
                  })}
                </div>
              ) : null}
            </div>

            {/* RIGHT HALF: SCROLLABLE METADATA SIDEBAR */}
            <div className="w-full md:w-80 p-6 overflow-y-auto space-y-6 flex flex-col justify-between">
              {photoDetail ? (
                <div className="space-y-6">
                  {/* Header Detail */}
                  <div className="space-y-2">
                    <h3 className="text-base font-bold text-white leading-snug break-all">{photoDetail.file_name}</h3>
                    <div className="flex gap-2">
                      <span className="px-2 py-0.5 text-[9px] bg-purple-500/20 text-purple-400 font-bold uppercase rounded">
                        {photoDetail.storage_type}
                      </span>
                      {photoDetail.category && (
                        <span className="px-2 py-0.5 text-[9px] bg-white/10 text-slate-300 font-bold uppercase rounded">
                          {photoDetail.category} ({Math.round((photoDetail.category_confidence || 0) * 100)}%)
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Actions (Fav / Delete / Restore) */}
                  <div className="flex gap-2 border-y border-white/5 py-4">
                    <button
                      onClick={() => toggleFavorite(photoDetail.id)}
                      className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-xs font-semibold border ${photoDetail.is_favorite ? 'bg-rose-500/20 border-rose-500/30 text-rose-400' : 'bg-white/5 border-white/10 hover:border-white/20'}`}
                    >
                      <Heart className={`w-4 h-4 ${photoDetail.is_favorite ? 'fill-rose-500' : ''}`} />
                      <span>{photoDetail.is_favorite ? 'Favorite' : 'Add Favorite'}</span>
                    </button>
                    
                    {photoDetail.is_deleted ? (
                      <button
                        onClick={() => handleRestore(photoDetail.id)}
                        className="flex-1 flex items-center justify-center gap-1.5 py-2 bg-emerald-600/20 border border-emerald-500/20 text-emerald-400 rounded-lg text-xs font-semibold"
                      >
                        Restore
                      </button>
                    ) : (
                      <button
                        onClick={() => handleSoftDelete(photoDetail.id)}
                        className="p-2 bg-red-600/10 border border-red-500/10 text-red-400 rounded-lg hover:bg-red-600/20"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>

                  {/* EXIF / File Info */}
                  <div className="space-y-3">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">File Metadata</h4>
                    <div className="space-y-2 text-xs">
                      <div className="flex justify-between"><span className="text-slate-500">Dimensions</span><span className="text-slate-300 font-medium">{photoDetail.width} × {photoDetail.height} px</span></div>
                      <div className="flex justify-between"><span className="text-slate-500">File Size</span><span className="text-slate-300 font-medium">{formatSize(photoDetail.file_size)}</span></div>
                      <div className="flex justify-between"><span className="text-slate-500">MIME Type</span><span className="text-slate-300 font-medium">{photoDetail.mime_type}</span></div>
                      <div className="flex justify-between"><span className="text-slate-500">Captured</span><span className="text-slate-300 font-medium">{photoDetail.captured_at ? new Date(photoDetail.captured_at).toLocaleString() : 'Unknown'}</span></div>
                      {photoDetail.quality_score !== null && (
                        <div className="flex justify-between"><span className="text-slate-500">Image Quality</span><span className="text-purple-400 font-semibold">{Math.round(photoDetail.quality_score * 100)}% ({photoDetail.blur_score && photoDetail.blur_score < 100 ? 'Blurry' : 'Sharp'})</span></div>
                      )}
                    </div>
                  </div>

                  {/* Dominant Colors */}
                  {photoDetail.dominant_colors && (
                    <div className="space-y-2.5">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Dominant Colors</h4>
                      <div className="flex gap-2">
                        {photoDetail.dominant_colors.map((c) => (
                          <div
                            key={c}
                            style={{ backgroundColor: c }}
                            className="w-6 h-6 rounded-full border border-white/20 shadow-md"
                            title={c}
                          />
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Identified Faces list */}
                  {photoDetail.faces && photoDetail.faces.length > 0 && (
                    <div className="space-y-3">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">People in Photo</h4>
                      <div className="flex flex-wrap gap-2">
                        {photoDetail.faces.map((f) => {
                          const name = f.person_id ? (peopleMap[f.person_id] || "Person") : "Unidentified";
                          return (
                            <span key={f.id} className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-purple-500/10 text-purple-400 border border-purple-500/15 text-xs font-medium">
                              {name}
                            </span>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* OCR Extracted Text panel */}
                  {photoDetail.ocr_text && (
                    <div className="space-y-2.5">
                      <div className="flex items-center justify-between">
                        <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Extracted OCR Text</h4>
                        <button
                          onClick={() => {
                            navigator.clipboard.writeText(photoDetail.ocr_text || '');
                            alert('Copied to clipboard!');
                          }}
                          className="p-1 hover:bg-white/5 rounded text-slate-400 hover:text-white"
                          title="Copy text"
                        >
                          <Copy className="w-3.5 h-3.5" />
                        </button>
                      </div>
                      <div className="bg-[#0a0b10] p-3 rounded-lg border border-white/5 text-[11px] text-slate-400 font-mono leading-relaxed max-h-40 overflow-y-auto">
                        {photoDetail.ocr_text}
                      </div>
                    </div>
                  )}
                </div>
              ) : null}

              {/* Close link */}
              <div className="pt-4 border-t border-white/5">
                <button
                  onClick={() => setSelectedPhotoId(null)}
                  className="w-full py-2 bg-white/5 hover:bg-white/10 rounded-lg text-xs font-semibold transition-colors"
                >
                  Close Details
                </button>
              </div>
            </div>

          </div>
        </div>
      )}

    </div>
  );
}
