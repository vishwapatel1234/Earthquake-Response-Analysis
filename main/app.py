import streamlit as st
import spacy
import folium
from streamlit_folium import st_folium
from geopy.geocoders import Nominatim
import time

# --- Configuration ---
st.set_page_config(page_title="Earthquake AI Analyzer", page_icon="🌍", layout="wide")

# --- Load the AI Model ---
# We use st.cache_resource so it only loads once and stays fast!
@st.cache_resource
def load_model():
    return spacy.load("model_1.2j.2")

try:
    nlp = load_model()
    model_loaded = True
except Exception as e:
    st.error(f"Failed to load the AI model. Error: {e}")
    model_loaded = False

# --- Initialize Geocoder ---
geolocator = Nominatim(user_agent="earthquake_analyzer_app")

# --- UI Styling ---
st.markdown("""
    <style>
    .disaster-tag {
        background-color: #ff4b4b;
        color: white;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: bold;
        margin-right: 5px;
    }
    .gpe-tag {
        background-color: #1f77b4;
        color: white;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: bold;
        margin-right: 5px;
    }
    </style>
""", unsafe_allow_html=True)

# --- Main App ---
st.title("🌍 Earthquake Response AI Analyzer")
st.write("Analyze text, news, or tweets to automatically extract disaster events and affected geographical locations.")

st.markdown("---")

# User Input
with st.form("input_form"):
    text_input = st.text_area("Enter a disaster report or tweet to analyze:", height=100, 
                              placeholder="Example: A massive earthquake hit the Noto peninsula today causing a tsunami warning...")
    submitted = st.form_submit_button("Analyze Text", type="primary")

if submitted:
    st.session_state['text_input'] = text_input

if 'text_input' in st.session_state and st.session_state['text_input'].strip():
    if model_loaded:
        with st.spinner("Analyzing text..."):
            # 1. RUN THE EXACT SAME CORE LOGIC
            doc = nlp(st.session_state['text_input'])
            
            disasters = []
            locations = []
            
            for ent in doc.ents:
                if ent.label_ == "DISASTER":
                    disasters.append(ent.text)
                elif ent.label_ == "GPE":
                    locations.append(ent.text)
            
            # Remove duplicates while preserving order
            disasters = list(dict.fromkeys(disasters))
            locations = list(dict.fromkeys(locations))

        # --- Display Results ---
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🚨 Detected Disasters")
            if disasters:
                html_disasters = "".join([f'<span class="disaster-tag">{d}</span>' for d in disasters])
                st.markdown(html_disasters, unsafe_allow_html=True)
            else:
                st.info("No disaster keywords detected.")
                
        with col2:
            st.subheader("📍 Detected Locations")
            if locations:
                html_locations = "".join([f'<span class="gpe-tag">{loc}</span>' for loc in locations])
                st.markdown(html_locations, unsafe_allow_html=True)
            else:
                st.info("No geographical locations detected.")

        st.markdown("---")
        
        # --- Live Mapping ---
        if locations:
            st.subheader("🗺️ Live Map of Affected Areas")
            with st.spinner("Plotting locations on map..."):
                # Create a base map centered roughly around Japan as default fallback
                m = folium.Map(location=[36.2048, 138.2529], zoom_start=5)
                
                mapped_count = 0
                for loc in locations:
                    try:
                        # Geocode the location (with a tiny sleep to respect API limits)
                        time.sleep(0.5)
                        location_data = geolocator.geocode(loc)
                        if location_data:
                            folium.Marker(
                                [location_data.latitude, location_data.longitude],
                                popup=loc,
                                tooltip=loc,
                                icon=folium.Icon(color="red", icon="info-sign")
                            ).add_to(m)
                            
                            # Center the map on the first found location
                            if mapped_count == 0:
                                m.location = [location_data.latitude, location_data.longitude]
                            mapped_count += 1
                    except Exception as e:
                        pass # Silently skip geocoding errors for robustness
                
                if mapped_count > 0:
                    st_data = st_folium(m, width=800, height=400)
                else:
                    st.warning("Could not find map coordinates for the detected locations.")
    else:
        st.error("The model is not loaded. Cannot perform analysis.")

st.markdown("---")
st.caption("Powered by Custom spaCy NER Model (`model_1.2j.2`)")
