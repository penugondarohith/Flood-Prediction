def validate_coordinates(latitude, longitude):
    if latitude is None or longitude is None:
        return False, "Latitude and longitude are required"
    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        return False, "Latitude and longitude must be numeric"
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        return False, "Coordinates outside WGS84 bounds"
    return True, None
