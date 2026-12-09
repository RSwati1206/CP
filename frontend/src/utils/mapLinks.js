/**
 * Shared map URLs & free OSRM routing utilities (zero paid API keys).
 */

export const DEFAULT_BENGALURU_COORDS = { lat: 12.9260, lng: 77.5210 };

export function getGoogleMapsJourneyUrl(destLat, destLng, originCoords = null) {
  const params = new URLSearchParams({
    api: '1',
    destination: `${destLat},${destLng}`,
  });
  if (originCoords && originCoords.lat && originCoords.lng && originCoords.isLiveGps) {
    params.set('origin', `${originCoords.lat},${originCoords.lng}`);
  }
  return `https://www.google.com/maps/dir/?${params.toString()}`;
}

export function getGoogleStreetViewUrl(lat, lng) {
  return `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${lat},${lng}`;
}

export async function fetchOsrmDirections(originLat, originLng, destLat, destLng) {
  const url = `https://router.project-osrm.org/route/v1/driving/${originLng},${originLat};${destLng},${destLat}?overview=full&geometries=geojson`;
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error('Unable to fetch driving route from OSRM');
  }
  const data = await res.json();
  if (!data.routes || data.routes.length === 0) {
    throw new Error('No route found between locations');
  }
  const route = data.routes[0];
  // GeoJSON comes as [lng, lat]; Leaflet expects [lat, lng]
  const coordinates = route.geometry.coordinates.map(([lng, lat]) => [lat, lng]);
  return {
    distanceKm: Number((route.distance / 1000).toFixed(2)),
    durationMin: Math.max(1, Math.round(route.duration / 60)),
    coordinates,
  };
}

export function getCurrentBrowserLocation() {
  return new Promise((resolve) => {
    if (!navigator.geolocation) {
      resolve({ ...DEFAULT_BENGALURU_COORDS, isLiveGps: false });
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        resolve({
          lat: pos.coords.latitude,
          lng: pos.coords.longitude,
          isLiveGps: true,
        });
      },
      () => {
        resolve({ ...DEFAULT_BENGALURU_COORDS, isLiveGps: false });
      },
      { timeout: 6000, maximumAge: 60000 }
    );
  });
}
