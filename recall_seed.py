"""
Script de données réelles pour la liste de rappel — Ville de Gaspé.
Lance : python recall_seed.py

Insère les 69 employés réels, 19 types de listes, toutes les appartenances,
7 contremaîtres et l'horaire de garde de juin 2026.
"""

from recall.models import init_db, get_db


# ---------------------------------------------------------------------------
# Données employés : (last_name, first_name, phone1, phone2, hire_date, hire_seq,
#                     statut, restriction, last_recall_date)
# ---------------------------------------------------------------------------
EMPLOYEES = [
    # id=1
    ("Roberts", "Barry", "418-355-5118", "418-368-5355", "1972-04-01", 1, "annuel", None, "2026-05-29"),
    # id=2
    ("Samuel", "René", "418-269-7187", "418-355-9386", "1982-10-01", 1, "annuel", None, "2026-05-29"),
    # id=3
    ("Cloutier", "Gino", "418-360-4115", None, "1989-06-07", 1, "annuel", None, "2026-05-29"),
    # id=4
    ("Côté", "Jacques", "418-355-4434", "418-269-5781", "1993-09-13", 1, "annuel", None, "2026-04-06"),
    # id=5
    ("Aspirault", "Martin", "418-360-7805", None, "2001-03-19", 1, "annuel", None, "2026-03-24"),
    # id=6
    ("Smith", "Jean", "581-887-0491", None, "2001-08-13", 1, "annuel", "arret_travail", None),
    # id=7
    ("Bouchard", "Martin", "418-361-5564", None, "2001-08-13", 2, "annuel", None, "2026-05-29"),
    # id=8
    ("Sinnett", "Ryan", "581-887-1020", None, "2006-07-31", 1, "annuel", None, "2026-05-25"),
    # id=9
    ("Mathurin", "Gilles", "418-269-7777", None, "2006-09-18", 1, "annuel", None, "2026-05-29"),
    # id=10
    ("Blouin", "Stéphane", "418-361-2084", None, "2006-09-18", 2, "annuel", None, "2026-05-29"),
    # id=11
    ("Fortin", "Pierre-Luc", "418-360-6511", None, "2006-10-02", 1, "annuel", None, "2026-05-18"),
    # id=12
    ("Dubé", "Marc", "418-360-3290", None, "2008-09-11", 1, "annuel", None, "2026-04-23"),
    # id=13
    ("Ouellet", "Jean-Martin", "418-360-4979", None, "2010-01-11", 1, "annuel", None, "2026-05-29"),
    # id=14
    ("Curadeau", "Sylvain", "418-360-5598", None, "2010-04-19", 1, "annuel", None, "2026-05-29"),
    # id=15
    ("Noël", "Jean-Christophe", "418-360-3671", None, "2011-03-30", 1, "annuel", None, "2026-05-30"),
    # id=16
    ("Cotton", "Yvan", "418-520-4368", None, "2011-07-18", 1, "été", None, "2026-05-29"),
    # id=17
    ("Girard", "Gaétan", "418-361-5911", None, "2012-04-30", 1, "annuel", None, "2026-05-29"),
    # id=18
    ("Gagné", "Perry", "418-360-3993", None, "2012-10-23", 1, "annuel", None, "2026-06-03"),
    # id=19
    ("Jones", "Robert", "418-368-2646", None, "2013-08-12", 1, "annuel", None, "2026-05-29"),
    # id=20
    ("Huet", "Pascal", "418-361-2561", None, "2013-10-02", 1, "annuel", None, "2026-05-18"),
    # id=21
    ("Athot", "Yvan", "418-360-3860", "418-269-3001", "2014-09-22", 2, "annuel", None, "2026-05-29"),
    # id=22
    ("Lemieux", "Shawn", "418-360-3040", None, "2015-06-16", 1, "annuel", None, "2026-05-29"),
    # id=23
    ("Berkioun", "Mustapha", "514-229-7368", None, "2015-08-03", 1, "annuel", None, "2026-05-30"),
    # id=24
    ("Jalbert", "Guillaume", "418-360-6005", None, "2015-09-09", 1, "annuel", None, "2026-06-05"),
    # id=25
    ("Dufresne", "Dominique", "418-360-6995", "418-269-3066", "2016-07-11", 1, "été", None, "2026-05-29"),
    # id=26
    ("Curadeau", "Martin", "514-622-4640", None, "2017-06-05", 1, "été", None, "2026-05-29"),
    # id=27
    ("Caouette", "Kevin", "418-361-5882", None, "2017-10-16", 1, "annuel", None, "2026-05-29"),
    # id=28
    ("Savage", "Abel", "418-368-7494", None, "2017-11-06", 1, "été", None, "2026-05-29"),
    # id=29
    ("Normand", "Maxime", "418-355-8504", None, "2018-02-19", 1, "annuel", None, "2025-12-24"),
    # id=30
    ("Mercier-Dubé", "Danny", "418-360-4873", None, "2018-05-22", 1, "annuel", None, "2026-05-29"),
    # id=31
    ("Guillemette", "Steve", "418-360-6307", None, "2018-08-20", 1, "remplaçant", None, "2026-06-05"),
    # id=32
    ("Cloutier", "Bruno", "581-887-1677", None, "2019-04-28", 1, "annuel", None, "2026-05-29"),
    # id=33
    ("Goyer-Ouimette", "Vincent", "418-368-7730", None, "2019-06-18", 1, "annuel", None, "2026-05-29"),
    # id=34
    ("Bouffard", "Bertrand", "418-782-6456", None, "2020-02-18", 1, "annuel", None, "2026-05-29"),
    # id=35
    ("Allain", "Reynald", "418-355-6656", None, "2020-02-19", 1, "été", None, "2026-05-29"),
    # id=36
    ("Blais Méthot", "Christopher", "418-361-5030", None, "2020-04-06", 1, "annuel", None, "2026-03-25"),
    # id=37
    ("Giasson", "Rodrigue", "581-887-3105", "418-269-3505", "2020-05-04", 1, "été", None, "2026-05-29"),
    # id=38
    ("Dorion", "Georges", "581-887-5122", None, "2020-09-21", 1, "remplaçant", None, "2026-06-02"),
    # id=39
    ("Michaud", "Éric", "450-667-4450", None, "2020-11-25", 1, "annuel", "arret_travail", None),
    # id=40
    ("Rehel", "Jeremy", "418-360-3340", None, "2021-05-18", 1, "annuel", None, "2026-06-08"),
    # id=41
    ("Bernier", "Michel", "581-887-9829", None, "2021-09-27", 1, "annuel", None, "2026-06-06"),
    # id=42
    ("Kenny", "Léo", "418-361-5749", None, "2021-12-28", 1, "annuel", None, "2026-04-06"),
    # id=43
    ("English-Lemieux", "Martin", "418-355-6004", None, "2022-07-04", 1, "été", None, "2026-05-29"),
    # id=44
    ("Fournier", "Marc", "418-360-4310", None, "2022-12-20", 1, "annuel", None, "2026-05-29"),
    # id=45
    ("Cassivi", "Stéphane", "418-355-8662", None, "2023-05-02", 1, "annuel", None, "2026-04-06"),
    # id=46
    ("Vibert", "Mike", "418-355-8774", None, "2023-05-17", 1, "annuel", None, "2026-05-29"),
    # id=47
    ("Matte", "Stéphane", "226-755-1712", None, "2023-11-20", 1, "annuel", None, "2026-05-29"),
    # id=48
    ("Ghazouani", "Firas", "418-355-4578", None, "2024-01-08", 1, "annuel", None, "2026-03-24"),
    # id=49
    ("Vionnet", "Allan", "418-355-4227", None, "2024-02-19", 1, "annuel", "autre_emploi", None),
    # id=50
    ("Lavoie", "Zachary", "418-355-8926", None, "2024-07-09", 1, "remplaçant", None, "2026-05-29"),
    # id=51
    ("Pisu", "Stéphane", "514-622-7460", None, "2024-08-09", 1, "été", None, "2026-06-02"),
    # id=52
    ("Rehel", "Brendan", "418-355-5136", "581-887-8380", "2025-01-31", 1, "annuel", None, "2026-05-29"),
    # id=53
    ("Fortin", "Mathieu-Antony", "418-368-9540", None, "2025-02-04", 1, "annuel", None, "2026-05-29"),
    # id=54
    ("Syvret", "Lee", "581-887-1099", None, "2025-04-21", 1, "été", None, "2026-05-29"),
    # id=55
    ("Bouchard", "Alain", "581-887-7475", "418-269-5330", "2025-05-26", 1, "été", None, "2026-05-29"),
    # id=56
    ("Couillard", "Patrice", "514-867-6876", None, "2025-06-02", 1, "été", None, "2026-05-29"),
    # id=57
    ("Rooney", "Brent", "418-360-5629", None, "2025-10-23", 1, "annuel", None, "2026-05-29"),
    # id=58
    ("Gagné-Joannette", "Matthieu", "581-887-2169", "581-887-0233", "2026-01-05", 1, "annuel", None, "2026-05-02"),
    # id=59
    ("Samson", "Ghislain", "418-360-4491", "418-360-3710", "2026-03-11", 1, "annuel", None, "2026-06-08"),
    # id=60
    ("Poiré", "Audrey", "438-543-1775", None, "2026-03-12", 1, "annuel", None, "2026-06-08"),
    # id=61
    ("Mathurin", "Alexis", "418-360-6932", "418-368-5666", "2026-04-27", 1, "été", None, "2026-05-30"),
    # id=62
    ("Dubé", "Raoul", "418-368-9614", None, None, 1, "temporaire", None, None),
    # id=63
    ("Lavoie", "Denis", "418-361-5063", "418-368-3914", None, 1, "temporaire", None, None),
    # id=64
    ("Lejeune", "Paul", "418-783-2256", "418-645-2353", None, 1, "temporaire", None, None),
    # id=65
    ("Adams", "Chris", "418-361-4131", None, None, 1, "temporaire", None, "2026-05-29"),
    # id=66
    ("Bernard-Boulay", "Maxime", "418-355-4103", None, None, 1, "temporaire", None, "2026-06-05"),
    # id=67
    ("O'Connor", "Denis", "418-360-6452", None, None, 1, "temporaire", None, "2026-05-29"),
    # id=68
    ("Ste-Croix", "Martine", "418-360-7771", None, None, 1, "temporaire", None, "2026-05-29"),
    # id=69
    ("Mathar", "Ossyane", "367-522-2084", None, None, 1, "temporaire", None, "2026-06-08"),
]

