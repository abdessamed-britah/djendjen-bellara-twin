# Pré-enregistrement v1 : ce que le modèle prédit pour six mois de collecte

**Écrit et figé le 2026-12-12**, étiquette git **`prereg-v1`**, avant toute donnée de la
fenêtre testée. Rien de ce qui suit ne dépend des données à venir : les prédictions viennent
du seul modèle, la règle de décision est écrite ici, et le code qui calculera le verdict est
committé avec ce document (`scripts/preenregistrement.py`, commande `tester`).

## Pourquoi

Jusqu'ici, le modèle corrigé (approvisionnement endogène, arrêts discrets du four) n'a été
confronté qu'à des données **déjà vues** : il est « non réfuté » sur 2023-2025, une période
choisie *après* avoir vu le rôle de 2022, et par un test de faible puissance (ligne V4 de
`docs/results_summary.md`). Ce pré-enregistrement le confronte à des données qui n'existent
pas encore, avec une règle fixée d'avance.

## Ce qui est figé

| Élément | Où | Empreinte |
| --- | --- | --- |
| les prédictions (bandes) | `docs/preregistration_bandes.json` | SHA-256 `07205b88111d19b7a022acdf6b065bc634f9c529c3583cf560dabba279f81c8b` |
| le calcul des prédictions et du verdict | `scripts/preenregistrement.py` | le commit étiqueté `prereg-v1` |
| ce protocole | ce fichier | le commit étiqueté `prereg-v1` |

Le fichier de bandes est exclu de toute conversion de fin de ligne (`.gitattributes`), pour
que son empreinte se vérifie après extraction : `sha256sum docs/preregistration_bandes.json`.

## État de la collecte au moment de l'enregistrement

**La collecte est en panne depuis le 2026-12-05** : le certificat TLS du site du port
(`*.djendjen-port.dz`, émis par Sectigo) a expiré le **2026-12-04 à 23:59 GMT**, et chaque
téléchargement échoue depuis sur une erreur de vérification du certificat. Dernière
collecte réussie : **2026-12-04 21:26 UTC**. Aucune donnée postérieure n'existe donc au
moment où ce document est écrit. C'est la raison de la règle d'ouverture ci-dessous.

## La fenêtre

- **Ouverture** : au premier minuit UTC, **pas avant le 2026-12-15**, qui suit une journée
  UTC comptant **au moins 2 collectes réussies** dans `data/raw/port_status/_manifest.csv`.
  L'ouverture ne dépend que de la disponibilité de la collecte, jamais du contenu des
  documents collectés.
- **Abandon** : si cette condition n'est remplie à aucune date jusqu'au **2027-03-15**, le
  pré-enregistrement est **abandonné**, et l'abandon est déclaré tel quel.
- **Durée** : **182 jours** à partir de l'ouverture.
- **Délai d'observation** : **30 jours** après la fin de la fenêtre, pour voir accoster les
  derniers navires arrivés.

## Les trois statistiques

Calculées sur les escales reconstruites (`build_escales`) dont la cargaison est classée
`iron_ore` et dont l'**arrivée au port** — l'heure de mouillage publiée, ou l'heure
d'accostage pour un navire accosté sans passer par la rade — tombe dans la fenêtre :

| Statistique | Définition | Calculée si |
| --- | --- | --- |
| **N** | nombre d'arrivées de minéraliers dans la fenêtre | toujours |
| **W** | attente en rade moyenne (h) des navires arrivés dans la fenêtre et accostés avant la fin du délai d'observation ; 0 pour un accostage direct | au moins un tel navire |
| **CA2** | carré du coefficient de variation des intervalles entre arrivées successives (variance d'échantillon sur n − 1, divisée par le carré de la moyenne) | N ≥ 4 |

Une statistique non calculable n'est pas testée. Côté modèle, les trois statistiques sont
calculées exactement de la même façon (`statistiques`, fonction commune aux deux côtés).

## Les prédictions

**Modèle** : `baseline_endogene`, le corridor dans sa configuration actuelle, avec
approvisionnement par point de commande (point de commande de `assumptions.yaml`, 30 jours),
sous les **quatre variantes** du projet : arrêts du four continus ou discrets × dépassements
entre navires permis ou interdits. Aucune n'est tranchée par les données publiques (lignes
V5 et O6 du tableau des résultats) : elles sont toutes prédites.

**Incertitude des paramètres** : 200 tirages, chacun uniforme dans sa fourchette publiée —
capacité du stockyard [150 ; 600] kt, stock de l'usine [50 ; 300] kt, durée moyenne d'un
arrêt non planifié [2 ; 30] j, cv_delai [0,10 ; 0,60] — les mêmes paramètres que le chiffre
du site. Les mêmes 200 tirages servent aux quatre variantes. Graine maîtresse 20260924.

