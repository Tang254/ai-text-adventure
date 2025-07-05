from typing import Optional
from backend.utils.random_utils import load_json

class Event():
    def __init__(self, event_id: str, description: str, triggered: bool = False):
        self.event_id = event_id
        self.description = description
        self.triggered = triggered

    def trigger(self) -> Optional[str]:
        if not self.triggered:
            self.triggered = True
            return self.description
        else: return None

    @staticmethod
    def load_from_dict( data_path: str) -> 'Event':
        """
        Load an Event from a dictionary.
        """
        data = load_json(data_path)
        
        return [Event(
            event_id=event.get('event_id', ''),
            description=event.get('description', ''),
            triggered=event.get('triggered', False)
        ) for event in data.get('events', [])]