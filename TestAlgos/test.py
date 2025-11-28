import json
import math
from collections import defaultdict, deque

class BusRouteFinder:
    
    def __init__(self, bus_stop_file, route_file):
        self.bus_stop_file = bus_stop_file
        self.route_file = route_file
        self.bus_stops = [] 
        self.stop_id_to_stop = {}
        self.route_id_to_route = {}
        self.route_id_to_stops = {}
        self.stop_id_to_routes = defaultdict(set)
        self.route_adjacency_graph = defaultdict(set)

    def _haversine(self, lat1, lon1, lat2, lon2):
        lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2])
        dlon = lon2 - lon1 
        dlat = lat2 - lat1 
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a)) 
        r = 6371 # Radius of earth in kilometers
        return c * r

    def build_data_structures(self):
        print("Building data structures...")
        
        # 1. Load Bus Stop Data
        try:
            with open(self.bus_stop_file, 'r') as f:
                bus_data = json.load(f)
            if 'elements' in bus_data:
                self.bus_stops = [el for el in bus_data['elements'] if el.get('type') == 'node']
                for stop in self.bus_stops:
                    stop_id = stop.get('id')
                    if stop_id:
                        self.stop_id_to_stop[stop_id] = stop
                        self.stop_id_to_routes[stop_id] = set(stop.get('relations', []))
            print(f"Loaded {len(self.bus_stops)} bus stops.")
        except Exception as e:
            print(f"Error loading bus stop data: {e}")
            return

        # 2. Load Route Data
        try:
            with open(self.route_file, 'r') as f:
                route_data = json.load(f)
            if 'elements' in route_data:
                for route in route_data['elements']:
                    if route.get('type') == 'relation':
                        route_id = route.get('id')
                        if route_id:
                            self.route_id_to_route[route_id] = route
                            ordered_stops = [
                                m['ref'] for m in route.get('members', []) 
                                if m.get('type') == 'node' and m.get('ref') is not None
                            ]
                            self.route_id_to_stops[route_id] = ordered_stops
            print(f"Loaded {len(self.route_id_to_route)} routes.")
        except Exception as e:
            print(f"Error loading route data: {e}")
            return

        # 3. Build Route Adjacency Graph (for transfers)
        print("Building route transfer graph...")
        for stop_id, routes_at_this_stop in self.stop_id_to_routes.items():
            routes_list = list(routes_at_this_stop)
            for i in range(len(routes_list)):
                for j in range(i + 1, len(routes_list)):
                    route1, route2 = routes_list[i], routes_list[j]
                    self.route_adjacency_graph[route1].add(route2)
                    self.route_adjacency_graph[route2].add(route1)
        print("--- Data structures are ready. ---")

    def find_closest_stop(self, lat, lon):
        if not self.bus_stops:
            return None
        min_dist = float('inf')
        closest_stop = None
        for stop in self.bus_stops:
            stop_lat, stop_lon = stop.get('lat'), stop.get('lon')
            if stop_lat is not None and stop_lon is not None:
                dist = self._haversine(lat, lon, stop_lat, stop_lon)
                if dist < min_dist:
                    min_dist = dist
                    closest_stop = stop
        return closest_stop, min_dist

    def _get_stop_coords_for_route(self, route_id, start_stop_id, end_stop_id):
        """
        MODIFIED: Gets the list of stop coordinates (lat/lon) between a start and end stop.
        """
        ordered_stop_ids = self.route_id_to_stops.get(route_id, [])
        try:
            start_index = ordered_stop_ids.index(start_stop_id)
            end_index = ordered_stop_ids.index(end_stop_id)
        except ValueError:
            return [{"error": "Stop order not found in route data."}]

        if start_index < end_index:
            path_stop_ids = ordered_stop_ids[start_index : end_index + 1]
        else:
            path_stop_ids = ordered_stop_ids[end_index : start_index + 1]
            path_stop_ids.reverse()
        
        # Map IDs to coordinates
        stop_coords = []
        for stop_id in path_stop_ids:
            stop = self.stop_id_to_stop.get(stop_id)
            if stop and stop.get('lat') is not None:
                stop_coords.append({"lat": stop['lat'], "lon": stop['lon']})
        return stop_coords

    def _find_shortest_transfer_path(self, start_route_set, end_route_set):
        queue = deque()
        visited = set()
        for start_route in start_route_set:
            queue.append((start_route, [start_route]))
            visited.add(start_route)
        while queue:
            current_route, path = queue.popleft()
            if current_route in end_route_set:
                return path
            for neighbor_route in self.route_adjacency_graph[current_route]:
                if neighbor_route not in visited:
                    visited.add(neighbor_route)
                    queue.append((neighbor_route, path + [neighbor_route]))
        return None

    def find_route(self, start_lat, start_lon, end_lat, end_lon):
        start_stop_elem, start_dist = self.find_closest_stop(start_lat, start_lon)
        end_stop_elem, end_dist = self.find_closest_stop(end_lat, end_lon)
        
        if not start_stop_elem or not end_stop_elem:
            return {"error": "Could not find valid start or end stops."}

        start_stop_id = start_stop_elem['id']
        start_stop_name = start_stop_elem.get('tags', {}).get('name')
        end_stop_id = end_stop_elem['id']
        end_stop_name = end_stop_elem.get('tags', {}).get('name')

        result = {
            "start_stop": {"name": start_stop_name, "id": start_stop_id, "distance_km": round(start_dist, 2)},
            "end_stop": {"name": end_stop_name, "id": end_stop_id, "distance_km": round(end_dist, 2)}
        }
        
        start_routes = self.stop_id_to_routes.get(start_stop_id, set())
        end_routes = self.stop_id_to_routes.get(end_stop_id, set())
        
        if not start_routes:
            result['error'] = f"Start stop '{start_stop_name}' is not part of any known routes."
            return result
        if not end_routes:
            result['error'] = f"End stop '{end_stop_name}' is not part of any known routes."
            return result
        
        common_routes = start_routes & end_routes
        
        if common_routes:
            direct_route_id = list(common_routes)[0]
            route_name = self.route_id_to_route.get(direct_route_id, {}).get('tags', {}).get('name')
            
            result['route_type'] = "Direct"
            result['route'] = {
                "name": route_name,
                "id": direct_route_id,
                # --- THIS IS THE KEY CHANGE ---
                "stops": self._get_stop_coords_for_route(direct_route_id, start_stop_id, end_stop_id)
            }
            return result
            
        # (Note: For a full solution, the indirect route logic below
        # would also need to be modified to return coordinates.)
        
        route_path_ids = self._find_shortest_transfer_path(start_routes, end_routes)
        if route_path_ids:
            result['route_type'] = "Indirect"
            result['transfers_needed'] = len(route_path_ids) - 1
            result['journey_route_ids'] = route_path_ids
            return result

        result['error'] = "No route found, even with transfers."
        return result

# --- Main execution block to test (you would run this on your server) ---
if __name__ == "__main__":
    BUS_STOP_FILE = "BusStopData_with_relations.json"
    ROUTE_FILE = "RouteData.json"
    
    finder = BusRouteFinder(bus_stop_file=BUS_STOP_FILE, route_file=ROUTE_FILE)
    finder.build_data_structures()
    
    # --- TEST A *VALID* ROUTE ---
    # We know "Airport First" (5.606, -0.177) has routes.
    # Let's find a route from it to another stop *near* it.
    START_LAT, START_LON = 5.606, -0.177
    END_LAT, END_LON = 5.60, -0.18 # A point ~700m away
    
    print(f"Finding route from ({START_LAT}, {START_LON}) to ({END_LAT}, {END_LON})...")
    route_result = finder.find_route(START_LAT, START_LON, END_LAT, END_LON)
    
    print(json.dumps(route_result, indent=2))