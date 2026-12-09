import React, { useState, useEffect } from 'react';
import { RotateCcw, RotateCw, Compass, Map as MapIcon, ExternalLink, AlertTriangle } from 'lucide-react';
import { API_BASE } from '../services/api';

/**
 * Displays real Google Street View imagery (via backend /api/maps/streetview proxy)
 * inside the existing map slot, with camera rotation and a Back to Map control.
 * Never renders mock/placeholder imagery when coverage or credentials are missing.
 */
export default function StreetViewPanel({
  streetView,
  loading = false,
  businessName = '',
  onClose,
  className = 'h-[520px] w-full rounded-2xl',
}) {
  const [heading, setHeading] = useState(streetView?.heading || 0);
  const [imgError, setImgError] = useState(false);

  useEffect(() => {
    setHeading(streetView?.heading || 0);
    setImgError(false);
  }, [streetView?.pano_id, streetView?.heading]);

  if (loading) {
    return (
      <div className={`${className} bg-slate-900 border border-teal-500/30 flex flex-col items-center justify-center text-slate-300 gap-2`}>
        <div className="w-8 h-8 border-2 border-teal-400 border-t-transparent rounded-full animate-spin" />
        <span className="text-xs font-semibold">Checking Google Street View coverage...</span>
      </div>
    );
  }

  if (!streetView?.available || imgError) {
    const message = imgError
      ? 'Street View is not available for this location.'
      : (streetView?.message || 'Street View is not available for this location.');
    return (
      <div className={`${className} bg-slate-900 border border-amber-500/40 p-5 flex flex-col items-center justify-center text-center gap-3`}>
        <AlertTriangle className="w-8 h-8 text-amber-400" />
        <p className="text-xs sm:text-sm font-bold text-amber-200 max-w-md">{message}</p>
        {streetView?.error === 'GOOGLE_MAPS_API_KEY_MISSING' && (
          <p className="text-[11px] text-slate-400 max-w-md">
            Configure <code className="text-teal-300">GOOGLE_MAPS_API_KEY</code> on the backend with the{' '}
            <strong className="text-slate-200">Street View Static API</strong> enabled.
          </p>
        )}
        <button
          type="button"
          onClick={onClose}
          className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-teal-300 border border-teal-500/35 rounded-xl text-xs font-bold flex items-center gap-1.5 cursor-pointer"
        >
          <MapIcon className="w-3.5 h-3.5" /> Back to Map
        </button>
      </div>
    );
  }

  const normalizedHeading = ((Math.round(heading) % 360) + 360) % 360;
  const imageSrc = `${API_BASE}/maps/streetview/image?pano_id=${encodeURIComponent(streetView.pano_id)}&heading=${normalizedHeading}&pitch=0&fov=85`;

  return (
    <div className={`${className} relative overflow-hidden bg-slate-950 border border-teal-500/35`}>
      <img
        src={imageSrc}
        alt={`Google Street View near ${businessName}`}
        onError={() => setImgError(true)}
        className="w-full h-full object-cover"
      />

      {/* Top Overlay Header */}
      <div className="absolute top-2.5 left-2.5 right-2.5 flex flex-wrap items-center justify-between gap-2 pointer-events-none">
        <div className="pointer-events-auto px-2.5 py-1 rounded-lg bg-slate-950/85 backdrop-blur-md border border-teal-500/35 text-[11px] text-teal-200 font-semibold">
          Google Street View · {streetView.distance_meters}m from store ({normalizedHeading}°)
        </div>

        <button
          type="button"
          onClick={onClose}
          className="pointer-events-auto px-3 py-1.5 rounded-lg bg-slate-950/90 hover:bg-slate-900 text-white border border-slate-700 text-xs font-bold flex items-center gap-1.5 shadow-md cursor-pointer"
        >
          <MapIcon className="w-3.5 h-3.5 text-teal-400" /> Back to Map
        </button>
      </div>

      {/* Bottom Camera Controls */}
      <div className="absolute bottom-2.5 left-2.5 right-2.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setHeading((h) => h - 45)}
            className="px-2.5 py-1.5 rounded-lg bg-slate-950/85 hover:bg-slate-900 text-slate-200 border border-slate-700 text-[11px] font-bold flex items-center gap-1 cursor-pointer"
            title="Rotate camera left"
          >
            <RotateCcw className="w-3 h-3" /> Left
          </button>
          <button
            type="button"
            onClick={() => setHeading(streetView.heading || 0)}
            className="px-2.5 py-1.5 rounded-lg bg-slate-950/85 hover:bg-slate-900 text-teal-300 border border-teal-500/40 text-[11px] font-bold flex items-center gap-1 cursor-pointer"
            title="Face storefront entrance"
          >
            <Compass className="w-3 h-3" /> Face Shop
          </button>
          <button
            type="button"
            onClick={() => setHeading((h) => h + 45)}
            className="px-2.5 py-1.5 rounded-lg bg-slate-950/85 hover:bg-slate-900 text-slate-200 border border-slate-700 text-[11px] font-bold flex items-center gap-1 cursor-pointer"
            title="Rotate camera right"
          >
            Right <RotateCw className="w-3 h-3" />
          </button>
        </div>

        {streetView.google_url && (
          <a
            href={streetView.google_url}
            target="_blank"
            rel="noopener noreferrer"
            className="px-2.5 py-1.5 rounded-lg bg-teal-600/90 hover:bg-teal-500 text-white text-[11px] font-bold flex items-center gap-1"
          >
            Open Panorama <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>
    </div>
  );
}
