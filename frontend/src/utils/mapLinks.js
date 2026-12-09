/**
 * Shared Google Maps navigation helpers (no hardcoded fallback user locations).
 */

export const BENGALURU_VIEWPORT_CENTER = { lat: 12.9260, lng: 77.5450 };

export function getGoogleMapsJourneyUrl(destLat, destLng, originCoords = null, travelMode = 'driving') {
  const modeMap = {
    driving: 'driving',
    walking: 'walking',
    cycling: 'bicycling',
  };
  const params = new URLSearchParams({
    api: '1',
    destination: `${destLat},${destLng}`,
    travelmode: modeMap[travelMode] || 'driving',
  });
  if (originCoords && Number.isFinite(originCoords.lat) && Number.isFinite(originCoords.lng)) {
    params.set('origin', `${originCoords.lat},${originCoords.lng}`);
  }
  return `https://www.google.com/maps/dir/?${params.toString()}`;
}
