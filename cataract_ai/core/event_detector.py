import numpy as np
from enum import Enum, auto

class SurgicalPhase(Enum):
    """Enumeration for surgical phases."""
    START = auto()
    OVD_INJECTION = auto()
    CAPSULORHEXIS = auto()
    PHACOEMULSIFICATION = auto()
    IRRIGATION_ASPIRATION = auto()
    LENS_IMPLANTATION = auto()
    END = auto()

class EventDetector:
    """
    Detects key surgical events and phases based on instrument tracking and other data.
    """
    def __init__(self, speed_threshold=10, stillness_threshold=1):
        self.events = []
        self.current_phase = SurgicalPhase.START
        self.phase_start_time = 0
        self.instrument_in_eye = False
        self.last_instrument_pos = None
        self.speed_threshold = speed_threshold
        self.stillness_threshold = stillness_threshold
        self.still_time = 0

    def detect_events(self, instrument_tracker, pupil_center, pupil_radius, timestamp):
        detected_events = []
        
        instrument_present = bool(instrument_tracker.positions)
        current_speed = instrument_tracker.speeds[-1] if instrument_tracker.speeds else 0
        
        if instrument_present:
            tip_pos = instrument_tracker.positions[-1][0]
            distance_to_center = np.linalg.norm(np.array(tip_pos) - np.array(pupil_center))
            
            is_inside = distance_to_center < pupil_radius * 1.5
            
            if is_inside and not self.instrument_in_eye:
                detected_events.append("Instrument entered eye")
                self.instrument_in_eye = True
                self.phase_start_time = timestamp
            elif not is_inside and self.instrument_in_eye:
                detected_events.append("Instrument exited eye")
                self.instrument_in_eye = False
        
        elif self.instrument_in_eye:
            detected_events.append("Instrument exited eye")
            self.instrument_in_eye = False

        self._update_surgical_phase(current_speed, timestamp, detected_events)

        self.events.extend(detected_events)
        return detected_events

    def _update_surgical_phase(self, current_speed, timestamp, detected_events):
        phase_duration = timestamp - self.phase_start_time

        if self.current_phase == SurgicalPhase.START and self.instrument_in_eye:
            self._transition_to(SurgicalPhase.OVD_INJECTION, timestamp, detected_events)

        elif self.current_phase == SurgicalPhase.OVD_INJECTION:
            if phase_duration > 2 and current_speed < self.stillness_threshold:
                self.still_time += 1
            if self.still_time > 5: # 5 frames of stillness
                self._transition_to(SurgicalPhase.CAPSULORHEXIS, timestamp, detected_events)

        elif self.current_phase == SurgicalPhase.CAPSULORHEXIS:
            if phase_duration > 10 and not self.instrument_in_eye:
                self._transition_to(SurgicalPhase.PHACOEMULSIFICATION, timestamp, detected_events)

        elif self.current_phase == SurgicalPhase.PHACOEMULSIFICATION:
            if phase_duration > 20 and current_speed > self.speed_threshold:
                self._transition_to(SurgicalPhase.IRRIGATION_ASPIRATION, timestamp, detected_events)

        elif self.current_phase == SurgicalPhase.IRRIGATION_ASPIRATION:
            if phase_duration > 15 and not self.instrument_in_eye:
                self._transition_to(SurgicalPhase.LENS_IMPLANTATION, timestamp, detected_events)

        elif self.current_phase == SurgicalPhase.LENS_IMPLANTATION:
            if phase_duration > 10 and self.instrument_in_eye and current_speed < self.stillness_threshold:
                self._transition_to(SurgicalPhase.END, timestamp, detected_events)

    def _transition_to(self, new_phase, timestamp, detected_events):
        self.current_phase = new_phase
        detected_events.append(f"Phase changed: {new_phase.name}")
        self.phase_start_time = timestamp
        self.still_time = 0
