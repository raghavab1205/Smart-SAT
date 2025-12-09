import re
import spacy
import numpy as np
import h5py
import os
from datetime import datetime
from geopy.geocoders import Nominatim
from difflib import get_close_matches

nlp = spacy.load("en_core_web_sm")
DATA_DIR = "data/mdapi/metadata"

def list_h5_files():
    return [os.path.join(DATA_DIR, f) for f in os.listdir(DATA_DIR) if f.endswith(".h5")]

def get_h5_date(file_path):
    try:
        with h5py.File(file_path, "r") as f:
            raw = f.attrs.get("Acquisition_Date", b"")
            if isinstance(raw, bytes):
                date = raw.decode()
            else:
                date = str(raw)
        return date.upper().replace("-", "")
    except Exception:
        return None

def try_parse_date(text):
    if not text:
        return None
    text = text.strip()
    formats = [
        "%d %B %Y", "%d %b %Y", "%d-%b-%Y", "%d-%B-%Y",
        "%d/%m/%Y", "%Y-%m-%d", "%d %m %Y"
    ]
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).strftime("%d-%b-%Y")
        except:
            continue
    m = re.search(r"(\d{1,2}[-/]\w+[-/]\d{2,4})", text)
    if m:
        try:
            return datetime.strptime(m.group(1), "%d-%b-%Y").strftime("%d-%b-%Y")
        except:
            pass
    return None

def extract_entities(query):
    doc = nlp(query)
    entities = {"parameter": None, "date": None, "location": None}
    for ent in doc.ents:
        if ent.label_ in ("DATE", "TIME"):
            parsed = try_parse_date(ent.text)
            if parsed:
                entities["date"] = parsed
                break
    if entities["date"] is None:
        date_match = re.search(r"(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})", query)
        if date_match:
            parsed = try_parse_date(date_match.group(1))
            if parsed:
                entities["date"] = parsed
    loc_regex = re.search(r"\b(?:in|over|at|near|around|within|for)\s+([A-Z][A-Za-z\-\.\' ]{1,60})", query)
    if loc_regex:
        entities["location"] = loc_regex.group(1).strip().rstrip("?.!,")
    else:
        for ent in doc.ents:
            if ent.label_ in ("GPE", "LOC"):
                entities["location"] = ent.text
                break
    params = {
        "rainfall": "Precipitation", "precipitation": "Precipitation",
        "temperature": "Temperature", "temp": "Temperature",
        "humidity": "Humidity", "wind": "Wind",
    }
    for token in re.split(r"[\s,?.!;:()]+", query.lower()):
        if token in params:
            entities["parameter"] = params[token]
            break
    return entities

def classify_intent(query):
    q = query.lower()
    if "maximum" in q or "highest" in q or "max " in q or "max." in q:
        return "find_max"
    if "minimum" in q or "lowest" in q or "min " in q:
        return "find_min"
    if "average" in q or "mean" in q:
        return "find_mean"
    if "trend" in q or "over time" in q or "timeseries" in q:
        return "find_time_series"
    if "compare" in q:
        return "compare_locations"
    if "satellite" in q or "sensor" in q:
        return "satellite_info"
    if "resolution" in q or "metadata" in q:
        return "data_metadata"
    if "heatmap" in q or "map" in q or "visualize" in q:
        return "visualize"
    if "rainfall" in q or "precipitation" in q or "temp" in q:
        return "find_value_location"
    return "general_help"

def refine_intent(intent, entities):
    if intent in ["find_max", "find_min", "find_mean"] and entities.get("location"):
        return "find_value_location"
    return intent

def geocode_location(location):
    if not location:
        return None
    geolocator = Nominatim(user_agent="smartsat")
    try:
        p = geolocator.geocode(location, timeout=10)
        if p:
            return p
    except:
        pass
    known_places = ["Bengaluru", "Bangalore", "Hyderabad", "Chennai", "Mumbai", "Delhi", "Kolkata"]
    close = get_close_matches(location, known_places, n=1, cutoff=0.6)  
    if close:
        try:
            return geolocator.geocode(close[0], timeout=10)
        except:
            return None
    return None

def find_nearest_index(lat_arr, lon_arr, target_lat, target_lon):
    dist2 = (lat_arr - target_lat) ** 2 + (lon_arr - target_lon) ** 2
    flat_idx = np.nanargmin(dist2)
    return np.unravel_index(int(flat_idx), lat_arr.shape)