# ---------------------------------------------------------------------------
# OT list types: (code, name, description)
# ---------------------------------------------------------------------------
OT_LIST_TYPES = [
    (1,  "Journalier",                                  "Travaux généraux journaliers"),
    (2,  "Charpentier-menuisier",                       "Travaux de charpenterie et menuiserie"),
    (3,  "Électricien",                                 "Travaux électriques"),
    (4,  "Atelier mécanique",                           "Mécanique — garage municipal et aéroport"),
    (5,  "Technicien eaux",                             "Technicien en mécanique et traitement des eaux"),
    (6,  "Opérateur",                                   "Opérateur de machinerie lourde"),
    (7,  "Niveleuse",                                   "Opérateur de niveleuse"),
    (8,  "Souffleur",                                   "Opérateur de souffleur"),
    (9,  "Opérateur aqueduc/égout",                     "Opérateur de réseaux d'aqueduc et d'égout"),
    (10, "Chauffeur camion",                             "Chauffeur de camion"),
    (11, "Trackless",                                   "Opérateur de trackless"),
    (12, "LET",                                         "Lieu d'enfouissement technique"),
    (13, "Arénas",                                      "Personnel des arénas"),
    (14, "Aéroport",                                    "Opérateur aéroport"),
    (15, "Commis-magasinier",                           "Commis-magasinier"),
    (16, "Écocentre",                                   "Personnel de l'écocentre"),
    (17, "SOPFIM aéroport",                             "SOPFIM aéroport"),
    (18, "Avitaillement aéroport",                      "Avitaillement aéroport"),
    (19, "Soutien informatique",                        "Soutien informatique"),
]

