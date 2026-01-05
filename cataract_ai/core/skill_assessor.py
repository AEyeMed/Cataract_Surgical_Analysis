import numpy as np

class SkillAssessor:
    """
    Calculates surgical skill metrics based on instrument tracking data.
    """
    def __init__(self):
        self.metrics = {
            "path_length": 0,
            "average_speed": 0,
            "average_jerk": 0,
            "motion_smoothness": 0,
            "efficiency": 0
        }

    def update(self, instrument_tracker):
        """
        Updates the skill assessment metrics.
        """
        if not instrument_tracker.positions:
            return

        self.metrics["path_length"] = instrument_tracker.path_length
        
        if instrument_tracker.speeds:
            self.metrics["average_speed"] = np.mean(instrument_tracker.speeds)
        
        if instrument_tracker.jerks:
            self.metrics["average_jerk"] = np.mean(np.abs(instrument_tracker.jerks))
            # Motion smoothness is inversely related to jerk
            self.metrics["motion_smoothness"] = 1 / (1 + self.metrics["average_jerk"]) if self.metrics["average_jerk"] > 0 else 1

        # Efficiency could be path length / time, but we'll use a placeholder for now
        total_time = instrument_tracker.positions[-1][1] - instrument_tracker.positions[0][1]
        if total_time > 0:
            self.metrics["efficiency"] = self.metrics["path_length"] / total_time

    def get_metrics(self):
        """
        Returns the calculated skill metrics.
        """
        return self.metrics
