import os
import math
import json
import urllib.request
import urllib.parse
import urllib.error
from flask import Blueprint, request, jsonify, Response
from backend.config import Config

maps_bp = Blueprint('maps', __name__, url_prefix='/api/maps')


def _get_google_api_key():
    return (os.getenv("GOOGLE_MAPS_API_KEY") or Config.GOOGLE_MAPS_API_KEY or "").strip()


def _haversine_meters(lat1, lng1, lat2, lng2):
    R = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _compute_bearing(from_lat, from_lng, to_lat, to_lng):
    lat1, lat2 = math.radians(from_lat), math.radians(to_lat)
    dlon = math.radians(to_lng - from_lng)
    y = math.sin(dlon) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def _decode_polyline(polyline_str):
    """Decodes Google Encoded Polyline Algorithm string into [[lat, lng], ...]."""
    points = []
    index = lat = lng = 0
    length = len(polyline_str)
    while index < length:
        for is_lng in (False, True):
            shift = result = 0
            while True:
                b = ord(polyline_str[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            delta = ~(result >> 1) if (result & 1) else (result >> 1)
            if is_lng:
                lng += delta
            else:
                lat += delta
        points.append([lat / 1e5, lng / 1e5])
    return points


def _parse_coord(val, name, min_val, max_val):
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None, f"Invalid or missing '{name}' coordinate."
    if not math.isfinite(num) or num < min_val or num > max_val:
        return None, f"Coordinate '{name}' out of valid range [{min_val}, {max_val}]."
    return num, None


@maps_bp.route('/config', methods=['GET'])
def maps_config():
    """Returns non-secret map configuration status for frontend feature detection."""
    configured = bool(_get_google_api_key())
    return jsonify({
        "google_maps_configured": configured,
        "required_apis": [
            "Street View Static API",
            "Directions API",
            "Geocoding API"
        ],
        "env_var": "GOOGLE_MAPS_API_KEY"
    }), 200


@maps_bp.route('/reverse-geocode', methods=['GET'])
def reverse_geocode():
    """Reverse-geocodes live GPS coordinates to a readable street address."""
    lat, err1 = _parse_coord(request.args.get('lat'), 'lat', -90.0, 90.0)
    lng, err2 = _parse_coord(request.args.get('lng'), 'lng', -180.0, 180.0)
    if err1 or err2:
        return jsonify({"error": err1 or err2}), 400

    api_key = _get_google_api_key()
    if api_key:
        try:
            url = (
                "https://maps.googleapis.com/maps/api/geocode/json?"
                + urllib.parse.urlencode({"latlng": f"{lat},{lng}", "key": api_key})
            )
            data = json.loads(urllib.request.urlopen(url, timeout=8).read().decode())
            if data.get("status") == "OK" and data.get("results"):
                return jsonify({
                    "address": data["results"][0].get("formatted_address"),
                    "provider": "google_geocoding"
                }), 200
        except Exception:
            pass

    # Fallback to OpenStreetMap Nominatim reverse geocoding when Google Geocoding key is unset
    try:
        url = "https://nominatim.openstreetmap.org/reverse?" + urllib.parse.urlencode({
            "lat": lat,
            "lon": lng,
            "format": "jsonv2",
            "addressdetails": 1,
        })
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "BizConnectBengaluru/1.0", "Accept": "application/json"}
        )
        data = json.loads(urllib.request.urlopen(req, timeout=8).read().decode())
        addr = data.get("address", {})
        parts = [
            addr.get("house_number"),
            addr.get("road") or addr.get("pedestrian"),
            addr.get("neighbourhood") or addr.get("suburb") or addr.get("quarter"),
            addr.get("city") or addr.get("town") or addr.get("state_district"),
        ]
        readable = ", ".join([p for p in parts if p]) or data.get("display_name")
        return jsonify({
            "address": readable,
            "provider": "openstreetmap_nominatim"
        }), 200
    except Exception as ex:
        return jsonify({"error": f"Reverse geocoding unavailable: {str(ex)}"}), 502


