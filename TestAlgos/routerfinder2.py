import json
import math
from collections import defaultdict, deque
from datetime import datetime

class BusRouteFinder:
    """
    An algorithm to find the quickest bus route between two coordinates,
    prioritizing routes with the shortest total travel distance.
    """
    
    def __init__(self, bus_stop_file, route_file):
        """
        Initializes the route finder with paths to the data files.

        Args:
            bus_stop_file (str): Path to 'BusStopData_with_relations.json'
            route_file (str): Path to 'RouteData_filtered.json'
        """
        self.bus_stop_file = bus_stop_file
        self.route_file = route_file
        
        # --- Data structures to be built ---
        # List of all stop elements for distance calculation
        self.bus_stops = [] 
        # {stop_id: stop_element}
        self.stop_id_to_stop = {}
        # {route_id: route_element}
        self.route_id_to_route = {}
        # {route_id: [ordered_stop_ids]}
        self.route_id_to_stops = {}
        # {stop_id: {set_of_route_ids}}
        self.stop_id_to_routes = defaultdict(set)
        # {route_id: {set_of_connected_route_ids}}
        self.route_adjacency_graph = defaultdict(set)

    def _haversine(self, lat1, lon1, lat2, lon2):
        """
        Calculate the great-circle distance in kilometers between two points 
        on the earth (specified in decimal degrees).
        """
        # Convert decimal degrees to radians
        lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2])

        # Haversine formula
        dlon = lon2 - lon1 
        dlat = lat2 - lat1 
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a)) 
        r = 6371 # Radius of earth in kilometers
        return c * r

    def build_data_structures(self):
        """
        Loads all data from files and builds the internal
        lookup maps and graph.
        """
        print("Building data structures...")
        
        # --- 1. Load Bus Stop Data ---
        print(f"Loading bus stop data from '{self.bus_stop_file}'...")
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

        # --- 2. Load Route Data ---
        print(f"Loading route data from '{self.route_file}'...")
        try:
            with open(self.route_file, 'r') as f:
                route_data = json.load(f)

            if 'elements' in route_data:
                for route in route_data['elements']:
                    if route.get('type') == 'relation':
                        route_id = route.get('id')
                        if route_id:
                            self.route_id_to_route[route_id] = route
                            # Store the ordered list of stop IDs for this route
                            ordered_stops = [
                                m['ref'] for m in route.get('members', []) 
                                if m.get('type') == 'node' and m.get('ref') is not None
                            ]
                            self.route_id_to_stops[route_id] = ordered_stops
            print(f"Loaded {len(self.route_id_to_route)} routes.")
        except Exception as e:
            print(f"Error loading route data: {e}")
            return

        # --- 3. Build Route Adjacency Graph (for transfers) ---
        print("Building route transfer graph...")
        # For every stop, look at all routes that pass through it.
        # All those routes are connected to each other.
        for stop_id, routes_at_this_stop in self.stop_id_to_routes.items():
            routes_list = list(routes_at_this_stop)
            # Iterate through all unique pairs of routes at this stop
            for i in range(len(routes_list)):
                for j in range(i + 1, len(routes_list)):
                    route1 = routes_list[i]
                    route2 = routes_list[j]
                    # Add a two-way edge to the graph
                    self.route_adjacency_graph[route1].add(route2)
                    self.route_adjacency_graph[route2].add(route1)
        
        print(f"Transfer graph built. {len(self.route_adjacency_graph)} routes have transfers.")
        print("--- Data structures are ready. ---")

    def find_closest_stop(self, lat, lon):
        """
        Finds the closest bus stop element to a given lat/lon.
        """
        if not self.bus_stops:
            return None, None
        
        min_dist = float('inf')
        closest_stop = None
        
        for stop in self.bus_stops:
            stop_lat = stop.get('lat')
            stop_lon = stop.get('lon')
            if stop_lat is not None and stop_lon is not None:
                dist = self._haversine(lat, lon, stop_lat, stop_lon)
                if dist < min_dist:
                    min_dist = dist
                    closest_stop = stop
                    
        return closest_stop, min_dist

    def _calculate_route_distance(self, route_id, start_stop_id, end_stop_id):
        """
        Calculate the total distance traveled on a route between two stops.
        """
        ordered_stop_ids = self.route_id_to_stops.get(route_id, [])
        
        try:
            start_index = ordered_stop_ids.index(start_stop_id)
            end_index = ordered_stop_ids.index(end_stop_id)
        except ValueError:
            return float('inf')  # Invalid route
        
        # Get the path of stops
        if start_index < end_index:
            path_stop_ids = ordered_stop_ids[start_index : end_index + 1]
        else:
            path_stop_ids = ordered_stop_ids[end_index : start_index + 1]
            path_stop_ids.reverse()
        
        # Calculate total distance by summing distances between consecutive stops
        total_distance = 0
        for i in range(len(path_stop_ids) - 1):
            stop1 = self.stop_id_to_stop.get(path_stop_ids[i])
            stop2 = self.stop_id_to_stop.get(path_stop_ids[i + 1])
            
            if stop1 and stop2:
                lat1, lon1 = stop1.get('lat'), stop1.get('lon')
                lat2, lon2 = stop2.get('lat'), stop2.get('lon')
                
                if all([lat1, lon1, lat2, lon2]):
                    total_distance += self._haversine(lat1, lon1, lat2, lon2)
        
        return total_distance

    def _get_stops_for_route(self, route_id, start_stop_id, end_stop_id):
        """
        Returns a list of stop dicts (id, name, lat, lon) between start and end on route_id.
        """
        ordered_stop_ids = self.route_id_to_stops.get(route_id, [])
        try:
            start_index = ordered_stop_ids.index(start_stop_id)
            end_index = ordered_stop_ids.index(end_stop_id)
        except ValueError:
            return [{"error": "Stop order not found in route data."}]

        # slice in correct direction
        if start_index < end_index:
            path_stop_ids = ordered_stop_ids[start_index : end_index + 1]
        else:
            path_stop_ids = ordered_stop_ids[end_index : start_index + 1]
            path_stop_ids.reverse()

        stop_objs = []
        for stop_id in path_stop_ids:
            stop = self.stop_id_to_stop.get(stop_id)
            if stop:
                stop_objs.append({
                    "id": stop_id,
                    "name": stop.get("tags", {}).get("name", f"Stop ID {stop_id}"),
                    "lat": stop.get("lat"),
                    "lon": stop.get("lon")
                })
            else:
                stop_objs.append({
                    "id": stop_id,
                    "name": f"Stop ID {stop_id}",
                    "lat": None,
                    "lon": None
                })
        return stop_objs


    def _find_best_direct_route(self, start_stop_id, end_stop_id, common_routes):
        """
        Find the direct route with the shortest distance between two stops.
        """
        best_route_id = None
        min_distance = float('inf')
        
        for route_id in common_routes:
            distance = self._calculate_route_distance(route_id, start_stop_id, end_stop_id)
            if distance < min_distance:
                min_distance = distance
                best_route_id = route_id
        
        return best_route_id, min_distance

    def _find_shortest_distance_path(self, start_stop_id, end_stop_id, start_route_set, end_route_set):
        """
        Performs BFS to find all paths with minimal transfers, then selects
        the path with the shortest total travel distance.
        """
        queue = deque()
        visited = set()
        min_transfers = float('inf')
        all_paths = []
        
        # Start BFS from all routes connected to the start stop
        for start_route in start_route_set:
            queue.append((start_route, [start_route]))
            visited.add(start_route)
            
        while queue:
            current_route, path = queue.popleft()
            
            # Skip paths longer than the minimum we've found
            if len(path) - 1 > min_transfers:
                continue
            
            # GOAL: Have we reached a route connected to the end stop?
            if current_route in end_route_set:
                transfers = len(path) - 1
                if transfers < min_transfers:
                    min_transfers = transfers
                    all_paths = [path]
                elif transfers == min_transfers:
                    all_paths.append(path)
                continue
                
            # Explore neighbors (transfers)
            for neighbor_route in self.route_adjacency_graph[current_route]:
                if neighbor_route not in visited:
                    visited.add(neighbor_route)
                    new_path = path + [neighbor_route]
                    queue.append((neighbor_route, new_path))
        
        if not all_paths:
            return None, float('inf')
        
        # Now calculate total distance for each path and pick the shortest
        best_path = None
        min_total_distance = float('inf')
        
        for path in all_paths:
            total_distance = 0
            current_stop_id = start_stop_id
            
            for i, route_id in enumerate(path):
                if i == len(path) - 1:
                    # Last route: go to end stop
                    next_stop_id = end_stop_id
                else:
                    # Find transfer point to next route
                    next_route_id = path[i + 1]
                    current_route_stops = set(self.route_id_to_stops.get(route_id, []))
                    next_route_stops = set(self.route_id_to_stops.get(next_route_id, []))
                    transfer_stops = current_route_stops & next_route_stops
                    
                    if not transfer_stops:
                        total_distance = float('inf')
                        break
                    
                    # Choose the transfer stop that minimizes distance from current position
                    best_transfer_stop = None
                    min_segment_dist = float('inf')
                    
                    for transfer_stop_id in transfer_stops:
                        segment_dist = self._calculate_route_distance(route_id, current_stop_id, transfer_stop_id)
                        if segment_dist < min_segment_dist:
                            min_segment_dist = segment_dist
                            best_transfer_stop = transfer_stop_id
                    
                    next_stop_id = best_transfer_stop
                
                # Add this segment's distance
                segment_distance = self._calculate_route_distance(route_id, current_stop_id, next_stop_id)
                total_distance += segment_distance
                current_stop_id = next_stop_id
            
            if total_distance < min_total_distance:
                min_total_distance = total_distance
                best_path = path
        
        return best_path, min_total_distance

    def find_route(self, start_lat, start_lon, end_lat, end_lon):
        """
        Main public method to find a route between two coordinate pairs.
        Returns the route with the shortest total travel distance.
        
        Returns:
            A dictionary describing the found route.
        """
        
        # --- 1. Find Closest Stops ---
        start_stop_elem, start_dist = self.find_closest_stop(start_lat, start_lon)
        end_stop_elem, end_dist = self.find_closest_stop(end_lat, end_lon)
        
        if not start_stop_elem or not end_stop_elem:
            return {"error": "Could not find valid start or end stops."}
        
        start_stop_id = start_stop_elem['id']
        start_stop_name = start_stop_elem.get('tags', {}).get('name', f'Stop ID {start_stop_id}')
        start_stop_lat = start_stop_elem.get('lat')
        start_stop_lon = start_stop_elem.get('lon')

        end_stop_id = end_stop_elem['id']
        end_stop_name = end_stop_elem.get('tags', {}).get('name', f'Stop ID {end_stop_id}')
        end_stop_lat = end_stop_elem.get('lat')
        end_stop_lon = end_stop_elem.get('lon')

        result = {
            "start_stop": {
                "name": start_stop_name, 
                "id": start_stop_id,
                "lat": start_stop_lat,
                "lon": start_stop_lon,
                "distance_km": round(start_dist, 2)
            },
            "end_stop": {
                "name": end_stop_name, 
                "id": end_stop_id,
                "lat": end_stop_lat,
                "lon": end_stop_lon,
                "distance_km": round(end_dist, 2)
            }
        }
        
        # --- 2. Check for Direct Route ---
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
            # Find the direct route with shortest distance
            best_route_id, route_distance = self._find_best_direct_route(start_stop_id, end_stop_id, common_routes)
            route_info = self.route_id_to_route.get(best_route_id, {})
            route_name = route_info.get('tags', {}).get('name', f'Route ID {best_route_id}')
            
            result['route_type'] = "Direct"
            result['total_distance_km'] = round(route_distance, 2)
            result['route'] = {
                "name": route_name,
                "id": best_route_id,
                "stops": self._get_stops_for_route(best_route_id, start_stop_id, end_stop_id)
            }
            return result
            
        # --- 3. Find Indirect Route with Shortest Distance ---
        route_path_ids, total_distance = self._find_shortest_distance_path(
            start_stop_id, end_stop_id, start_routes, end_routes
        )
        
        if route_path_ids:
            journey_legs = []
            current_stop_id = start_stop_id
            
            for i in range(len(route_path_ids)):
                route_id = route_path_ids[i]
                route_info = self.route_id_to_route.get(route_id, {})
                route_name = route_info.get('tags', {}).get('name', f'Route ID {route_id}')
                
                leg = {"route_name": route_name, "route_id": route_id}
                
                # Determine the end stop for this leg
                if i < len(route_path_ids) - 1:
                    next_route_id = route_path_ids[i+1]
                    current_route_stops = set(self.route_id_to_stops.get(route_id, []))
                    next_route_stops = set(self.route_id_to_stops.get(next_route_id, []))
                    transfer_stop_ids = current_route_stops & next_route_stops
                    
                    # Find the best transfer stop (closest to current position)
                    best_transfer_stop_id = None
                    min_dist = float('inf')
                    
                    for transfer_stop_id in transfer_stop_ids:
                        dist = self._calculate_route_distance(route_id, current_stop_id, transfer_stop_id)
                        if dist < min_dist:
                            min_dist = dist
                            best_transfer_stop_id = transfer_stop_id
                    
                    leg_end_stop_id = best_transfer_stop_id
                else:
                    leg_end_stop_id = end_stop_id
                
                # Calculate leg distance
                leg_distance = self._calculate_route_distance(route_id, current_stop_id, leg_end_stop_id)
                leg['distance_km'] = round(leg_distance, 2)
                leg['stops'] = self._get_stops_for_route(route_id, current_stop_id, leg_end_stop_id)
                
                # Add transfer information
                if i < len(route_path_ids) - 1:
                    transfer_stop_elem = self.stop_id_to_stop.get(leg_end_stop_id, {})
                    transfer_stop_name = transfer_stop_elem.get('tags', {}).get('name', f'Stop ID {leg_end_stop_id}')
                    transfer_stop_lat = transfer_stop_elem.get('lat')
                    transfer_stop_lon = transfer_stop_elem.get('lon')
                    
                    leg['transfer_at'] = {
                        "name": transfer_stop_name,
                        "lat": transfer_stop_lat,
                        "lon": transfer_stop_lon
                    }
                
                journey_legs.append(leg)
                current_stop_id = leg_end_stop_id
                
            result['route_type'] = "Indirect"
            result['transfers_needed'] = len(route_path_ids) - 1
            result['total_distance_km'] = round(total_distance, 2)
            result['journey'] = journey_legs
            return result

        # --- 4. No Route Found ---
        result['error'] = "No route found, even with transfers."
        return result
    
    def export_result_to_json(self, result, output_file="route_result.json"):
        """
        Exports the route result to a JSON file.
        
        Args:
            result (dict): The route result dictionary
            output_file (str): Path to the output JSON file
        """
        try:
            # Add metadata to the result
            export_data = {
                "timestamp": datetime.now().isoformat(),
                "result": result
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            print(f"\n✓ Route result exported to '{output_file}'")
            return True
        except Exception as e:
            print(f"\n✗ Error exporting to JSON: {e}")
            return False

# --- Main execution block to test the algorithm ---
if __name__ == "__main__":
    
    # Define file paths
    BUS_STOP_FILE = "D:\Documents\Projects\Projects\Map-Project\TestAlgos\Data\BusStopData_with_relations.json"
    ROUTE_FILE = "D:\Documents\Projects\Projects\Map-Project\TestAlgos\Data\RouteData.json"
    OUTPUT_FILE = "route_result.json"
    
    # --- Example: Find a route ---
    
    #Mile 11
    START_LAT, START_LON =  5.690708,-0.247704

    END_LAT, END_LON = 5.547630,-0.207072
    
    print(f"Initializing Bus Route Finder...")
    finder = BusRouteFinder(bus_stop_file=BUS_STOP_FILE, route_file=ROUTE_FILE)
    
    # This loads all data and builds the graphs
    finder.build_data_structures()
    
    print("\n" + "="*30)
    print(f"Finding shortest distance route from ({START_LAT}, {START_LON}) to ({END_LAT}, {END_LON})...")
    print("="*30)
    
    # Find the route
    route_result = finder.find_route(START_LAT, START_LON, END_LAT, END_LON)
    
    # Pretty-print the JSON result to console
    print(json.dumps(route_result, indent=2))
    
    # Export the result to a JSON file
    finder.export_result_to_json(route_result, OUTPUT_FILE)