**Protocole** : chaque tirage est une trajectoire de 4 ans d'échauffement puis 8 ans
découpés en fenêtres de 182 jours, une fenêtre n'étant gardée que si son délai
d'observation de 30 jours tient dans la simulation : 15 fenêtres par tirage, **3 000 fenêtres
par variante**. La distribution prédictive mélange donc l'incertitude des paramètres et
l'aléa d'un semestre.

| Variante | N : médiane, 90 % | W (h) : médiane, 90 % | CA2 : médiane, 90 % |
| --- | --- | --- | --- |
| continu, dépassements permis | 10 [9 ; 11] | 4,2 [0 ; 24,3] | 0,28 [0,06 ; 0,69] |
| continu, dépassements interdits | 10 [8 ; 11] | 10,4 [0 ; 40,3] | 0,33 [0,06 ; 0,95] |
| discret, dépassements permis | 10 [7 ; 12] | 5,9 [0 ; 25,6] | 0,37 [0,10 ; 0,92] |
| discret, dépassements interdits | 10 [6 ; 12] | 12,9 [0 ; 42,7] | 0,44 [0,10 ; 1,20] |

## La règle de décision

**Risque global de 5 %**, réparti également sur les trois statistiques (Bonferroni) et
bilatéral : la **bande** d'une statistique dans une variante va du quantile **0,0083** au
quantile **0,9917** de sa distribution prédictive.

| Variante | bande de N | bande de W (h) | bande de CA2 |
| --- | --- | --- | --- |
| continu, dépassements permis | [8 ; 11] | [0 ; 33,8] | [0,034 ; 0,891] |
| continu, dépassements interdits | [7 ; 11] | [0 ; 54,5] | [0,033 ; 1,367] |
| discret, dépassements permis | [4 ; 12] | [0 ; 35,0] | [0,051 ; 1,605] |
| discret, dépassements interdits | [4 ; 12] | [0 ; 56,5] | [0,051 ; 1,754] |
| **réunion des quatre** | **[4 ; 12]** | **[0 ; 56,5]** | **[0,033 ; 1,754]** |

Valeurs arrondies pour la lecture ; celles qui font foi sont dans le fichier de bandes.

1. **Qualité de collecte d'abord.** Sur la période allant de l'ouverture à la fin du délai
   d'observation, le test n'est mené que si les collectes réussies atteignent **80 %** des
   créneaux programmés (3 par jour) et qu'aucun trou entre deux collectes réussies ne
   dépasse **72 h**. Sinon, le verdict est **non concluant**, et rien d'autre n'est conclu.
2. **Par variante** : une variante est **réfutée** si au moins une statistique testée sort de
   sa bande.
3. **Pour le modèle** : il est **réfuté** si au moins une statistique testée sort de la bande
   de **chacune** des quatre variantes ; sinon **non réfuté**. C'est le verdict principal.
   La règle par variante est publiée à côté, à titre descriptif : avec quatre variantes et
   trois statistiques, elle n'a pas de risque global contrôlé.

Le verdict se calcule par `python scripts/preenregistrement.py tester`, avec le code du
commit `prereg-v1`. Il refuse de tourner tant que la collecte ne couvre pas la fenêtre et son
délai d'observation.

## Ce que le test peut dire, et ce qu'il ne peut pas dire

- **« Non réfuté » ne veut pas dire « validé ».** Les bandes sont larges : la réunion des
  quatre variantes admet de 4 à 12 arrivées et jusqu'à 56 h d'attente moyenne. Le test a
  donc **peu de puissance** ; il peut réfuter un modèle franchement faux, pas en confirmer un.
- **Il ne départagera probablement pas les variantes.** Les bandes de N, W et CA2 se
  recouvrent largement d'une variante à l'autre.
- **Toutes les escales `iron_ore` sont attribuées au corridor étudié.** Si une partie des
  minéraliers ne dessert pas l'aciérie, N sera surestimé côté observé. Cette réserve n'est pas
  corrigée après coup.
- **Le modèle suppose une file premier arrivé, premier servi au poste minerai, et un seul
  poste** (`postes_minerai = 1`). Les attentes observées en dépendent.
- **Les paramètres non sourcés restent non sourcés** : le test juge le modèle avec ses
  fourchettes actuelles, pas une valeur calée.

## Engagements

- Les bandes, les statistiques, la fenêtre et la règle ne seront pas modifiées. Toute
  déviation éventuelle — par exemple une correction de `build_escales` entre-temps — sera
  publiée à côté du verdict, avec le verdict obtenu par le code de `prereg-v1` et celui
  obtenu par le code corrigé.
- Le verdict sera publié quel qu'il soit, y compris « non concluant » ou « abandonné ».
- Les données antérieures à la fenêtre ne servent à rien dans ce test, et aucune n'a servi à
  fixer les bandes.
