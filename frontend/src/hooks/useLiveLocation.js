import { useState, useEffect, useRef, useCallback } from 'react';
import { api } from '../services/api';

function distanceMeters(lat1, lng1, lat2, lng2) {
  const R = 6371000;
  const toRad = (deg) => (deg * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function formatGeolocationError(err) {
  if (!err) {
    return 'Unable to detect your live GPS location.';
  }
  if (err.code === 1) {
    return 'Location permission denied. Enable location access in your browser settings to detect your live GPS coordinates.';
  }
  if (err.code === 2) {
    return 'GPS signal unavailable right now. Check device location services and try again.';
  }
  if (err.code === 3) {
    return 'Live GPS detection timed out. Move near a window or retry.';
  }
  return err.message || 'Unable to detect your live location.';
}

/**
 * Tracks real browser GPS coordinates with high-accuracy watchPosition + reverse geocoding.
 * Never invents or hardcodes default user coordinates when GPS is unavailable or denied.
 */
export function useLiveLocation({ autoStart = true } = {}) {
  const [coords, setCoords] = useState(null);
  const [address, setAddress] = useState('');
  const [status, setStatus] = useState('idle'); // 'idle' | 'locating' | 'active' | 'denied' | 'error' | 'unsupported'
  const [error, setError] = useState('');
  const watchIdRef = useRef(null);
  const lastGeocodedRef = useRef(null);

  const handleSuccess = useCallback((pos) => {
    const { latitude, longitude, accuracy } = pos.coords;
    const nextCoords = {
      lat: latitude,
      lng: longitude,
      accuracy: Math.round(accuracy || 0),
    };
    setCoords(nextCoords);
    setStatus('active');
    setError('');

    const prev = lastGeocodedRef.current;
    if (!prev || distanceMeters(prev.lat, prev.lng, latitude, longitude) > 50) {
      lastGeocodedRef.current = { lat: latitude, lng: longitude };
      api.reverseGeocode(latitude, longitude)
        .then((res) => {
          if (res?.address) {
            setAddress(res.address);
          }
        })
        .catch(() => {});
    }
  }, []);

  const handleError = useCallback((err) => {
    setError(formatGeolocationError(err));
    if (err?.code === 1) {
      setStatus('denied');
      setCoords(null);
      if (watchIdRef.current !== null && navigator.geolocation) {
        navigator.geolocation.clearWatch(watchIdRef.current);
        watchIdRef.current = null;
      }
    } else {
      setStatus('error');
    }
  }, []);

  const startTracking = useCallback(() => {
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setStatus('unsupported');
      setError('Geolocation is not supported by this browser.');
      return;
    }

    setStatus((prev) => (prev === 'active' ? 'active' : 'locating'));
    setError('');

    const options = {
      enableHighAccuracy: true,
      timeout: 12000,
      maximumAge: 5000,
    };

    navigator.geolocation.getCurrentPosition(handleSuccess, handleError, options);

    if (watchIdRef.current !== null) {
      navigator.geolocation.clearWatch(watchIdRef.current);
    }
    watchIdRef.current = navigator.geolocation.watchPosition(handleSuccess, handleError, {
      enableHighAccuracy: true,
      timeout: 15000,
      maximumAge: 5000,
    });
  }, [handleError, handleSuccess]);

  useEffect(() => {
    if (autoStart) {
      startTracking();
    }
    return () => {
      if (watchIdRef.current !== null && typeof navigator !== 'undefined' && navigator.geolocation) {
        navigator.geolocation.clearWatch(watchIdRef.current);
        watchIdRef.current = null;
      }
    };
  }, [autoStart, startTracking]);

  return {
    coords,
    address,
    status,
    error,
    isWatching: watchIdRef.current !== null,
    refreshLocation: startTracking,
  };
}
