/**
 * Shared map URLs, Street View road-snapping resolver & free OSRM routing utilities (zero paid API keys).
 */

export const DEFAULT_BENGALURU_COORDS = { lat: 12.9260, lng: 77.5210 };
export const MAX_STREET_SNAP_METERS = 100;

const streetViewCache = new Map();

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

export function getGoogleStreetViewUrl(lat, lng, heading = null) {
  const params = new URLSearchParams({
    api: '1',
    map_action: 'pano',
    viewpoint: `${Number(lat).toFixed(6)},${Number(lng).toFixed(6)}`,
  });
  if (heading !== null && Number.isFinite(Number(heading))) {
    params.set('heading', Number(heading).toFixed(1));
    params.set('pitch', '0');
    params.set('fov', '80');
  }
  return `https://www.google.com/maps/@?${params.toString()}`;
}

export function computeBearingDegrees(fromLat, fromLng, toLat, toLng) {
  const toRad = (deg) => (deg * Math.PI) / 180;
  const lat1 = toRad(fromLat);
  const lat2 = toRad(toLat);
  const dLon = toRad(toLng - fromLng);
  const y = Math.sin(dLon) * Math.cos(lat2);
  const x = Math.cos(lat1) * Math.sin(lat2) - Math.sin(lat1) * Math.cos(lat2) * Math.cos(dLon);
  return ((Math.atan2(y, x) * 180) / Math.PI + 360) % 360;
}

/**
 * Resolves a building-interior business coordinate to the nearest drivable public street centerline
 * and computes the camera heading facing the business entrance. Prevents Google Street View from
 * matching unrelated indoor Photo Spheres (e.g., neighboring shop interiors).
 */
export async function resolveStreetView(lat, lng) {
  const numLat = Number(lat);
  const numLng = Number(lng);
  if (!Number.isFinite(numLat) || !Number.isFinite(numLng) || Math.abs(numLat) > 90 || Math.abs(numLng) > 180) {
    return { available: false, reason: 'Invalid coordinates for Street View lookup.' };
  }

  const cacheKey = `${numLat.toFixed(6)},${numLng.toFixed(6)}`;
  if (streetViewCache.has(cacheKey)) {
    return streetViewCache.get(cacheKey);
  }

  try {
    const res = await fetch(`https://router.project-osrm.org/nearest/v1/driving/${numLng},${numLat}?number=1`);
    if (!res.ok) {
      return { available: false, reason: 'Street View road lookup service unavailable right now.' };
    }
    const data = await res.json();
    const wp = data?.waypoints?.[0];
    if (!wp || !Array.isArray(wp.location) || wp.location.length < 2) {
      return { available: false, reason: 'No public street found near this business location.' };
    }

    const snapDistanceMeters = Number(wp.distance);
    if (!Number.isFinite(snapDistanceMeters) || snapDistanceMeters > MAX_STREET_SNAP_METERS) {
      const result = {
        available: false,
        reason: `No Street View road access found within ${MAX_STREET_SNAP_METERS}m of this location.`,
      };
      streetViewCache.set(cacheKey, result);
      return result;
    }

    const [roadLng, roadLat] = wp.location;
    const heading = computeBearingDegrees(roadLat, roadLng, numLat, numLng);
    const url = getGoogleStreetViewUrl(roadLat, roadLng, heading);

    const result = {
      available: true,
      url,
      roadLat,
      roadLng,
      roadName: wp.name || 'Street Frontage',
      snapDistanceMeters: Math.round(snapDistanceMeters),
      heading: Math.round(heading),
    };
    streetViewCache.set(cacheKey, result);
    return result;
  } catch {
    return { available: false, reason: 'Unable to resolve street-level panorama coordinates right now.' };
  }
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
