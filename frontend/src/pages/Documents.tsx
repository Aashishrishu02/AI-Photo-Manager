import { useEffect, useState } from 'react';
import { FileText, Search, RefreshCw, Eye } from 'lucide-react';

interface DocumentItem {
  id: string;
  file_name: string;
  category: string;
  captured_at: string;
  ocr_text_preview: string | null;
}

interface DocumentsProps {
  onPhotoClick: (photoId: string) => void;
}

export default function Documents({ onPhotoClick }: DocumentsProps) {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterQuery, setFilterQuery] = useState('');

  const fetchDocuments = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/documents');
      if (res.ok) {
        const data = await res.json();
        setDocuments(data.items || []);
      }
    } catch (err) {
      console.error("Error fetching documents:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  // Filter documents in memory for instant local search
  const filteredDocs = documents.filter((doc) => {
    const query = filterQuery.toLowerCase();
    const matchesName = doc.file_name.toLowerCase().includes(query);
    const matchesText = doc.ocr_text_preview?.toLowerCase().includes(query) || false;
    const matchesCategory = doc.category.toLowerCase().includes(query);
    return matchesName || matchesText || matchesCategory;
  });

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Header & Local Search */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4 glass-panel p-4 rounded-xl">
        <div className="flex items-center gap-2">
          <FileText className="w-5 h-5 text-purple-400" />
          <h2 className="text-lg font-semibold">Document & OCR Repository</h2>
        </div>
        
        <div className="relative w-full sm:max-w-xs">
          <input
            type="text"
            placeholder="Search text in documents..."
            value={filterQuery}
            onChange={(e) => setFilterQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-white/5 border border-white/10 rounded-lg text-sm focus:outline-none focus:border-purple-500 text-white"
          />
          <Search className="absolute left-3 top-2.5 w-4 h-4 text-slate-400" />
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-24">
          <RefreshCw className="w-8 h-8 animate-spin text-purple-500" />
        </div>
      ) : filteredDocs.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredDocs.map((doc) => (
            <div
              key={doc.id}
              className="flex flex-col justify-between rounded-xl border border-white/5 glass-panel overflow-hidden transition-all hover:border-purple-500/30 group"
            >
              {/* Document Image Banner */}
              <div className="relative h-44 overflow-hidden bg-black/40 border-b border-white/5">
                <img
                  src={`/api/photos/${doc.id}/file`}
                  alt={doc.file_name}
                  className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-300"
                />
                <div className="absolute top-3 left-3 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider bg-purple-600/90 text-white rounded">
                  {doc.category}
                </div>
                
                <button
                  onClick={() => onPhotoClick(doc.id)}
                  className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 flex items-center justify-center text-white transition-opacity font-semibold text-xs gap-1.5"
                >
                  <Eye className="w-4 h-4" />
                  View Text
                </button>
              </div>

              {/* Document Details & OCR snippet */}
              <div className="p-4 flex-1 flex flex-col justify-between space-y-4">
                <div className="space-y-2">
                  <h4 className="text-sm font-semibold truncate text-white">{doc.file_name}</h4>
                  
                  {doc.ocr_text_preview ? (
                    <div className="bg-white/2.5 p-3 rounded border border-white/5 text-xs text-slate-400 line-clamp-3 leading-relaxed h-[68px]">
                      {doc.ocr_text_preview}
                    </div>
                  ) : (
                    <div className="bg-white/2.5 p-3 rounded border border-white/5 text-xs text-slate-500 italic h-[68px] flex items-center justify-center">
                      Analyzing or no text detected.
                    </div>
                  )}
                </div>

                <div className="flex items-center justify-between text-[11px] text-slate-500 pt-2 border-t border-white/5">
                  <span>Imported: {new Date(doc.captured_at || Date.now()).toLocaleDateString()}</span>
                  <button
                    onClick={() => onPhotoClick(doc.id)}
                    className="text-purple-400 hover:text-purple-300 font-bold hover:underline"
                  >
                    Open Full OCR Panel
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="py-24 text-center glass-panel rounded-xl text-slate-400 text-sm">
          {filterQuery ? 'No documents matched your text query.' : 'No scanned documents, receipts, or prescriptions found yet.'}
        </div>
      )}
    </div>
  );
}