@maps_bp.route('/directions', methods=['GET'])
def get_directions():
    """Calculates real road distance, travel time, and route polyline from live origin to destination."""
    o_lat, err1 = _parse_coord(request.args.get('origin_lat'), 'origin_lat', -90.0, 90.0)
    o_lng, err2 = _parse_coord(request.args.get('origin_lng'), 'origin_lng', -180.0, 180.0)
    d_lat, err3 = _parse_coord(request.args.get('dest_lat'), 'dest_lat', -90.0, 90.0)
    d_lng, err4 = _parse_coord(request.args.get('dest_lng'), 'dest_lng', -180.0, 180.0)
    if err1 or err2 or err3 or err4:
        return jsonify({"error": err1 or err2 or err3 or err4}), 400

    mode = (request.args.get('mode') or 'driving').strip().lower()
    if mode not in ('driving', 'walking', 'cycling'):
        return jsonify({"error": "Invalid mode. Must be driving, walking, or cycling."}), 400

    api_key = _get_google_api_key()
    if api_key:
        google_mode = 'bicycling' if mode == 'cycling' else mode
        try:
            url = (
                "https://maps.googleapis.com/maps/api/directions/json?"
                + urllib.parse.urlencode({
                    "origin": f"{o_lat},{o_lng}",
                    "destination": f"{d_lat},{d_lng}",
                    "mode": google_mode,
                    "key": api_key,
                })
            )
            data = json.loads(urllib.request.urlopen(url, timeout=10).read().decode())
            if data.get("status") == "OK" and data.get("routes"):
                route = data["routes"][0]
                leg = route["legs"][0]
                coords = _decode_polyline(route["overview_polyline"]["points"])
                return jsonify({
                    "distance_km": round(leg["distance"]["value"] / 1000.0, 2),
                    "duration_min": max(1, round(leg["duration"]["value"] / 60.0)),
                    "mode": mode,
                    "coordinates": coords,
                    "provider": "google_directions"
                }), 200
        except Exception:
            pass

    # Multi-modal OSM routing fallback (separate car, pedestrian, and cycling road graphs)
    osm_profiles = {
        "driving": [f"https://routing.openstreetmap.de/routed-car/route/v1/driving/{o_lng},{o_lat};{d_lng},{d_lat}?overview=full&geometries=geojson",
                    f"https://router.project-osrm.org/route/v1/driving/{o_lng},{o_lat};{d_lng},{d_lat}?overview=full&geometries=geojson"],
        "walking": [f"https://routing.openstreetmap.de/routed-foot/route/v1/driving/{o_lng},{o_lat};{d_lng},{d_lat}?overview=full&geometries=geojson"],
        "cycling": [f"https://routing.openstreetmap.de/routed-bike/route/v1/driving/{o_lng},{o_lat};{d_lng},{d_lat}?overview=full&geometries=geojson"],
    }

    last_err = "Routing provider unavailable"
    for candidate_url in osm_profiles[mode]:
        try:
            req = urllib.request.Request(candidate_url, headers={"User-Agent": "BizConnectBengaluru/1.0"})
            data = json.loads(urllib.request.urlopen(req, timeout=10).read().decode())
            if data.get("code") == "Ok" and data.get("routes"):
                route = data["routes"][0]
                coords = [[pt[1], pt[0]] for pt in route["geometry"]["coordinates"]]
                return jsonify({
                    "distance_km": round(route["distance"] / 1000.0, 2),
                    "duration_min": max(1, round(route["duration"] / 60.0)),
                    "mode": mode,
                    "coordinates": coords,
                    "provider": "osm_osrm"
                }), 200
        except Exception as ex:
            last_err = str(ex)

    return jsonify({"error": f"Unable to calculate {mode} route: {last_err}"}), 502