def select_h5_file(target_date):
    files = list_h5_files()
    norm_target = target_date.upper().replace("-", "")
    for file in files:
        filedate = get_h5_date(file)
        if filedate == norm_target:
            return file
    return None

def ask_smartSAT_multi(query, debug=False):
    entities = extract_entities(query)
    query_date = entities.get("date")
    if not query_date:
        return "❌ Please specify a date for the query."
    h5_file = select_h5_file(query_date)
    if not h5_file:
        return f"❌ No data file available for {query_date}"
    return ask_smartSAT(query, h5_file=h5_file, debug=debug)

def ask_smartSAT(query, h5_file, debug=False):
    intent = classify_intent(query)
    entities = extract_entities(query)
    intent = refine_intent(intent, entities)

    if debug:
        print("DEBUG: intent=", intent)
        print("DEBUG: entities=", entities)

    try:
        with h5py.File(h5_file, "r") as f:
            acq_date_attr = f.attrs.get("Acquisition_Date", b"").decode() or f.attrs.get("acquisition_date", b"").decode()
            sat_name = f.attrs.get("Satellite_Name", b"").decode() or f.attrs.get("satellite_name", b"").decode()
            sensor_name = f.attrs.get("Sensor_Name", b"").decode() or f.attrs.get("sensor_name", b"").decode()
            source = f.attrs.get("institute", b"").decode() or f.attrs.get("source", b"").decode()
            lat_arr = f["Latitude"][:]
            lon_arr = f["Longitude"][:]
            hem = f["HEM"][0, :, :]
    except Exception as e:
        return f"❌ Error opening HDF5 file: {e}"

    if entities.get("date"):
        req_norm = entities["date"].upper().replace("-", "")
        acq_norm = acq_date_attr.upper().replace("-", "")
        if req_norm != acq_norm:
            return (f"⚠️ Data for {entities['date']} is not available. "
                    f"Closest available dataset date: {acq_date_attr}.")

    if intent == "find_value_location" and entities.get("location"):
        loc_obj = geocode_location(entities["location"])
        if not loc_obj:
            return f"⚠️ Could not resolve location '{entities['location']}'. Try a nearby city name."
        i, j = find_nearest_index(lat_arr, lon_arr, loc_obj.latitude, loc_obj.longitude)
        try:
            val = float(hem[i, j])
            if np.isnan(val):
                return (f"⚠️ No valid precipitation value at the nearest grid point for {entities['location']} "
                        f"({loc_obj.latitude:.3f},{loc_obj.longitude:.3f}).")
            return (f"On {entities.get('date', acq_date_attr)}, "
                    f"{sat_name} ({sensor_name}) observed "
                    f"{val:.2f} mm/hr precipitation over {entities['location']} "
                    f"(nearest grid: {lat_arr[i,j]:.3f},{lon_arr[i,j]:.3f}; "
                    f"Source: {source}). "
                    f"The maximum rainfall in the dataset was {np.nanmax(hem):.2f} mm/hr.")
        except Exception as e:
            return f"❌ Error reading grid value: {e}"

    if intent == "find_max":
        try:
            max_val = float(np.nanmax(hem))
            return f"🌧️ Maximum precipitation recorded (dataset {acq_date_attr}): {max_val:.2f} mm/hr (Satellite: {sat_name})."
        except Exception as e:
            return f"❌ Error computing max: {e}"

    if intent == "find_min":
        try:
            min_val = float(np.nanmin(hem))
            return f"🌤️ Minimum precipitation recorded (dataset {acq_date_attr}): {min_val:.2f} mm/hr (Satellite: {sat_name})."
        except Exception as e:
            return f"❌ Error computing min: {e}"

    if intent == "find_mean":
        try:
            mean_val = float(np.nanmean(hem))
            return f"📊 Average precipitation (dataset {acq_date_attr}): {mean_val:.2f} mm/hr (Satellite: {sat_name})."
        except Exception as e:
            return f"❌ Error computing mean: {e}"

    if intent == "satellite_info":
        return f"🛰️ Satellite: {sat_name}; Sensor: {sensor_name}; Acquisition: {acq_date_attr}; Processed by: {source}."

    if intent == "data_metadata":
        return f"ℹ️ Metadata — Satellite: {sat_name}; Sensor: {sensor_name}; Acquisition Date: {acq_date_attr}; Source: {source}."

    if intent == "visualize":
        return "📊 Visualization endpoint available — call the visualization function to generate heatmap."

    return f"⚠️ I couldn't produce a direct answer. Parsed intent={intent}, entities={entities}. Try rephrasing or use debug=True to inspect."