# ---------------------------------------------------------------------------
# OT list members: (list_code, employee_id, home_sector, recours_level, sub_role)
# ---------------------------------------------------------------------------
OT_LIST_MEMBERS = [
    # ── Liste 1 - Journalier ──
    # Secteur Gaspé (recours=1)
    (1, 7,  "Gaspé", 1, None),
    (1, 16, "Gaspé", 1, None),
    (1, 25, "Gaspé", 1, None),
    (1, 30, "Gaspé", 1, None),
    (1, 34, "Gaspé", 1, None),
    (1, 35, "Gaspé", 1, None),
    (1, 37, "Gaspé", 1, None),
    (1, 41, "Gaspé", 1, None),
    (1, 44, "Gaspé", 1, None),
    (1, 45, "Gaspé", 1, None),
    (1, 46, "Gaspé", 1, None),
    (1, 47, "Gaspé", 1, None),
    (1, 50, "Gaspé", 1, None),
    (1, 52, "Gaspé", 1, None),
    (1, 54, "Gaspé", 1, None),
    (1, 56, "Gaspé", 1, None),
    (1, 57, "Gaspé", 1, None),
    (1, 65, "Gaspé", 1, None),
    (1, 68, "Gaspé", 1, None),
    (1, 69, "Gaspé", 1, None),
    # Secteur R-au-R (recours=1)
    (1, 2,  "R-au-R", 1, None),
    (1, 3,  "R-au-R", 1, None),
    (1, 21, "R-au-R", 1, None),
    (1, 58, "R-au-R", 1, None),
    (1, 64, "R-au-R", 1, None),
    (1, 67, "R-au-R", 1, None),
    # 3e recours (recours=3, home_sector=NULL)
    (1, 1,  None, 3, None),
    (1, 8,  None, 3, None),
    (1, 9,  None, 3, None),
    (1, 10, None, 3, None),
    (1, 11, None, 3, None),
    (1, 12, None, 3, None),
    (1, 13, None, 3, None),
    (1, 14, None, 3, None),
    (1, 15, None, 3, None),
    (1, 17, None, 3, None),
    (1, 18, None, 3, None),
    (1, 20, None, 3, None),
    (1, 22, None, 3, None),
    (1, 23, None, 3, None),
    (1, 24, None, 3, None),
    (1, 26, None, 3, None),
    (1, 27, None, 3, None),
    (1, 28, None, 3, None),
    (1, 31, None, 3, None),
    (1, 32, None, 3, None),
    (1, 33, None, 3, None),
    (1, 36, None, 3, None),
    (1, 38, None, 3, None),
    (1, 40, None, 3, None),
    (1, 43, None, 3, None),
    (1, 51, None, 3, None),
    (1, 53, None, 3, None),
    (1, 55, None, 3, None),
    (1, 61, None, 3, None),
    (1, 66, None, 3, None),

    # ── Liste 2 - Charpentier-menuisier ──
    (2, 33, None, 1, None),
    (2, 53, None, 1, None),
    (2, 55, None, 1, None),
    (2, 56, None, 1, None),

    # ── Liste 3 - Électricien ──
    (3, 62, None, 1, None),
    (3, 63, None, 1, None),

    # ── Liste 4 - Atelier mécanique ──
    # Garage municipal (home_sector='Gaspé')
    (4, 22, "Gaspé", 1, None),
    (4, 42, "Gaspé", 1, None),

    # ── Liste 5 - Technicien eaux ──
    (5, 11, None, 1, None),
    (5, 15, None, 1, None),
    (5, 20, None, 1, None),
    (5, 23, None, 1, None),
    # 2e recours Gaspé
    (5, 24, "Gaspé", 2, None),
    (5, 31, "Gaspé", 2, None),
    (5, 43, "Gaspé", 2, None),
    # 2e recours R-au-R
    (5, 14, "R-au-R", 2, None),
    (5, 32, "R-au-R", 2, None),

    # ── Liste 6 - Opérateur ──
    # Secteur R-au-R (recours=1)
    (6, 3,  "R-au-R", 1, None),
    (6, 9,  "R-au-R", 1, None),
    # Secteur Gaspé (recours=1)
    (6, 1,  "Gaspé", 1, None),
    (6, 4,  "Gaspé", 1, None),
    (6, 10, "Gaspé", 1, None),
    (6, 30, "Gaspé", 1, None),
    (6, 54, "Gaspé", 1, None),
    # 3e recours
    (6, 7,  None, 3, None),
    (6, 27, None, 3, None),
    (6, 38, None, 3, None),
    (6, 40, None, 3, None),
    (6, 42, None, 3, None),
    (6, 66, None, 3, None),

    # ── Liste 7 - Niveleuse ──
    # Secteur Gaspé
    (7, 4,  "Gaspé", 1, None),
    (7, 10, "Gaspé", 1, None),
    (7, 30, "Gaspé", 1, None),
    (7, 54, "Gaspé", 1, None),
    # Secteur R-au-R
    (7, 3,  "R-au-R", 1, None),
    (7, 9,  "R-au-R", 1, None),
    # 3e recours
    (7, 7,  None, 3, None),
    (7, 27, None, 3, None),
    (7, 38, None, 3, None),
    (7, 40, None, 3, None),
    (7, 42, None, 3, None),

    # ── Liste 9 - Opérateur aqueduc/égout ──
    # Secteur Gaspé
    (9, 24, "Gaspé", 1, None),
    (9, 31, "Gaspé", 1, None),
    (9, 43, "Gaspé", 1, None),
    # Secteur R-au-R
    (9, 14, "R-au-R", 1, None),
    (9, 32, "R-au-R", 1, None),
    # 3e recours
    (9, 11, None, 3, None),
    (9, 15, None, 3, None),
    (9, 20, None, 3, None),
    (9, 23, None, 3, None),
    (9, 33, None, 3, None),
    (9, 37, None, 3, None),
    (9, 41, None, 3, None),

    # ── Liste 10 - Chauffeur camion ──
    # Secteur Gaspé
    (10, 7,  "Gaspé", 1, None),
    (10, 26, "Gaspé", 1, None),
    (10, 27, "Gaspé", 1, None),
    (10, 30, "Gaspé", 1, None),
    (10, 50, "Gaspé", 1, None),
    (10, 52, "Gaspé", 1, None),
    (10, 54, "Gaspé", 1, None),
    # Secteur R-au-R
    (10, 3,  "R-au-R", 1, None),
    # 3e recours
    (10, 9,  None, 3, None),
    (10, 10, None, 3, None),
    (10, 12, None, 3, None),
    (10, 14, None, 3, None),
    (10, 22, None, 3, None),
    (10, 28, None, 3, None),
    (10, 31, None, 3, None),
    (10, 38, None, 3, None),
    (10, 40, None, 3, None),
    (10, 42, None, 3, None),
    (10, 44, None, 3, None),
    (10, 45, None, 3, None),
    (10, 47, None, 3, None),
    (10, 65, None, 3, None),

    # ── Liste 11 - Trackless ──
    # Secteur Gaspé
    (11, 7,  "Gaspé", 1, None),
    (11, 30, "Gaspé", 1, None),
    (11, 41, "Gaspé", 1, None),
    (11, 44, "Gaspé", 1, None),
    (11, 45, "Gaspé", 1, None),
    (11, 47, "Gaspé", 1, None),
    (11, 50, "Gaspé", 1, None),
    (11, 52, "Gaspé", 1, None),
    (11, 54, "Gaspé", 1, None),
    (11, 57, "Gaspé", 1, None),
    # Secteur R-au-R (recours=1)
    (11, 2,  "R-au-R", 1, None),
    # 2e recours R-au-R
    (11, 3,  "R-au-R", 2, None),
    (11, 21, "R-au-R", 2, None),
    # 2e recours général (home_sector=NULL)
    (11, 9,  None, 2, None),
    (11, 10, None, 2, None),
    (11, 12, None, 2, None),
    (11, 14, None, 2, None),
    (11, 22, None, 2, None),
    (11, 26, None, 2, None),
    (11, 27, None, 2, None),
    (11, 28, None, 2, None),
    (11, 38, None, 2, None),
    (11, 42, None, 2, None),
    (11, 43, None, 2, None),

    # ── Liste 12 - LET ──
    # Opérateur-contrôleur 1er recours
    (12, 8,  "LET", 1, "opérateur"),
    (12, 38, "LET", 1, "opérateur"),
    (12, 66, "LET", 1, "opérateur"),
    # Opérateur-contrôleur 2e recours
    (12, 12, None, 2, "opérateur"),
    # 3e recours opérateur
    (12, 1,  None, 3, "opérateur"),
    (12, 3,  None, 3, "opérateur"),
    (12, 7,  None, 3, "opérateur"),
    (12, 9,  None, 3, "opérateur"),
    (12, 10, None, 3, "opérateur"),
    (12, 22, None, 3, "opérateur"),
    (12, 27, None, 3, "opérateur"),
    (12, 28, None, 3, "opérateur"),
    (12, 30, None, 3, "opérateur"),
    (12, 40, None, 3, "opérateur"),
    (12, 42, None, 3, "opérateur"),
    (12, 54, None, 3, "opérateur"),
    # Balance 1er recours
    (12, 36, None, 1, "balance"),
    (12, 51, None, 1, "balance"),
    (12, 61, None, 1, "balance"),
    # Balance 2e recours
    (12, 8,  None, 2, "balance"),
    (12, 12, None, 2, "balance"),
    (12, 38, None, 2, "balance"),
    (12, 66, None, 2, "balance"),
    # Balance 3e recours
    (12, 21, None, 3, "balance"),
    (12, 40, None, 3, "balance"),
    # Journalier LET 1er recours
    (12, 8,  None, 1, "journalier"),
    (12, 38, None, 1, "journalier"),
    (12, 51, None, 1, "journalier"),
    (12, 61, None, 1, "journalier"),
    (12, 66, None, 1, "journalier"),
    # Journalier LET 2e recours
    (12, 36, None, 2, "journalier"),

    # ── Liste 13 - Arénas ──
    # Secteur R-au-R 1er recours
    (13, 58, "R-au-R", 1, None),
    (13, 64, "R-au-R", 1, None),
    # 3e recours
    (13, 2,  None, 3, None),
    (13, 3,  None, 3, None),
    (13, 9,  None, 3, None),
    (13, 21, None, 3, None),
    (13, 32, None, 3, None),
    (13, 34, None, 3, None),
    (13, 41, None, 3, None),
    (13, 43, None, 3, None),
    (13, 46, None, 3, None),
    (13, 51, None, 3, None),
    (13, 57, None, 3, None),

    # ── Liste 14 - Aéroport (Opérateur) ──
    # 1er recours
    (14, 19, "Aéroport", 1, None),
    # 2e recours
    (14, 3,  None, 2, None),
    (14, 9,  None, 2, None),
    (14, 10, None, 2, None),
    (14, 12, None, 2, None),
    (14, 27, None, 2, None),
    (14, 28, None, 2, None),
    (14, 30, None, 2, None),
    (14, 54, None, 2, None),

    # ── Liste 15 - Commis-magasinier ──
    (15, 13, None, 1, None),
    (15, 17, None, 1, None),

    # ── Liste 16 - Écocentre ──
    # 1er recours
    (16, 12, "LET", 1, None),
    # 2e recours
    (16, 8,  None, 2, None),
    (16, 38, None, 2, None),
    (16, 66, None, 2, None),
    # 3e recours
    (16, 1,  None, 3, None),
    (16, 3,  None, 3, None),
    (16, 7,  None, 3, None),
    (16, 9,  None, 3, None),
    (16, 10, None, 3, None),
    (16, 22, None, 3, None),
    (16, 27, None, 3, None),
    (16, 28, None, 3, None),
    (16, 30, None, 3, None),
    (16, 42, None, 3, None),

    # ── Liste 18 - Avitaillement aéroport ──
    # 1er recours
    (18, 40, "Aéroport", 1, None),
    (18, 59, "Aéroport", 1, None),
    # 2e recours
    (18, 19, None, 2, None),
    (18, 28, None, 2, None),
    # 3e recours
    (18, 27, None, 3, None),
    (18, 30, None, 3, None),
    (18, 33, None, 3, None),
    (18, 54, None, 3, None),

    # ── Liste 19 - Soutien informatique ──
    (19, 5,  None, 1, None),
    (19, 48, None, 1, None),
]

