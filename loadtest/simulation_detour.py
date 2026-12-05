"""Effet du détour par le dépôt de matériel sur le nombre d'agents nécessaires (rapport final, § 8.1).

Quand une mission demande un fauteuil ou de l'oxygène, l'agent passe d'abord au dépôt. Ce détour n'entre
ni dans le choix de l'agent ni dans la simulation de base (analyse_file_attente.py). Ce script reprend
cette simulation sans modifier son fichier : pour une part des missions, l'heure de prise en charge
devient agent -> dépôt le plus commode -> patient. Comme dans l'application, le choix de l'agent ne
change pas.

    python simulation_detour.py              # une mission sur quatre avec détour (environ 1 min)
    python simulation_detour.py --part 0.5   # une mission sur deux
"""
import argparse
import inspect
import textwrap

import analyse_file_attente as A
import hypotheses as H

DEPOTS = (10, 20)    # Dépôt matériel RDC et Étage 1 (backend/data/graphe_hopital.json)


def construire_simulation():
    """Copie de A.simuler où la prise en charge passe par un dépôt pour une part des missions.
    Le détour est tiré avec un générateur à part, pour ne pas changer le reste du hasard."""
    source = textwrap.dedent(inspect.getsource(A.simuler))
    source = source.replace("def simuler(", "def simuler_detour(part_detour, ", 1)
    source = source.replace("    alea = random.Random(graine)\n",
                            "    alea = random.Random(graine)\n"
                            "    alea_detour, detours = random.Random(graine + 7919), {}\n", 1)
    ancien = "                prise = t + DISTANCES[agent.lieu][source]\n"
    if source.count(ancien) != 1:
        raise RuntimeError("analyse_file_attente.simuler a changé : ligne de prise en charge introuvable")
    source = source.replace(ancien,
        "                if cle[2] not in detours:\n"
        "                    detours[cle[2]] = alea_detour.random() < part_detour\n"
        "                if detours[cle[2]]:\n"
        "                    prise = t + min(DISTANCES[agent.lieu][d] + DISTANCES[d][source] for d in DEPOTS)\n"
        "                else:\n"
        "                    prise = t + DISTANCES[agent.lieu][source]\n", 1)
    espace = vars(A)
    espace["DEPOTS"] = DEPOTS
    exec(source, espace)
    return espace["simuler_detour"]


def agents_necessaires(simuler_detour, debit: float, part: float) -> int | None:
    """Plus petit nombre d'agents qui tient 95 % des HAUTE, MOYENNE et BASSE dans leur délai"""
    for c in range(2, 13):
        if A.respecte_objectif(A.resumer(simuler_detour(part, debit, c, 2000, graine=c)["attentes"])):
            return c
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", type=float, default=0.25, help="part des missions avec détour (0 à 1)")
    args = parser.parse_args()

    simuler_detour = construire_simulation()
    print(f"Agents nécessaires (3 transports par séjour), sans détour et avec {args.part:.0%} de missions "
          "passant par le dépôt :\n")
    print("| Période | Demandes/h | Sans détour | Avec détour |")
    print("|---|---|---|---|")
    for periode, nom in (("journee", "Journée"), ("pic", "Pic"), ("nuit", "Nuit")):
        debit = H.demandes_par_heure(periode, 3)
        sans = agents_necessaires(simuler_detour, debit, 0.0)
        avec = agents_necessaires(simuler_detour, debit, args.part)
        print(f"| {nom} | {debit:.1f} | {sans} | {avec} |")


if __name__ == "__main__":
    main()
