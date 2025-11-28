// Initialize the geocoder object when the API loads
let geocoder;

/**
 * The initMap function is called by the Google Maps API script when it loads.
 * It initializes the Geocoder object.
 */
function initMap() {
    // The Geocoder service does not require a map element.
    geocoder = new google.maps.Geocoder();
    console.log("Google Maps Geocoder initialized.");
}

/**
 * Converts the location text from the input field into Lat/Lng coordinates.
 */
function geocodeAddress() {
    const address = document.getElementById('locationInput').value;
    const resultsDiv = document.getElementById('results');
    resultsDiv.innerHTML = "Searching...";

    if (!geocoder) {
        resultsDiv.innerHTML = "Error: Google Maps Geocoder not initialized. Check your API key and network.";
        return;
    }

    // Geocoding request
    geocoder.geocode({ 'address': address }, function(results, status) {
        if (status === 'OK') {
            // Success: Extract the location object
            const location = results[0].geometry.location;
            
            const latitude = location.lat();
            const longitude = location.lng();

            // Display the coordinates
            resultsDiv.innerHTML = `
                **Location Found!**<br>
                **Latitude:** ${latitude}<br>
                **Longitude:** ${longitude}
            `;
            
            console.log(`Address: ${address}, Coordinates: (${latitude}, ${longitude})`);
            
        } else if (status === 'ZERO_RESULTS') {
            // No results found
            resultsDiv.innerHTML = `
                **Geocoding failed:** No results found for "${address}".
            `;
        } else {
            // Other errors (e.g., OVER_QUERY_LIMIT, REQUEST_DENIED)
            resultsDiv.innerHTML = `
                **Geocoding failed** due to status: ${status}.
                <br>Please check your API key and ensure the Geocoding API is enabled.
            `;
            console.error('Geocode was not successful for the following reason: ' + status);
        }
    });
}