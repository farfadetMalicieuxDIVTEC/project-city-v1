"""Le temps du village : ticks, heures, jours et saisons."""

from dataclasses import dataclass

from .donnees import (HEURE_COUCHER, HEURE_LEVER, JOURS_PAR_SAISON, MINUTES_PAR_TICK,
                      SAISONS, TICKS_PAR_HEURE, TICKS_PAR_JOUR)


@dataclass
class Temps:
    """Un tick vaut 10 minutes. Le tick 0 est minuit du premier jour."""

    tick: int = 0
    saison_depart: int = 0  # indice dans SAISONS de la saison du premier jour

    @property
    def jour(self) -> int:
        """Numéro du jour, à partir de 1."""
        return self.tick // TICKS_PAR_JOUR + 1

    @property
    def minute_du_jour(self) -> int:
        return (self.tick % TICKS_PAR_JOUR) * MINUTES_PAR_TICK

    @property
    def heure(self) -> int:
        return self.minute_du_jour // 60

    @property
    def horloge(self) -> str:
        return f"{self.heure:02d}:{self.minute_du_jour % 60:02d}"

    @property
    def indice_saison(self) -> int:
        return ((self.jour - 1) // JOURS_PAR_SAISON + self.saison_depart) % len(SAISONS)

    @property
    def saison(self) -> str:
        return SAISONS[self.indice_saison]

    @property
    def est_nuit(self) -> bool:
        return self.heure >= HEURE_COUCHER or self.heure < HEURE_LEVER

    @property
    def debut_de_jour(self) -> bool:
        return self.tick % TICKS_PAR_JOUR == 0

    def avancer(self) -> None:
        self.tick += 1

    @staticmethod
    def a_heure(jour: int, heure: int, saison_depart: int = 0) -> "Temps":
        return Temps((jour - 1) * TICKS_PAR_JOUR + heure * TICKS_PAR_HEURE, saison_depart)