@maps_bp.route('/streetview', methods=['GET'])
def streetview_metadata():
    """
    Resolves genuine Google Street View panorama metadata for a business's coordinates.
    Never mocks imagery if Google Maps API credentials are missing.
    """
    lat, err1 = _parse_coord(request.args.get('lat'), 'lat', -90.0, 90.0)
    lng, err2 = _parse_coord(request.args.get('lng'), 'lng', -180.0, 180.0)
    if err1 or err2:
        return jsonify({"error": err1 or err2}), 400

    api_key = _get_google_api_key()
    if not api_key:
        return jsonify({
            "configured": False,
            "available": False,
            "error": "GOOGLE_MAPS_API_KEY_MISSING",
            "message": "Google Street View requires GOOGLE_MAPS_API_KEY on the server with Street View Static API enabled."
        }), 200

    max_radius = min(max(request.args.get('radius', default=80, type=int), 20), 150)

    try:
        url = (
            "https://maps.googleapis.com/maps/api/streetview/metadata?"
            + urllib.parse.urlencode({
                "location": f"{lat},{lng}",
                "radius": max_radius,
                "source": "outdoor",
                "key": api_key,
            })
        )
        meta = json.loads(urllib.request.urlopen(url, timeout=10).read().decode())
        status = meta.get("status")
        if status in ("REQUEST_DENIED", "OVER_QUERY_LIMIT", "INVALID_REQUEST"):
            detail = meta.get("error_message") or status
            return jsonify({
                "configured": True,
                "available": False,
                "status": status,
                "error": "GOOGLE_STREETVIEW_API_ERROR",
                "message": f"Google Street View API error ({status}): {detail}"
            }), 200
        if status != "OK" or not meta.get("pano_id") or not meta.get("location"):
            return jsonify({
                "configured": True,
                "available": False,
                "status": status,
                "message": "Street View is not available for this location."
            }), 200

        pano_id = meta["pano_id"]
        pano_lat = float(meta["location"]["lat"])
        pano_lng = float(meta["location"]["lng"])
        dist_m = _haversine_meters(pano_lat, pano_lng, lat, lng)
        if dist_m > max_radius + 25:
            return jsonify({
                "configured": True,
                "available": False,
                "message": "Street View is not available for this location."
            }), 200

        heading = round(_compute_bearing(pano_lat, pano_lng, lat, lng), 1)
        image_url = f"/api/maps/streetview/image?pano_id={urllib.parse.quote(pano_id)}&heading={heading}&pitch=0&fov=85"
        google_url = (
            "https://www.google.com/maps/@?"
            + urllib.parse.urlencode({
                "api": "1",
                "map_action": "pano",
                "pano": pano_id,
                "viewpoint": f"{pano_lat},{pano_lng}",
                "heading": str(heading),
                "pitch": "0",
                "fov": "85",
            })
        )

        return jsonify({
            "configured": True,
            "available": True,
            "pano_id": pano_id,
            "pano_lat": pano_lat,
            "pano_lng": pano_lng,
            "distance_meters": round(dist_m, 1),
            "heading": heading,
            "date": meta.get("date"),
            "image_url": image_url,
            "google_url": google_url
        }), 200
    except Exception as ex:
        return jsonify({
            "configured": True,
            "available": False,
            "error": "STREETVIEW_LOOKUP_FAILED",
            "message": f"Unable to verify Street View coverage right now: {str(ex)}"
        }), 502


@maps_bp.route('/streetview/image', methods=['GET'])
def streetview_image_proxy():
    """Proxies Google Street View Static imagery server-side without exposing GOOGLE_MAPS_API_KEY."""
    api_key = _get_google_api_key()
    if not api_key:
        return jsonify({"error": "GOOGLE_MAPS_API_KEY is not configured."}), 503

    pano_id = (request.args.get('pano_id') or '').strip()
    if not pano_id:
        return jsonify({"error": "pano_id is required"}), 400

    heading = request.args.get('heading', default=0.0, type=float)
    pitch = max(min(request.args.get('pitch', default=0.0, type=float), 45.0), -45.0)
    fov = max(min(request.args.get('fov', default=85.0, type=float), 120.0), 30.0)

    url = (
        "https://maps.googleapis.com/maps/api/streetview?"
        + urllib.parse.urlencode({
            "size": "640x400",
            "pano": pano_id,
            "heading": str(round(heading % 360.0, 1)),
            "pitch": str(round(pitch, 1)),
            "fov": str(round(fov, 1)),
            "return_error_code": "true",
            "key": api_key,
        })
    )
    try:
        upstream = urllib.request.urlopen(url, timeout=12)
        img_bytes = upstream.read()
        content_type = upstream.headers.get("Content-Type", "image/jpeg")
        return Response(img_bytes, status=200, mimetype=content_type)
    except urllib.error.HTTPError as he:
        if he.code == 404:
            return jsonify({"error": "Street View is not available for this location."}), 404
        return jsonify({"error": f"Google Street View returned status {he.code}"}), 502
    except Exception as ex:
        return jsonify({"error": f"Failed to load Street View image: {str(ex)}"}), 502
