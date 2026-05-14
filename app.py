# ------------------------------------------------
# Weather Info API — One Call API 3.0
# Endpoint: /weather?city=Karachi
# Endpoint: /weather?lat=24.86&lon=67.01
# ------------------------------------------------

import requests
from flask import Flask, jsonify, request
import os

app = Flask(__name__)

API_KEY = os.environ.get("WEATHER_API_KEY", "893ace03dd066626cc8e7a62b69a92ca")
GEOCODE_URL = "http://api.openweathermap.org/geo/1.0/direct"
ONECALL_URL = "https://api.openweathermap.org/data/3.0/onecall"

def city_to_coords(city):
    params = {"q": city, "limit": 1, "appid": API_KEY}
    response = requests.get(GEOCODE_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    if not data:
        return None, None, None, None
    return data[0]["lat"], data[0]["lon"], data[0]["name"], data[0]["country"]

def get_onecall(lat, lon):
    params = {
        "lat": lat,
        "lon": lon,
        "exclude": "minutely,alerts",
        "units": "metric",
        "appid": API_KEY
    }
    response = requests.get(ONECALL_URL, params=params, timeout=10)
    response.raise_for_status()
    return response.json()

def format_response(data, city_name, country):
    current = data["current"]
    daily = data["daily"][0]
    return {
        "status": "success",
        "city": city_name,
        "country": country,
        "coordinates": {"lat": data["lat"], "lon": data["lon"]},
        "current": {
            "temperature": current["temp"],
            "feels_like": current["feels_like"],
            "humidity": current["humidity"],
            "uv_index": current.get("uvi", "N/A"),
            "wind_speed": current["wind_speed"],
            "visibility": current.get("visibility", "N/A"),
            "condition": current["weather"][0]["main"],
            "description": current["weather"][0]["description"],
            "icon": f"https://openweathermap.org/img/wn/{current['weather'][0]['icon']}@2x.png"
        },
        "today": {
            "temp_min": daily["temp"]["min"],
            "temp_max": daily["temp"]["max"],
            "sunrise": daily["sunrise"],
            "sunset": daily["sunset"],
            "summary": daily.get("summary", "")
        },
        "hourly_forecast": [
            {
                "time": h["dt"],
                "temp": h["temp"],
                "condition": h["weather"][0]["main"],
                "icon": f"https://openweathermap.org/img/wn/{h['weather'][0]['icon']}@2x.png"
            }
            for h in data["hourly"][:6]
        ],
        "daily_forecast": [
            {
                "day": d["dt"],
                "temp_min": d["temp"]["min"],
                "temp_max": d["temp"]["max"],
                "condition": d["weather"][0]["main"],
                "icon": f"https://openweathermap.org/img/wn/{d['weather'][0]['icon']}@2x.png"
            }
            for d in data["daily"][:5]
        ]
    }

@app.route('/')
def index():
    return jsonify({
        "api": "Weather Info API — One Call 3.0",
        "endpoints": {
            "by_city": "/weather?city=Karachi",
            "by_coordinates": "/weather?lat=24.86&lon=67.01"
        },
        "example": "/weather?city=Karachi"
    })

@app.route('/weather', methods=['GET'])
def weather():
    city = request.args.get('city')
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    city_name = city
    country = ""

    if not city and not (lat and lon):
        return jsonify({"error": "Provide 'city' or 'lat' and 'lon'"}), 400

    try:
        if city:
            lat, lon, city_name, country = city_to_coords(city)
            if not lat:
                return jsonify({"error": "City not found"}), 404

        data = get_onecall(lat, lon)
        result = format_response(data, city_name, country)
        return jsonify(result)

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            return jsonify({"error": "Invalid API key"}), 401
        if e.response.status_code == 404:
            return jsonify({"error": "City not found"}), 404
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
