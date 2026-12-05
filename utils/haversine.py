"""
haversine.py
-------------
This module calculates the real-world distance (in kilometers) between
two GPS points (latitude/longitude) using the Haversine Formula.

The Haversine Formula accounts for the curvature of the Earth, so it is
much more accurate than a simple straight-line (Pythagoras) distance
calculation for real-world map coordinates.
"""

from math import radians, sin, cos, sqrt, atan2

# Average radius of the Earth in kilometers
EARTH_RADIUS_KM = 6371


def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great-circle distance between two points on Earth.

    Parameters:
        lat1, lon1 : latitude & longitude of the first point (in degrees)
        lat2, lon2 : latitude & longitude of the second point (in degrees)

    Returns:
        distance in kilometers (float)
    """

    # Step 1: Convert all degrees to radians (math functions need radians)
    lat1_rad = radians(lat1)
    lon1_rad = radians(lon1)
    lat2_rad = radians(lat2)
    lon2_rad = radians(lon2)

    # Step 2: Find the difference between the two points
    delta_lat = lat2_rad - lat1_rad
    delta_lon = lon2_rad - lon1_rad

    # Step 3: Apply the Haversine formula
    a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    # Step 4: Multiply by Earth's radius to get the distance in km
    distance_km = EARTH_RADIUS_KM * c

    return distance_km