# ---------------------------------------------------------------------------
# Contremaîtres: (name, phone, cellphone)
# ---------------------------------------------------------------------------
SUPERVISORS = [
    ("Bérubé Luc",      "418-361-2100", "418-360-4990"),
    ("Caouette Simon",  "418-368-4335", "418-361-2946"),
    ("Chouinard Henri", "418-368-1698", "418-361-2242"),
    ("Cotton Michel",   "418-368-0637", "418-360-6988"),
    ("Dumaresq Carl",   None,           "418-361-2308"),
    ("Dunn Pierre-Luc", "418-355-4943", None),
    ("Lavoie Kyle",     "418-360-6923", None),
]

# ---------------------------------------------------------------------------
# Horaire de garde juin 2026
# (week_start, week_end, supervisor_name)
# ---------------------------------------------------------------------------
GUARD_SCHEDULE = [
    ("2026-06-09", "2026-06-16", "Bérubé Luc"),
    ("2026-06-16", "2026-06-23", "Dumaresq Carl"),
]


def seed():
    init_db()

    with get_db() as conn:
        # ── Vider les tables dans l'ordre correct (FK) ──
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.execute("DELETE FROM call_log")
        conn.execute("DELETE FROM recall_sessions")
        conn.execute("DELETE FROM ot_list_members")
        conn.execute("DELETE FROM guard_schedule")
        conn.execute("DELETE FROM supervisors")
        conn.execute("DELETE FROM ot_list_types")
        conn.execute("DELETE FROM employees")
        conn.execute("PRAGMA foreign_keys=ON")

        # Reset autoincrement counters
        conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('employees','ot_list_types','ot_list_members','supervisors','guard_schedule','recall_sessions','call_log')")

        # ── Employés ──
        for emp in EMPLOYEES:
            conn.execute(
                """INSERT INTO employees
                   (last_name, first_name, phone1, phone2, hire_date, hire_seq,
                    statut, restriction, last_recall_date)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                emp,
            )

        emp_count = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        print(f"✓ {emp_count} employés insérés.")

        # ── Types de listes ──
        for code, name, desc in OT_LIST_TYPES:
            conn.execute(
                "INSERT INTO ot_list_types (code, name, description) VALUES (?, ?, ?)",
                (code, name, desc),
            )

        lt_count = conn.execute("SELECT COUNT(*) FROM ot_list_types").fetchone()[0]
        print(f"✓ {lt_count} types de listes insérés.")

        # Build a map: list_code -> list_type_id
        code_to_id = {}
        for row in conn.execute("SELECT id, code FROM ot_list_types").fetchall():
            code_to_id[row[0]] = row[1]  # id -> code
        # Reverse: code -> id
        list_type_id_map = {v: k for k, v in code_to_id.items()}

        # ── Membres des listes ──
        inserted_members = 0
        for list_code, emp_id, home_sector, recours_level, sub_role in OT_LIST_MEMBERS:
            lt_id = list_type_id_map.get(list_code)
            if lt_id is None:
                print(f"  WARN: code liste {list_code} introuvable")
                continue
            try:
                conn.execute(
                    """INSERT INTO ot_list_members
                       (list_type_id, employee_id, home_sector, recours_level, sub_role)
                       VALUES (?, ?, ?, ?, ?)""",
                    (lt_id, emp_id, home_sector, recours_level, sub_role),
                )
                inserted_members += 1
            except Exception as e:
                print(f"  WARN: membre dupliqué list={list_code} emp={emp_id} role={sub_role}: {e}")

        print(f"✓ {inserted_members} appartenances aux listes insérées.")

        # ── Contremaîtres ──
        for name, phone, cellphone in SUPERVISORS:
            conn.execute(
                "INSERT INTO supervisors (name, phone, cellphone) VALUES (?, ?, ?)",
                (name, phone, cellphone),
            )

        sup_count = conn.execute("SELECT COUNT(*) FROM supervisors").fetchone()[0]
        print(f"✓ {sup_count} contremaîtres insérés.")

        # ── Horaire de garde ──
        for week_start, week_end, sup_name in GUARD_SCHEDULE:
            row = conn.execute(
                "SELECT id FROM supervisors WHERE name = ?", (sup_name,)
            ).fetchone()
            if row:
                conn.execute(
                    "INSERT INTO guard_schedule (week_start, week_end, supervisor_id) VALUES (?, ?, ?)",
                    (week_start, week_end, row[0]),
                )
            else:
                print(f"  WARN: contremaître introuvable pour horaire: {sup_name}")

        guard_count = conn.execute("SELECT COUNT(*) FROM guard_schedule").fetchone()[0]
        print(f"✓ {guard_count} semaines de garde insérées.")

    print("\n✓ Données réelles insérées avec succès.")
    print("  → 69 employés, 19 types de listes, 7 contremaîtres, horaire juin 2026.")


if __name__ == "__main__":
    seed()
