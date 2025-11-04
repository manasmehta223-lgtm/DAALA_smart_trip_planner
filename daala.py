from flask import Flask, request, jsonify
from flask_cors import CORS
import math
import requests
from typing import List, Dict, Tuple, Optional

app = Flask(__name__)
CORS(app)  

#OpenTripMap API Configuration
OPENTRIPMAP_API_KEY = "OPEN_TRIP_MAP_API"  
OPENTRIPMAP_BASE_URL = "https://api.opentripmap.com/0.1/en/places"

#Tourist spot data structure
class TouristSpot:
    def init(self, name: str, cost: int, time: int, fun: int, lat: float, lng: float):
        self.name = name
        self.cost = cost
        self.time = time
        self.fun = fun
        self.lat = lat
        self.lng = lng
    
    def to_dict(self):
        return {
            'name': self.name,
            'cost': self.cost,
            'time': self.time,
            'fun': self.fun,
            'lat': self.lat,
            'lng': self.lng
        }

# distance calculation
def calculate_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance between two coordinates in kilometers using Haversine formula"""
    R = 6371  # Earth's radius in kilometers
    
    dLat = math.radians(lat2 - lat1)
    dLng = math.radians(lng2 - lng1)
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    
    a = math.sin(dLat / 2) ** 2 + math.sin(dLng / 2) ** 2 * math.cos(lat1_rad) * math.cos(lat2_rad)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c

#Fetch city coordinates using OpenTripMap
def get_city_coordinates(city_name: str) -> Optional[Dict]:
    """Get coordinates for a city using OpenTripMap Geoname API"""
    try:
        url = f"{OPENTRIPMAP_BASE_URL}/geoname"
        params = {
            'name': city_name,
            'apikey': OPENTRIPMAP_API_KEY
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data and 'lat' in data and 'lon' in data:
                return {
                    'lat': data['lat'],
                    'lng': data['lon'],
                    'country': data.get('country', ''),
                    'name': data.get('name', city_name)
                }
        return None
    except Exception as e:
        print(f"Error fetching city coordinates: {e}")
        return None

#Fetch tourist spots from OpenTripMap
def fetch_spots_from_opentripmap(city: str, limit: int = 50) -> List[TouristSpot]:
    """Fetch real tourist spots from OpenTripMap API"""
    try:
        # Step 1: Get city coordinates
        city_data = get_city_coordinates(city)
        
        if not city_data:
            print(f"Could not find coordinates for {city}")
            return []
        
        lat = city_data['lat']
        lng = city_data['lng']
        
        print(f"Found {city} at coordinates: {lat}, {lng}")
        
        # Step 2: Search for places in a radius around the city
        url = f"{OPENTRIPMAP_BASE_URL}/radius"
        params = {
            'radius': 10000,
            'lon': lng,
            'lat': lat,
            'rate': 2, 
            'format': 'json',
            'limit': limit,
            'apikey': OPENTRIPMAP_API_KEY
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code != 200:
            print(f"API Error: {response.status_code}")
            return []
        
        places = response.json()
        
        if not places:
            print(f"No places found for {city}")
            return []
        
        tourist_spots = []
        
        # Step 3: Get details for each place
        for place in places[:30]:  
            try:
                xid = place.get('xid')
                if not xid:
                    continue
                
                # Get place details
                detail_url = f"{OPENTRIPMAP_BASE_URL}/xid/{xid}"
                detail_params = {'apikey': OPENTRIPMAP_API_KEY}
                
                detail_response = requests.get(detail_url, params=detail_params, timeout=5)
                
                if detail_response.status_code == 200:
                    details = detail_response.json()
                    
                    name = details.get('name', f"Attraction {len(tourist_spots) + 1}")
                    point = details.get('point', {})
                    spot_lat = point.get('lat', lat)
                    spot_lng = point.get('lon', lng)
                    
                    # Calculate cost and time based on place kind and rating
                    kinds = details.get('kinds', '').lower()
                    rate = details.get('rate', 1)
                    
                    # Estimate cost based on place type
                    cost = 300  # Base cost
                    if 'museums' in kinds or 'historic' in kinds:
                        cost = 500
                    elif 'architecture' in kinds or 'cultural' in kinds:
                        cost = 400
                    elif 'natural' in kinds or 'parks' in kinds:
                        cost = 300
                    elif 'religion' in kinds:
                        cost = 200
                    elif 'amusements' in kinds or 'interesting_places' in kinds:
                        cost = 600
                    
                    # Add some variation
                    import random
                    cost += random.randint(-100, 200)
                    cost = max(200, cost)  # Minimum 200
                    
                    # Estimate time (2-5 hours)
                    time = random.randint(2, 5)
                    
                    # Fun score based on rating (convert 1-7 scale to 1-10)
                    fun = min(10, max(6, int(rate * 1.5)))
                    
                    spot = TouristSpot(
                        name=name,
                        cost=cost,
                        time=time,
                        fun=fun,
                        lat=spot_lat,
                        lng=spot_lng
                    )
                    
                    tourist_spots.append(spot)
                    
            except Exception as e:
                print(f"Error processing place: {e}")
                continue
        
        print(f"Fetched {len(tourist_spots)} tourist spots for {city}")
        return tourist_spots
        
    except Exception as e:
        print(f"Error fetching spots from OpenTripMap: {e}")
        return []

#Greedy Knapsack Algorithm
def greedy_knapsack(spots: List[TouristSpot], budget: int, time: int) -> List[TouristSpot]:
    """
    Select tourist spots using greedy knapsack approach
    Prioritizes spots with highest fun/cost ratio
    """
    # Sort by fun per cost ratio (descending)
    sorted_spots = sorted(spots, key=lambda s: s.fun / s.cost, reverse=True)
    
    selected = []
    remaining_budget = budget
    remaining_time = time
    
    for spot in sorted_spots:
        if spot.cost <= remaining_budget and spot.time <= remaining_time:
            selected.append(spot)
            remaining_budget -= spot.cost
            remaining_time -= spot.time
    
    return selected

#Greedy TSP Algorithm
def greedy_tsp(spots: List[TouristSpot]) -> Tuple[List[TouristSpot], float]:

    if len(spots) <= 1:
        return spots, 0.0
    
    route = [spots[0]]
    unvisited = spots[1:]
    current = spots[0]
    total_distance = 0.0
    
    while unvisited:
        nearest = min(unvisited, key=lambda s: calculate_distance(current.lat, current.lng, s.lat, s.lng))
        distance = calculate_distance(current.lat, current.lng, nearest.lat, nearest.lng)
        
        total_distance += distance
        route.append(nearest)
        current = nearest
        unvisited.remove(nearest)
    
    total_distance += calculate_distance(current.lat, current.lng, route[0].lat, route[0].lng)
    route.append(route[0]) 
    
    return route, total_distance

@app.route('/api/plan', methods=['POST'])
def plan_trip():
    try:
        data = request.get_json()
        
        # Validate input
        city = data.get('city')
        budget = data.get('budget')
        days = data.get('days')
        
        if not city or not budget or not days:
            return jsonify({'error': 'City, budget, and days are required'}), 400
        
        # Convert days to hours (8 hours per day)
        total_time = days * 8
        
        # Get tourist spots from OpenTripMap API
        spots = fetch_spots_from_opentripmap(city)
        
        if not spots:
            return jsonify({'error': f'No tourist spots found for {city}. Try another city.'}), 404
        
        # Apply greedy knapsack to select spots
        selected_spots = greedy_knapsack(spots, budget, total_time)
        
        if not selected_spots:
            return jsonify({
                'spots': [spot.to_dict() for spot in spots],
                'selected': [],
                'route': [],
                'totalCost': 0,
                'totalTime': 0,
                'totalFun': 0,
                'minDist': 0
            })
        
        # Apply greedy TSP to find optimal route
        route, min_distance = greedy_tsp(selected_spots)
        
        # Calculate totals
        total_cost = sum(spot.cost for spot in selected_spots)
        total_time = sum(spot.time for spot in selected_spots)
        total_fun = sum(spot.fun for spot in selected_spots)
        
        # Prepare response
        response = {
            'spots': [spot.to_dict() for spot in spots],
            'selected': [spot.to_dict() for spot in selected_spots],
            'route': [spot.to_dict() for spot in route],
            'totalCost': total_cost,
            'totalTime': total_time,
            'totalFun': total_fun,
            'minDist': round(min_distance, 2)
        }
        
        return jsonify(response)
    
    except Exception as e:
        print(f"Error in plan_trip: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy', 
        'message': 'Trip Planner API is running',
        'api_configured': OPENTRIPMAP_API_KEY != 'YOUR_API_KEY_HERE'
    })

if name == 'main':
    print(" Starting Trip Planner Backend Server...")
    print(" Server running on http://localhost:5000")
    print(" CORS enabled for frontend integration")
    
    if OPENTRIPMAP_API_KEY == "YOUR_API_KEY_HERE":
        print("  WARNING: Please set your OpenTripMap API key in app.py")
        print("   Get your free API key at: https://opentripmap.io/product")
    else:
        print("OpenTripMap API configured")
    
    app.run(debug=True, port=5000)