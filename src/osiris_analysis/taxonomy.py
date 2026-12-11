"""Taksonomia statusów dopasowania i braku danych (wieloźródłowy eksperyment)."""

from __future__ import annotations

# Dodatnie / potwierdzone obserwacje
STATUS_POSITIVE = "positive"

# Obserwacja ważna, ale negatywna (np. brak FRP w oknie przelotu)
STATUS_VALID_OBSERVATION_NEGATIVE = "valid_observation_negative"

# Brak jakiejkolwiek obserwacji w czasie zdarzenia (źródło działało, brak passa/pomiaru)
STATUS_NO_OBSERVATION_DURING_EVENT = "no_observation_during_event"

# Pokryte chmurą / brak użytecznego sygnału z przyczyn atmosferycznych
STATUS_CLOUD_OBSCURED = "cloud_obscured"

# Źródło nie istniało lub produkt niedostępny dla daty zdarzenia (np. MTG przed startem)
STATUS_SOURCE_NOT_AVAILABLE_FOR_EVENT_DATE = "source_not_available_for_event_date"

# Sentinel-3 / inne: brak przelotu w oknie ognia
STATUS_NO_OVERPASS_DURING_FIRE = "no_overpass_during_fire"

# Czas startu nie pozwala umieścić przelotu względem pożaru
STATUS_EVENT_TIME_UNCERTAIN = "event_time_uncertain"

# Katalog widzi aktywo w poligonie, ale piksel pomiarowy jest poza ścieżką
STATUS_OVERPASS_OUTSIDE_MEASURED_SWATH = "overpass_outside_measured_swath"

# Przelot był, ale chmura albo flaga jakości blokuje ocenę FRP
STATUS_CLOUD_OR_QUALITY_OBSCURED = "cloud_or_quality_obscured"

# Ważna obserwacja w oknie pożaru i brak potwierdzonego FRP
STATUS_OBSERVABLE_NO_DETECTION = "observable_no_detection"

# Potwierdzony piksel FRP w oknie pożaru
STATUS_DETECTED = "detected"

# Dane nie pobrane lub nie przetworzone w danym etapie
STATUS_NOT_FETCHED = "not_fetched"

MISSING_DATA_STATUSES = frozenset(
    {
        STATUS_VALID_OBSERVATION_NEGATIVE,
        STATUS_NO_OBSERVATION_DURING_EVENT,
        STATUS_CLOUD_OBSCURED,
        STATUS_SOURCE_NOT_AVAILABLE_FOR_EVENT_DATE,
        STATUS_NO_OVERPASS_DURING_FIRE,
        STATUS_EVENT_TIME_UNCERTAIN,
        STATUS_OVERPASS_OUTSIDE_MEASURED_SWATH,
        STATUS_CLOUD_OR_QUALITY_OBSCURED,
        STATUS_OBSERVABLE_NO_DETECTION,
        STATUS_NOT_FETCHED,
    }
)

ALL_MATCH_STATUSES = frozenset({STATUS_POSITIVE, STATUS_DETECTED, *MISSING_DATA_STATUSES})