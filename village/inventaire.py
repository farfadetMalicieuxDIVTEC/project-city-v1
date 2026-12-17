"""Inventaire d'un villageois, avec des denrées qui périssent."""

from collections import Counter

from .donnees import OBJETS, TICKS_PAR_JOUR


class Inventaire:
    """Liste de lots : [objet, quantité, tick de péremption (None = jamais)]."""

    def __init__(self):
        self.lots: list[list] = []

    def quantite(self, objet: str) -> int:
        return sum(lot[1] for lot in self.lots if lot[0] == objet)

    def ajouter(self, objet: str, n: int, tick: int) -> None:
        if n <= 0:
            return
        duree = OBJETS[objet]["conservation"]
        peremption = tick + duree * TICKS_PAR_JOUR if duree is not None else None
        for lot in self.lots:
            if lot[0] == objet and lot[2] == peremption:
                lot[1] += n
                return
        self.lots.append([objet, n, peremption])

    def retirer(self, objet: str, n: int) -> bool:
        """Retire n objets, les plus proches de la péremption d'abord. Rien si pas assez."""
        if n <= 0:
            return True
        if self.quantite(objet) < n:
            return False
        lots = sorted((lot for lot in self.lots if lot[0] == objet),
                      key=lambda lot: float("inf") if lot[2] is None else lot[2])
        reste = n
        for lot in lots:
            pris = min(reste, lot[1])
            lot[1] -= pris
            reste -= pris
            if reste == 0:
                break
        self.lots = [lot for lot in self.lots if lot[1] > 0]
        return True

    def perimer(self, tick: int) -> Counter:
        """Jette ce qui a pourri. Renvoie ce qui a été jeté."""
        jete = Counter()
        gardes = []
        for lot in self.lots:
            if lot[2] is not None and lot[2] <= tick:
                jete[lot[0]] += lot[1]
            else:
                gardes.append(lot)
        self.lots = gardes
        return jete

    def resume(self) -> dict:
        total = Counter()
        for objet, n, _ in self.lots:
            total[objet] += n
        return dict(sorted(total.items()))
