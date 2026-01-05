import numpy as np

class SafetyMonitor:
    """
    Monitors instrument proximity to predefined safety zones.
    """
    def __init__(self, pupil_center, pupil_radius):
        self.zones = self._define_safety_zones(pupil_center, pupil_radius)
        self.breaches = []

    def _define_safety_zones(self, pupil_center, pupil_radius):
        """
        Defines safety zones based on pupil characteristics.
        For example, a zone around the pupil edge.
        """
        return {
            "corneal_limbus": {"center": pupil_center, "radius": pupil_radius * 1.2},
            "posterior_capsule": {"center": pupil_center, "radius": pupil_radius * 0.8}
        }

    def check_instrument_position(self, instrument_tip, timestamp):
        """
        Checks if the instrument tip has breached any safety zones.
        """
        breached_zones = []
        for zone_name, zone_params in self.zones.items():
            distance = np.linalg.norm(np.array(instrument_tip) - np.array(zone_params["center"]))
            if distance > zone_params["radius"]:
                breach_info = {
                    "timestamp": timestamp,
                    "zone": zone_name,
                    "position": instrument_tip
                }
                self.breaches.append(breach_info)
                breached_zones.append(zone_name)
        return breached_zones
