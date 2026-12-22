"""
Moteur d'exécution (Runtime) pour le langage Gran.
Fournit le support des Streams (style Java), des Événements et des Entités.
"""
from typing import Callable, Any, List

class GranList(list):
    """
    Liste étendue pour Gran fournissant des opérations de Stream chaînables façon Java.
    """
    def filter(self, predicate: Callable[[Any], bool]) -> 'GranList':
        return GranList([x for x in self if predicate(x)])

    def map(self, transform: Callable[[Any], Any]) -> 'GranList':
        return GranList([transform(x) for x in self])

    def forEach(self, action: Callable[[Any], None]) -> 'GranList':
        for x in self:
            action(x)
        return self

    def reduce(self, reducer: Callable[[Any, Any], Any], initial: Any) -> Any:
        acc = initial
        for x in self:
            acc = reducer(acc, x)
        return acc

    def find(self, predicate: Callable[[Any], bool]) -> Any:
        for x in self:
            if predicate(x):
                return x
        return None

    def count(self) -> int:
        return len(self)

    def to_string(self) -> str:
        return f"[{', '.join(repr(x) for x in self)}]"

class EventBus:
    """
    Bus d'événements central pour la communication réactive entre entités Gran.
    """
    def __init__(self):
        self._listeners = {}

    def on(self, entity_type: str, event_name: str, callback: Callable):
        key = (entity_type, event_name)
        if key not in self._listeners:
            self._listeners[key] = []
        self._listeners[key].append(callback)

    def emit(self, instance: Any, event_name: str, *args, **kwargs):
        cls_name = instance.__class__.__name__
        key = (cls_name, event_name)
        if key in self._listeners:
            for cb in self._listeners[key]:
                cb(instance, *args, **kwargs)

GLOBAL_BUS = EventBus()

class GranEntity:
    """
    Classe de base pour toutes les entités définies en Gran.
    """
    def emit(self, event_name: str, *args, **kwargs):
        GLOBAL_BUS.emit(self, event_name, *args, **kwargs)

    def __repr__(self):
        fields = ", ".join(f"{k}={v!r}" for k, v in self.__dict__.items() if not k.startswith('_'))
        return f"{self.__class__.__name__}({fields})"
