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
    center: [-0.2340, 5.6145], // Accra area
    zoom: 12
  });

  // Add Mapbox GL Geocoder Search Bar
  const geocoder = new MapboxGeocoder({
    accessToken: mapboxgl.accessToken,
    mapboxgl: mapboxgl,
    placeholder: 'Search for a location',
    marker: false,
    countries: 'GH'
  });
  map.addControl(geocoder);
  geocoder.on('result', function(e) {
    // Set the first input to coords for PlotStop/PlotRoute
    document.getElementById('locationInput1').value = e.result.center.join(',');
    new mapboxgl.Marker({ color: 'green' }).setLngLat(e.result.center).addTo(map);
  });

map.on('load', () => {
  // 1️⃣ Add the data source
  map.addSource('bus-stops', {
    type: 'vector',
    url: 'mapbox://mapbox.mapbox-streets-v8'
  });

  // 2️⃣ Add the layer
  map.addLayer({
    id: 'bus-stops',
    type: 'symbol',
    source: 'bus-stops',
    'source-layer': 'transit_stop_label',
    layout: {
      'icon-image': 'bus-15',
      'icon-size': 1.2,
      'icon-allow-overlap': true,
      'text-field': ['coalesce', ['get', 'name'], ''],
      'text-offset': [0, 1.0],
      'text-size': 12
    },
    filter: ['==', ['get', 'class'], 'bus']
  });

  // 3️⃣ Query once the map is idle
  map.on('idle', () => {
    const busStops = map.queryRenderedFeatures({
      layers: ['bus-stops']
    });

    console.log('Bus stops found:', busStops.length);
  });

  // 4️⃣ Add click popup functionality
  map.on('click', 'bus-stops', (e) => {
    const feature = e.features[0];
    const name = feature.properties.name || 'Unnamed Bus Stop';
    const coords = feature.geometry.coordinates;

    new mapboxgl.Popup()
      .setLngLat(coords)
      .setHTML(`
        <strong>${name}</strong><br>
        Longitude: ${coords[0].toFixed(5)}<br>
        Latitude: ${coords[1].toFixed(5)}
      `)
      .addTo(map);
  });

  // 5️⃣ Change cursor style for better UX
  map.on('mouseenter', 'bus-stops', () => {
    map.getCanvas().style.cursor = 'pointer';
  });
  map.on('mouseleave', 'bus-stops', () => {
    map.getCanvas().style.cursor = '';
  });
});

}

async function PlotStop(X) {
  const el = document.getElementById(X);
  if (!el) { console.warn('Element not found:', X); return; }

  const coordinate = el.value.split(',').map(Number);
  if (coordinate.length < 2 || coordinate.some(isNaN)) { 
    console.warn('Invalid coordinates:', el.value); 
    return; 
  }

  new mapboxgl.Marker({ color: 'green' })
    .setLngLat([coordinate[0], coordinate[1]])
    .addTo(map);
}

async function PlotRoute(startId, endId) {
  const startEl = document.getElementById(startId);
  const endEl = document.getElementById(endId);
  if (!startEl || !endEl) { console.warn('Start or end element not found'); return; }

  const start = startEl.value.split(',').map(Number);
  const end = endEl.value.split(',').map(Number);
  if (start.some(isNaN) || end.some(isNaN)) {
    console.warn('Invalid start/end coordinates:', startEl.value, endEl.value);
    return;
  }

  const url = `https://api.mapbox.com/directions/v5/mapbox/driving/${start[0]},${start[1]};${end[0]},${end[1]}?geometries=geojson&access_token=${mapboxgl.accessToken}`;
  const response = await fetch(url);
  const json = await response.json();
  const data = json.routes?.[0]?.geometry;
  if (!data) { console.warn('No route geometry returned'); return; }

  if (map.getSource('route')) {
    map.getSource('route').setData({
      type: 'Feature',
      geometry: data
    });
  } else {
    map.addSource('route', {
      type: 'geojson',
      data: { type: 'Feature', geometry: data }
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

main();
