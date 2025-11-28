let map;

async function main() {
  const accessToken = 'pk.eyJ1IjoiZG9taW5vc3YiLCJhIjoiY21mZjdreHg4MGM1ejJtczdobmJnNGJ4ZiJ9.vayly2KTT0aavNTXSjRT_Q';
  await Startup(accessToken);

}

async function Startup(accessToken) {
  mapboxgl.accessToken = accessToken;
  map = new mapboxgl.Map({
    container: 'map',
    style: 'mapbox://styles/mapbox/streets-v12',
    center: [-0.2340, 5.6145],
    zoom: 12
  });

  map.on('load', () => {
    map.addLayer({
      id: 'bus-stops',
      type: 'symbol',
      source: {
        type: 'vector',
        url: 'mapbox://mapbox.transit-v2'
      },
      'source-layer': 'transit_stop_label',
      layout: {
        'icon-image': 'bus-15',
        'icon-size': 20,
        'icon-allow-overlap': true,
        'text-field': ['coalesce', ['get', 'name'], ''],
        'text-offset': [0, 1.0],
        'text-size': 12
      },
      filter: ['==', ['get','maki'], 'bus']
    });
  });
}

async function PlotStop(X){

  var coordinate = document.getElementById(X).value.split(',').map(Number);
  new mapboxgl.Marker({ color: 'green' }).setLngLat([coordinate[0], coordinate[1]]).addTo(map);
}

async function PlotRoute(start, end){

  var start = document.getElementById(start).value.split(',').map(Number);
  var end = document.getElementById(end).value.split(',').map(Number);

  const url = `https://api.mapbox.com/directions/v5/mapbox/driving/${start[0]},${start[1]};${end[0]},${end[1]}?geometries=geojson&access_token=${mapboxgl.accessToken}`;
  const response = await fetch(url);
  const json = await response.json();
  const data = json.routes[0].geometry;

  if (map.getSource('route')) {
    map.getSource('route').setData({
      type: 'Feature',
      geometry: data
    });
  } else {
    map.addSource('route', {
      type: 'geojson',
      data: {
        type: 'Feature',
        geometry: data
      }
    });

    map.addLayer({
      id: 'route',
      type: 'line',
      source: 'route',
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': '#3b9ddd', 'line-width': 6 }
    });
  }
}

//pk.eyJ1IjoiZG9taW5vc3YiLCJhIjoiY21mZjdreHg4MGM1ejJtczdobmJnNGJ4ZiJ9.vayly2KTT0aavNTXSjRT_Q is access token