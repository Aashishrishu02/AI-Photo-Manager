import React, { useEffect, useState, useRef } from 'react';
import { Search, Heart, SlidersHorizontal, Grid3X3, Grid2X2, AlignJustify, Palette, RefreshCw, Upload } from 'lucide-react';

interface PhotoItem {
  id: string;
  file_name: string;
  captured_at: string;
  category: string;
  is_favorite: boolean;
  storage_type: string;
  score?: number;
}

interface GalleryProps {
  onPhotoClick: (photoId: string) => void;
  favoriteOnly?: boolean;
  trashOnly?: boolean;
}

export default function Gallery({ onPhotoClick, favoriteOnly = false, trashOnly = false }: GalleryProps) {
  const [photos, setPhotos] = useState<PhotoItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 24;
  
  // Search & Filters state
  const [searchQuery, setSearchQuery] = useState('');
  const [activeCategory, setActiveCategory] = useState<string>('all');
  const [activeStorage, setActiveStorage] = useState<string>('all');
  const [selectedColor, setSelectedColor] = useState<string>('');
  const [showFilters, setShowFilters] = useState(false);
  
  // Grid columns selector: 6 (small), 4 (medium), 2 (large), 1 (list)
  const [gridSize, setGridSize] = useState<number>(4);

  const loaderRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);

  const handleUploadClick = () => {
    if (fileInputRef.current) fileInputRef.current.click();
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    
    setUploading(true);
    try {
      for (let i = 0; i < files.length; i++) {
        const formData = new FormData();
        formData.append('file', files[i]);
        
        const res = await fetch('/api/photos/upload', {
          method: 'POST',
          body: formData
        });
        if (!res.ok) {
          console.error("Failed to upload file:", files[i].name);
        }
      }
      // Reload gallery
      setPhotos([]);
      setSkip(0);
      await loadPhotos(true);
      alert("Photos uploaded and indexed successfully!");
    } catch (err) {
      console.error("Error uploading photos:", err);
      alert("An error occurred during upload.");
    } finally {
      setUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  // Trigger search / filter load
  const loadPhotos = async (reset: boolean = false) => {
    setLoading(true);
    const currentSkip = reset ? 0 : skip;
    let url = '';
    
    // Determine whether to use search endpoint or photos listing endpoint
    if (searchQuery.trim()) {
      url = `/api/search?q=${encodeURIComponent(searchQuery)}&limit=${limit}&skip=${currentSkip}`;
      if (trashOnly) url += `&is_deleted=true`;
    } else if (selectedColor) {
      url = `/api/search?color=${encodeURIComponent(selectedColor)}&limit=${limit}&skip=${currentSkip}`;
      if (trashOnly) url += `&is_deleted=true`;
    } else {
      url = `/api/photos?limit=${limit}&skip=${currentSkip}`;
      if (activeCategory !== 'all') url += `&category=${activeCategory}`;
      if (activeStorage !== 'all') url += `&storage_type=${activeStorage}`;
      if (favoriteOnly) url += `&is_favorite=true`;
      if (trashOnly) {
        url += `&is_deleted=true`;
      } else {
        url += `&is_deleted=false`;
      }
    }

    try {
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        if (reset) {
          setPhotos(data.items || []);
        } else {
          setPhotos((prev) => [...prev, ...(data.items || [])]);
        }
        setTotal(data.total || 0);
        setSkip(currentSkip + limit);
      }
    } catch (err) {
      console.error("Error loading photos:", err);
    } finally {
      setLoading(false);
    }
  };

  // Reset when search, category, storage or color changes
  useEffect(() => {
    setPhotos([]);
    setSkip(0);
    loadPhotos(true);
  }, [searchQuery, activeCategory, activeStorage, selectedColor, favoriteOnly]);

  // Infinite scroll observer setup
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting && !loading && photos.length < total) {
          loadPhotos(false);
        }
      },
      { threshold: 1.0 }
    );

    if (loaderRef.current) {
      observer.observe(loaderRef.current);
    }

    return () => observer.disconnect();
  }, [loading, photos.length, total]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPhotos([]);
    setSkip(0);
    loadPhotos(true);
  };

  const clearColorFilter = () => {
    setSelectedColor('');
  };

  // Divide photos array into columns for masonry layout
  const getMasonryColumns = () => {
    const columns: PhotoItem[][] = Array.from({ length: gridSize }, () => []);
    photos.forEach((photo, idx) => {
      columns[idx % gridSize].push(photo);
    });
    return columns;
  };

  // Category tags matching database values
  const categoriesList = [
    'all', 'Documents', 'Prescriptions', 'Receipts', 'Travel', 'People', 
    'Pets', 'Food', 'Nature', 'Vehicles', 'Screenshots', 'Selfies', 
    'Landscapes', 'Family', 'Events', 'Other'
  ];

  const colorsList = [
    '#ffffff', '#000000', '#ff0000', '#00ff00', '#0000ff', 
    '#ffff00', '#ff00ff', '#00ffff', '#ffa500', '#800080'
  ];

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Top search & layout bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4 glass-panel p-4 rounded-xl">
        <form onSubmit={handleSearchSubmit} className="relative w-full sm:max-w-md">
          <input
            type="text"
            placeholder="Search beach, passport photo, receipts..."
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              if (selectedColor) clearColorFilter();
            }}
            className="w-full pl-10 pr-4 py-2 bg-white/5 border border-white/10 rounded-lg text-sm focus:outline-none focus:border-purple-500 transition-colors text-white"
          />
          <Search className="absolute left-3 top-2.5 w-4 h-4 text-slate-400" />
        </form>

        <div className="flex items-center gap-4 w-full sm:w-auto justify-end">
          {/* Color filter palette */}
          <div className="relative group">
            <button className="flex items-center gap-1.5 px-3 py-2 bg-white/5 hover:bg-white/10 rounded-lg border border-white/10 text-xs font-semibold">
              <Palette className="w-4 h-4 text-purple-400" />
              <span>Colors</span>
            </button>
            <div className="absolute right-0 top-10 mt-1 hidden group-hover:block glass-panel p-3 rounded-lg z-30 shadow-xl w-48">
              <div className="grid grid-cols-5 gap-2">
                {colorsList.map((c) => (
                  <button
                    key={c}
                    onClick={() => {
                      setSelectedColor(c);
                      setSearchQuery('');
                    }}
                    style={{ backgroundColor: c }}
                    className={`w-6 h-6 rounded-full border border-white/20 hover:scale-110 transition-transform ${selectedColor === c ? 'ring-2 ring-purple-500 scale-115' : ''}`}
                  />
                ))}
              </div>
              {selectedColor && (
                <button
                  onClick={clearColorFilter}
                  className="mt-3 text-center w-full text-slate-400 hover:text-white text-xs block"
                >
                  Clear color filter
                </button>
              )}
            </div>
          </div>

          {/* Upload Photos input */}
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileChange}
            multiple
            accept="image/*"
            className="hidden"
          />

          <button
            onClick={handleUploadClick}
            disabled={uploading}
            className={`flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-semibold ${uploading ? 'bg-purple-500/10 border-purple-500/30 text-purple-300 animate-pulse' : 'bg-purple-600 border-purple-500 hover:bg-purple-500 text-white'}`}
          >
            {uploading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
            <span>{uploading ? 'Uploading...' : 'Upload Photos'}</span>
          </button>

          {/* Filter options button */}
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`flex items-center gap-1.5 px-3 py-2 bg-white/5 hover:bg-white/10 rounded-lg border border-white/10 text-xs font-semibold ${showFilters ? 'bg-purple-500/10 border-purple-500/30 text-purple-300' : ''}`}
          >
            <SlidersHorizontal className="w-4 h-4" />
            <span>Filters</span>
          </button>

          {/* Grid sizes */}
          <div className="flex bg-white/5 border border-white/10 rounded-lg p-0.5">
            <button onClick={() => setGridSize(6)} className={`p-1.5 rounded-md ${gridSize === 6 ? 'bg-purple-500/20 text-purple-400' : 'text-slate-400 hover:text-white'}`}>
              <Grid3X3 className="w-4 h-4" />
            </button>
            <button onClick={() => setGridSize(4)} className={`p-1.5 rounded-md ${gridSize === 4 ? 'bg-purple-500/20 text-purple-400' : 'text-slate-400 hover:text-white'}`}>
              <Grid2X2 className="w-4 h-4" />
            </button>
            <button onClick={() => setGridSize(2)} className={`p-1.5 rounded-md ${gridSize === 2 ? 'bg-purple-500/20 text-purple-400' : 'text-slate-400 hover:text-white'}`}>
              <Grid2X2 className="w-4 h-4 scale-75" />
            </button>
            <button onClick={() => setGridSize(1)} className={`p-1.5 rounded-md ${gridSize === 1 ? 'bg-purple-500/20 text-purple-400' : 'text-slate-400 hover:text-white'}`}>
              <AlignJustify className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Expanded filters pane */}
      {showFilters && (
        <div className="glass-panel p-6 rounded-xl grid grid-cols-1 md:grid-cols-2 gap-6 animate-fadeIn">
          <div>
            <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Categories</h4>
            <div className="flex flex-wrap gap-2">
              {categoriesList.map((cat) => (
                <button
                  key={cat}
                  onClick={() => setActiveCategory(cat)}
                  className={`px-3 py-1 text-xs rounded-full border transition-all ${activeCategory === cat ? 'bg-purple-600 border-purple-500 text-white shadow-md shadow-purple-500/20' : 'bg-white/5 border-white/5 text-slate-400 hover:text-white'}`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>
          <div>
            <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Storage Type</h4>
            <div className="flex gap-2">
              {['all', 'LOCAL', 'GOOGLE_PHOTOS'].map((st) => (
                <button
                  key={st}
                  onClick={() => setActiveStorage(st)}
                  className={`px-4 py-2 text-xs rounded-lg border transition-all ${activeStorage === st ? 'bg-purple-600 border-purple-500 text-white shadow-md' : 'bg-white/5 border-white/5 text-slate-400 hover:text-white'}`}
                >
                  {st === 'all' ? 'All Sources' : st === 'LOCAL' ? 'Local Drive' : 'Google Photos'}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Selected tags details */}
      {(selectedColor || searchQuery) && (
        <div className="flex gap-2 items-center text-xs text-slate-400">
          <span>Active filter:</span>
          {searchQuery && <span className="px-2 py-1 bg-white/5 rounded">Query: "{searchQuery}"</span>}
          {selectedColor && (
            <span className="flex items-center gap-1 px-2 py-1 bg-white/5 rounded">
              Color: <span className="w-3 h-3 rounded-full border border-white/20" style={{ backgroundColor: selectedColor }} />
              <button onClick={clearColorFilter} className="text-red-400 ml-1 hover:text-red-300 font-bold">×</button>
            </span>
          )}
        </div>
      )}

      {/* Pinterest Masonry Grid */}
      {photos.length > 0 ? (
        <div className="masonry-grid" style={{ display: 'flex', marginLeft: '-16px' }}>
          {getMasonryColumns().map((column, colIdx) => (
            <div key={colIdx} className="masonry-column" style={{ flex: 1, paddingLeft: '16px' }}>
              {column.map((photo) => (
                <div
                  key={photo.id}
                  onClick={() => onPhotoClick(photo.id)}
                  className="relative overflow-hidden rounded-xl border border-white/5 bg-white/2.5 group cursor-pointer mb-4 hover:border-purple-500/30 transition-all hover:scale-[1.01] hover:shadow-lg hover:shadow-purple-500/5"
                >
                  <img
                    src={`/api/photos/${photo.id}/file`}
                    alt={photo.file_name}
                    loading="lazy"
                    className="w-full object-cover rounded-xl"
                  />
                  {/* Floating tags */}
                  <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity flex flex-col justify-end p-4">
                    <span className="text-xs font-semibold text-white truncate">{photo.file_name}</span>
                    <div className="flex items-center justify-between mt-2">
                      <span className="px-2 py-0.5 text-[10px] bg-purple-500/30 text-purple-300 rounded border border-purple-500/20 font-medium">
                        {photo.category || 'Uncategorized'}
                      </span>
                      {photo.score !== undefined && (
                        <span className="text-[10px] text-teal-400 font-bold">
                          Match: {Math.round(photo.score * 100)}%
                        </span>
                      )}
                      {photo.is_favorite && <Heart className="w-4 h-4 text-rose-500 fill-rose-500" />}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ))}
        </div>
      ) : (
        !loading && (
          <div className="py-24 text-center glass-panel rounded-xl text-slate-400 text-sm">
            No photos found matching filters.
          </div>
        )
      )}

      {/* Infinite Scroll loading indicator */}
      <div ref={loaderRef} className="flex justify-center py-8">
        {loading && <RefreshCw className="w-6 h-6 animate-spin text-purple-500" />}
      </div>
    </div>
  );
}
