import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import { getGoogleMapsJourneyUrl } from '../utils/mapLinks';
import { api } from '../services/api';

// Fix Leaflet's default icon paths in bundlers
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

// Category color palettes for custom SVG markers (No pharmacy/medical)
const CATEGORY_COLORS = {
  'Restaurants & Cafes': '#ea580c', // Orange
  'Grocery & Supermarket': '#16a34a', // Green
  'Salons & Spas': '#db2777', // Pink
  'Fitness & Gym': '#7c3aed', // Purple
  'Electronics & Repair': '#2563eb', // Blue
  'Retail & Fashion': '#0891b2', // Cyan
  'Bakery & Sweets': '#d97706', // Amber
  'default': '#4f46e5'
};

function createCustomPin(color = '#2563eb', isSelected = false) {
  const size = isSelected ? 38 : 30;
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="${size}" height="${size}" fill="${color}" stroke="#ffffff" stroke-width="1.5">
      <path d="M12 0C7.58 0 4 3.58 4 8c0 5.25 7 13 8 13s8-7.75 8-13c0-4.42-3.58-8-8-8zm0 11c-1.66 0-3-1.34-3-3s1.34-3 3-3 3 1.34 3 3-1.34 3-3 3z"/>
    </svg>
  `;
  return L.divIcon({
    html: svg,
    className: 'custom-map-pin',
    iconSize: [size, size],
    iconAnchor: [size / 2, size],
    popupAnchor: [0, -size]
  });
}

function createUserLocationPin() {
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="28" height="28">
      <circle cx="12" cy="12" r="10" fill="#3b82f6" fill-opacity="0.25"/>
      <circle cx="12" cy="12" r="6" fill="#2563eb" stroke="#ffffff" stroke-width="2"/>
    </svg>
  `;
  return L.divIcon({
    html: svg,
    className: 'user-location-pin',
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

export default function LeafletMap({
  businesses = [],
  selectedBusinessId = null,
  onSelectBusiness = () => {},
  onOpenStreetView = null,
  userCoords = null,
  userAddress = '',
  centerCoords = { lat: 12.9260, lng: 77.5450 },
  zoom = 13,
  pickerMode = false,
  pickedCoords = null,
  onCoordsPicked = () => {},
  routeCoords = null,
  className = "h-[450px] w-full rounded-2xl shadow-inner"
}) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersRef = useRef({});
  const userMarkerRef = useRef(null);
  const pickerMarkerRef = useRef(null);
  const routeLayerRef = useRef(null);

  // 1. Initialize Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        center: [centerCoords.lat, centerCoords.lng],
        zoom: zoom,
        zoomControl: true,
        scrollWheelZoom: true
      });

      // Free OpenStreetMap CartoDB Positron / OSM standard tiles
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19,
      }).addTo(map);

      mapInstanceRef.current = map;

      // Picker mode click listener
      map.on('click', (e) => {
        if (pickerMode) {
          const { lat, lng } = e.latlng;
          onCoordsPicked(lat, lng);
        }
      });
    }

    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, []);

  // 2. Handle Picker Mode Pin updates
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !pickerMode) return;

    if (pickedCoords && pickedCoords.lat && pickedCoords.lng) {
      if (pickerMarkerRef.current) {
        pickerMarkerRef.current.setLatLng([pickedCoords.lat, pickedCoords.lng]);
      } else {
        const pin = L.marker([pickedCoords.lat, pickedCoords.lng], {
          draggable: true,
          icon: createCustomPin('#dc2626', true)
        }).addTo(map);

        pin.on('dragend', () => {
          const pos = pin.getLatLng();
          onCoordsPicked(pos.lat, pos.lng);
        });

        pickerMarkerRef.current = pin;
      }
      map.panTo([pickedCoords.lat, pickedCoords.lng]);
    }
  }, [pickerMode, pickedCoords]);

  // 3. Render Business Markers
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || pickerMode) return;

    // Clear previous markers
    Object.values(markersRef.current).forEach(marker => marker.remove());
    markersRef.current = {};
    if (userMarkerRef.current) {
      userMarkerRef.current.remove();
      userMarkerRef.current = null;
    }

    // Only plot actual live GPS marker when real GPS coordinates are available
    if (userCoords && Number.isFinite(userCoords.lat) && Number.isFinite(userCoords.lng)) {
      const gpsLabel = userAddress
        ? `<div class="text-xs font-semibold text-slate-800 dark:text-slate-100">You are here<br/><span class="text-[10px] font-normal opacity-80">${userAddress}</span></div>`
        : '<div class="text-xs font-semibold text-slate-800 dark:text-slate-100">Your Live GPS Location</div>';
      const uMarker = L.marker([userCoords.lat, userCoords.lng], {
        icon: createUserLocationPin()
      })
        .bindPopup(gpsLabel)
        .addTo(map);
      userMarkerRef.current = uMarker;
    }

    // Add business markers
    businesses.forEach(b => {
      if (!b.latitude || !b.longitude) return;

      const isSelected = selectedBusinessId === b.id;
      const color = CATEGORY_COLORS[b.category] || CATEGORY_COLORS['default'];
      const icon = createCustomPin(color, isSelected);

      const marker = L.marker([b.latitude, b.longitude], { icon }).addTo(map);

      // High contrast, WCAG AA compliant popup HTML
      const popupHtml = `
        <div style="min-width: 225px; max-width: 265px;" class="bizconnect-map-popup p-1">
          <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 8px;">
            <span class="popup-category" style="background-color: ${color}20; color: ${color}; border: 1.5px solid ${color}66; font-size: 10px; font-weight: 800; padding: 2px 8px; border-radius: 9999px; text-transform: uppercase; letter-spacing: 0.05em;">
              ${b.category}
            </span>
            <span class="popup-rating" style="font-size: 11px; font-weight: 800; display: flex; align-items: center; gap: 2px;">
              ★ ${b.average_rating || 'New'}
            </span>
          </div>
          <h4 class="popup-title" style="font-weight: 800; font-size: 14px; margin: 0 0 4px 0; line-height: 1.25;">
            ${b.name}
          </h4>
          <p class="popup-address" style="font-size: 11px; margin: 0 0 6px 0; line-height: 1.35;">
            ${b.address}
          </p>
          ${b.distance_km !== null && b.distance_km !== undefined ? `
            <div class="popup-distance" style="font-size: 11px; font-weight: 700; margin-bottom: 4px;">
              📍 ${b.distance_km} km straight-line
            </div>` : ''}
          <div style="font-size: 10px; font-weight: 700; color: ${b.location_verified ? '#34d399' : '#fbbf24'}; margin-bottom: 6px;">
            ${b.location_verified ? '✓ Verified OSM Pin' : '⚠ Unverified Location'}
          </div>
          ${b.active_offers_count ? `
            <div class="popup-offers" style="font-size: 11px; font-weight: 800; margin-bottom: 8px;">
              🎁 ${b.active_offers_count} Active Deal(s)
            </div>` : ''}
          <a href="/business/${b.id}" class="popup-button" style="display: block; width: 100%; text-align: center; background-color: #2563eb !important; color: #ffffff !important; -webkit-text-fill-color: #ffffff !important; font-weight: 800; font-size: 12px; padding: 9px 12px; border-radius: 10px; text-decoration: none; margin-top: 6px; box-shadow: 0 2px 5px rgba(37,99,235,0.35);">
            <span style="color: #ffffff !important; -webkit-text-fill-color: #ffffff !important; font-weight: 800;">View Store Details →</span>
          </a>
          <div style="display: flex; gap: 6px; margin-top: 6px;">
            <a href="${getGoogleMapsJourneyUrl(b.latitude, b.longitude, userCoords)}" target="_blank" rel="noopener noreferrer" style="flex: 1; text-align: center; background-color: #0d9488; color: #ffffff !important; -webkit-text-fill-color: #ffffff !important; font-weight: 700; font-size: 11px; padding: 6px 8px; border-radius: 8px; text-decoration: none;">
              Start Journey
            </a>
            <button type="button" data-sv-btn="${b.id}" style="flex: 1; text-align: center; background-color: #1e293b; color: #5eead4 !important; border: 1px solid #0f766e; font-weight: 700; font-size: 11px; padding: 6px 8px; border-radius: 8px; cursor: pointer;">
              Street View
            </button>
          </div>
          <div data-sv-status="${b.id}" style="font-size: 10px; color: #fbbf24; margin-top: 5px; line-height: 1.3; display: none;"></div>
        </div>
      `;

      marker.bindPopup(popupHtml);

      marker.on('popupopen', () => {
        const popupEl = marker.getPopup()?.getElement();
        if (!popupEl) return;
        const svBtn = popupEl.querySelector(`[data-sv-btn="${b.id}"]`);
        const svStatus = popupEl.querySelector(`[data-sv-status="${b.id}"]`);
        if (!svBtn) return;

        svBtn.onclick = async (e) => {
          e.preventDefault();
          if (onOpenStreetView) {
            onSelectBusiness(b.id);
            onOpenStreetView(b);
            return;
          }
          svBtn.textContent = 'Checking...';
          try {
            const info = await api.getStreetView(b.latitude, b.longitude);
            if (info?.available && info.google_url) {
              svBtn.textContent = 'Street View';
              window.open(info.google_url, '_blank', 'noopener,noreferrer');
            } else {
              svBtn.textContent = 'Street View';
              if (svStatus) {
                svStatus.textContent = info?.message || 'Street View is not available for this location.';
                svStatus.style.display = 'block';
              }
            }
          } catch {
            svBtn.textContent = 'Street View';
            if (svStatus) {
              svStatus.textContent = 'Unable to verify Street View coverage right now.';
              svStatus.style.display = 'block';
            }
          }
        };
      });

      marker.on('click', () => {
        onSelectBusiness(b.id);
      });

      markersRef.current[b.id] = marker;
    });

    // Auto fit bounds if businesses exist
    if (businesses.length > 0) {
      const bounds = L.latLngBounds(businesses.map(b => [b.latitude, b.longitude]));
      if (userCoords && Number.isFinite(userCoords.lat) && Number.isFinite(userCoords.lng)) {
        bounds.extend([userCoords.lat, userCoords.lng]);
      }
      map.fitBounds(bounds, { padding: [50, 50], maxZoom: 15 });
    }
  }, [businesses, userCoords, userAddress, centerCoords, pickerMode]);

  // 4. Pan to selected business when selectedBusinessId changes
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !selectedBusinessId || !markersRef.current[selectedBusinessId]) return;

    const marker = markersRef.current[selectedBusinessId];
    map.panTo(marker.getLatLng(), { animate: true, duration: 0.5 });
    marker.openPopup();
  }, [selectedBusinessId]);

  // 5. Render in-map OSRM route polyline when routeCoords changes
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (routeLayerRef.current) {
      routeLayerRef.current.remove();
      routeLayerRef.current = null;
    }

    if (Array.isArray(routeCoords) && routeCoords.length > 1) {
      const glowLine = L.polyline(routeCoords, {
        color: '#06b6d4',
        weight: 9,
        opacity: 0.28,
        lineJoin: 'round',
        lineCap: 'round'
      });
      const mainLine = L.polyline(routeCoords, {
        color: '#14b8a6',
        weight: 4.5,
        opacity: 0.95,
        lineJoin: 'round',
        lineCap: 'round'
      });

      const layerGroup = L.layerGroup([glowLine, mainLine]).addTo(map);
      routeLayerRef.current = layerGroup;
      map.fitBounds(mainLine.getBounds(), { padding: [45, 45], maxZoom: 16 });
    }
  }, [routeCoords]);

  return (
    <div className="relative w-full h-full">
      <div ref={mapContainerRef} className={className} style={{ minHeight: '380px' }} />
      {pickerMode && (
        <div className="absolute top-3 right-3 bg-white/95 dark:bg-slate-900/95 backdrop-blur-sm px-3 py-1.5 rounded-lg shadow-md text-xs font-semibold text-slate-700 dark:text-slate-200 border border-slate-200 dark:border-slate-700 z-20 pointer-events-none">
          Click map or drag marker to set business pin
        </div>
      )}
    </div>
  );
}
