"""Twenty-city working set for the road-transport upgrade.

Populations are the city figures stated in the Pakistan Bureau of Statistics
National Census Report 2023 (million-plus cities). The other ten cities are in
the agreed working set; the report names them among large cities but does not
give a single city population in the text used here, so population is left blank.
"""

from pathlib import Path

ROAD_DIR = Path(__file__).resolve().parent.parent / "datasets" / "Road Transportation" / "DATA"

POPULATION_SOURCE = (
    "Pakistan Bureau of Statistics, National Census Report 2023, section 3.4. "
    "Figures are the city populations stated for the ten million-plus cities "
    "(Karachi 18.87 million through Islamabad 1.11 million)."
)

# road_name None means the Climate TRACE urban-area list has no match.
CITIES_20 = [
    {"city": "Karachi", "lat": 24.8607, "lon": 67.0011, "province": "Sindh", "population_2023": 18870000, "road_name": "Karachi Urban Area"},
    {"city": "Lahore", "lat": 31.5204, "lon": 74.3587, "province": "Punjab", "population_2023": 13000000, "road_name": "Lahore Urban Area"},
    {"city": "Faisalabad", "lat": 31.4504, "lon": 73.1350, "province": "Punjab", "population_2023": 3690000, "road_name": "Faisalabad Urban Area"},
    {"city": "Rawalpindi", "lat": 33.5651, "lon": 73.0169, "province": "Punjab", "population_2023": 3360000, "road_name": "Rawalpindi [Islamabad] Urban Area"},
    {"city": "Gujranwala", "lat": 32.1877, "lon": 74.1945, "province": "Punjab", "population_2023": 2670000, "road_name": "Gujranwala Urban Area"},
    {"city": "Peshawar", "lat": 34.0151, "lon": 71.5249, "province": "Khyber Pakhtunkhwa", "population_2023": 1910000, "road_name": "Peshawar Urban Area"},
    {"city": "Multan", "lat": 30.1575, "lon": 71.5249, "province": "Punjab", "population_2023": 2220000, "road_name": "Multan Urban Area"},
    {"city": "Hyderabad", "lat": 25.3960, "lon": 68.3578, "province": "Sindh", "population_2023": 1920000, "road_name": "Hyderabad Urban Area"},
    {"city": "Islamabad", "lat": 33.6844, "lon": 73.0479, "province": "Islamabad Capital Territory", "population_2023": 1110000, "road_name": "Rawalpindi [Islamabad] Urban Area"},
    {"city": "Quetta", "lat": 30.1798, "lon": 66.9750, "province": "Balochistan", "population_2023": 1570000, "road_name": "Quetta Urban Area"},
    {"city": "Bahawalpur", "lat": 29.3956, "lon": 71.6836, "province": "Punjab", "population_2023": None, "road_name": "Bahawalpur Urban Area"},
    {"city": "Sargodha", "lat": 32.0836, "lon": 72.6711, "province": "Punjab", "population_2023": None, "road_name": "Sargodha Urban Area"},
    {"city": "Sialkot", "lat": 32.4945, "lon": 74.5229, "province": "Punjab", "population_2023": None, "road_name": "Sialkot Urban Area"},
    {"city": "Larkana", "lat": 27.5570, "lon": 68.2028, "province": "Sindh", "population_2023": None, "road_name": "Larkana Urban Area"},
    {"city": "Sheikhupura", "lat": 31.7167, "lon": 73.9850, "province": "Punjab", "population_2023": None, "road_name": None},
    {"city": "Rahim Yar Khan", "lat": 28.4212, "lon": 70.2989, "province": "Punjab", "population_2023": None, "road_name": "Rahimyar Khan Urban Area"},
    {"city": "Jhang", "lat": 31.2681, "lon": 72.3181, "province": "Punjab", "population_2023": None, "road_name": "Jhang Urban Area"},
    {"city": "Dera Ghazi Khan", "lat": 30.0561, "lon": 70.6348, "province": "Punjab", "population_2023": None, "road_name": "Dera Ghazi Khan Urban Area"},
    {"city": "Gujrat", "lat": 32.5742, "lon": 74.0754, "province": "Punjab", "population_2023": None, "road_name": "Gujrat Urban Area"},
    {"city": "Kasur", "lat": 31.1179, "lon": 74.4502, "province": "Punjab", "population_2023": None, "road_name": "Kasur Urban Area"},
]

SHARED_ROAD = "Rawalpindi [Islamabad] Urban Area"
