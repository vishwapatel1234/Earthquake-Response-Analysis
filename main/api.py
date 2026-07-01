from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import spacy
from geopy.geocoders import Nominatim
import time
import httpx
from datetime import datetime

app = FastAPI(title="Earthquake Response AI API")

# Enable CORS for the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load the model globally
try:
    print("Loading NER model...")
    nlp = spacy.load("model_1.2j.2")
    geolocator = Nominatim(user_agent="earthquake_response_ai")
    model_loaded = True
    print("Model loaded successfully!")
except Exception as e:
    print(f"Error loading model: {e}")
    model_loaded = False

class AnalyzeRequest(BaseModel):
    text: str

@app.post("/analyze")
async def analyze_text(req: AnalyzeRequest):
    if not model_loaded:
        raise HTTPException(status_code=500, detail="AI Model is not loaded.")
        
    doc = nlp(req.text)
    
    disasters = []
    locations = []
    
    for ent in doc.ents:
        if ent.label_ == "DISASTER":
            disasters.append(ent.text)
        elif ent.label_ == "GPE":
            locations.append(ent.text)
            
    # Remove duplicates
    disasters = list(dict.fromkeys(disasters))
    locations = list(dict.fromkeys(locations))
    
    # Geocode locations
    map_points = []
    for loc in locations:
        try:
            time.sleep(0.5) # respectful delay
            location_data = geolocator.geocode(loc)
            if location_data:
                map_points.append({
                    "name": loc,
                    "lat": location_data.latitude,
                    "lng": location_data.longitude
                })
        except Exception:
            pass
            
    return {
        "disasters": disasters,
        "locations": locations,
        "map_points": map_points
    }

@app.get("/live-usgs")
async def get_live_usgs():
    """Fetches real-time M2.5+ earthquake data from USGS for the last hour."""
    url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_hour.geojson"
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10.0)
            if response.status_code != 200:
                return {"error": "Failed to fetch from USGS"}
            
            data = response.json()
            features = data.get("features", [])
            
            results = []
            for feature in features:
                props = feature.get("properties", {})
                geom = feature.get("geometry", {})
                coords = geom.get("coordinates", [])
                
                if len(coords) >= 2:
                    results.append({
                        "id": feature.get("id"),
                        "mag": props.get("mag"),
                        "place": props.get("place"),
                        "time": datetime.fromtimestamp(props.get("time")/1000).strftime('%Y-%m-%d %H:%M:%S'),
                        "lat": coords[1],
                        "lng": coords[0],
                        "url": props.get("url")
                    })
            return {"count": len(results), "events": results}
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
