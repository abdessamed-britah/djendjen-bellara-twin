# Addendum au pré-enregistrement `prereg-v1`

**Daté du 2026-12-13**, versionné et poussé (étiquette `prereg-v1-addendum`) **avant toute
reprise de la collecte** : la dernière collecte réussie date du 2026-12-04 21:26 UTC, et la
fenêtre pré-enregistrée n'est pas ouverte.

**Cet addendum ne modifie ni les bandes ni la règle de `prereg-v1`.** Le fichier
`docs/preregistration_bandes.json` (SHA-256 `07205b88…f81c8b`) et
`scripts/preenregistrement.py` sont inchangés. Tous les calculs ci-dessous réutilisent ce
code figé, importé tel quel par `scripts/controle_prereg.py`. Résultats bruts :
`docs/preregistration_addendum.json`. Lignes O7 et V7 de `docs/results_summary.md`.

## 1. Contrôle descriptif sur les données antérieures, hors fenêtre

**Hors fenêtre, descriptif : ce n'est pas le verdict.** La règle ne s'applique qu'à la
fenêtre pré-enregistrée. Ce contrôle porte sur une période que nous connaissions avant
d'écrire `prereg-v1`. Il sert à annoncer ce qu'il faut attendre, pas à juger.

Période : de la première à la dernière collecte réussie, du 2026-09-24 15:58 au 2026-12-04
21:26 UTC (71,2 j). 183 collectes sur 214 attendues (86 %), plus long trou de 28 h : la
période passerait le critère de qualité de la règle. Statistiques calculées par
`statistiques_observees`, avec un délai d'observation nul.

| Navire | Poste | Arrivée (UTC) | Attente en rade | Comptée |
| --- | --- | --- | --- | --- |
| BERGE NIMBA | QW/7 | 2026-09-17 06:00 | 183,2 h | non, arrivée avant la série |
| GH NIGHTINGALE | QW/7 | 2026-09-18 20:48 (accostage) | inconnue (censurée à gauche) | non, arrivée avant la série |
| SOMNIUM AUSTRALIS | QW/7 | 2026-10-13 23:20 | 0 h (accostage direct) | oui |
| IAN M | QW/7 | 2026-10-29 06:50 | 159,4 h | oui |
| GENCO RESOLUTE | QW/7 | 2026-11-22 23:15 | 0 h (accostage direct) | oui |
| GENCO INTREPID | QW/7 | 2026-11-23 00:00 | 136,8 h | oui |

**Observé : N = 4, W = 74,1 h, CA2 = 0,87.**

| Statistique | Bandes figées (fenêtre de 182 j) | Bandes descriptives sur 71,2 j (même code, même modèle) |
| --- | --- | --- |
| N = 4 | sous la bande en continu ([7-8 ; 11]) ; dans la bande en discret ([4 ; 12]). Non comparable : la période dure 71 j, pas 182 | dans la bande des quatre variantes ([2 ; 5] et [0 ; 6]) |
| W = 74,1 h | **au-dessus de la bande des quatre variantes** (bornes hautes 33,8 à 56,5 h) | au-dessus avec dépassements permis (47,9 et 53,6 h) ; dans la bande avec dépassements interdits (75,3 et 78,2 h), de justesse |
| CA2 = 0,87 | dans la bande des quatre variantes | dans la bande des quatre variantes |

Les bandes descriptives sur 71,2 j sont calculées par `fenetres_simulees`, avec la durée de
fenêtre et le délai d'observation remplacés en mémoire le temps de l'appel. Elles reposent
sur 100 tirages de paramètres, avec la graine 20261213. Elles sont plus larges que les
bandes figées : une fenêtre plus courte contient moins de navires.

**Ce qu'on en attend.** W dépasse déjà la bande figée des quatre variantes. Une **réfutation
sur W est donc probable** dans la fenêtre pré-enregistrée. La cause attendue est le **partage
du poste avec d'autres cargaisons**, alors que le modèle traite QW/7 comme dédié au minerai.
IAN M a attendu 159,4 h derrière deux navires de marchandises diverses et de céréales
(MING XI YUAN YANG, KAPETANIOS). Les autres cargaisons passées à QW/7 pendant la série y
restent en moyenne 414 h, en borne basse.

Ce n'est pas la seule cause visible, et nous l'écrivons avant d'en savoir plus. GENCO INTREPID
a attendu 136,8 h derrière un **minéralier** arrivé 45 minutes avant lui (GENCO RESOLUTE).
C'est un regroupement des arrivées de minerai, pas un partage de poste. Le modèle endogène
produit ce regroupement rarement, et seulement par dépassement : c'est le symptôme déjà
noté aux limites 21 et 20 de `CLAUDE.md`. Si la réfutation sur W survient, son attribution au
poste partagé ne sera donc qu'**une** explication candidate, à départager du regroupement
des arrivées.

## 2. Puissance du test

La probabilité que la règle figée déclare « réfuté » sur une fenêtre de 182 j, avec son
délai d'observation de 30 j, se calcule pour plusieurs « vérités » simulées. Pour chaque
variante : 100 tirages de paramètres dans les mêmes fourchettes, avec la graine 20261213, hors
échantillon des bandes, et 15 fenêtres par trajectoire, soit 1 500 fenêtres.

| Vérité simulée | P(« réfuté ») | Par où |
| --- | --- | --- |
| Le modèle pré-enregistré lui-même (**taille**) | 1,6 % (C p), 2,2 % (C i), 1,9 % (D p), 2,8 % (D i) | surtout CA2 |
| Même corridor, **exogène, arrivées de Poisson** (continu / discret) | **66 % / 64 %** | W dans 54-58 % des fenêtres (attente médiane 629-740 h), N dans 23 % |
| Modèle pré-enregistré avec **poste partagé**, ρ_autre = 0,1 | 29 à 31 % | W |
| idem, ρ_autre = 0,2 | 50 à 52 % | W |
| idem, ρ_autre = 0,3 | 68 à 70 % | W |

**Lecture.**

- **La taille réelle est sous les 5 % nominaux**, de 1,6 % à 2,8 %. La correction de
  Bonferroni sur trois statistiques est conservatrice, et la règle exige une sortie hors des
  quatre bandes à la fois.
- **La puissance n'est pas proche de 5 %** : le test ne se borne pas à vérifier une
  cohérence. Il rejetterait l'approvisionnement exogène de Poisson deux fois sur trois. La
  raison est la marche aléatoire du stock, qui remplit le stockyard et fait attendre les
  navires des semaines entières : c'est l'absence de régime stationnaire, vue sur W. Il ne
  la rejette pas dans un tiers des fenêtres.
- **Le test ne départage pas les quatre variantes** entre elles : leurs bandes se
  recouvrent largement.
- **Il est aussi sensible au partage du poste**, dès que les autres cargaisons prennent 10 %
  du poste. Une réfutation sur W ne dira donc pas, à elle seule, si c'est l'approvisionnement
  qui est faux ou l'hypothèse d'un poste dédié. Les deux mécanismes allongent W. Seul
  l'approvisionnement exogène déplace aussi N.

**Comment le poste partagé est approché.** Le modèle ne sait pas représenter un poste
partagé, donc l'approximation est faite hors modèle. Les arrivées de minerai sont celles de
la trajectoire endogène. Les durées de déchargement sont tirées de la taille et de la cadence
du modèle. Les autres navires arrivent selon un processus de Poisson, avec des séjours
exponentiels de moyenne 414 h, celle observée à QW/7. Les attentes sont recalculées par la
récurrence de Lindley d'une file FIFO à un poste, sans blocage par le stockyard et sans
rétroaction de l'attente sur les commandes.

À ρ_autre = 0, elle retrouve l'attente du modèle : médianes de 1,8 h contre 2,0 h, et de 5,6 h
contre 5,5 h. **ρ_autre n'est pas mesuré.** QW/7 accueille plusieurs navires à la fois :
IAN M a accosté alors que les deux navires qui le précédaient y étaient encore. L'occupation
du quai par les autres cargaisons (~0,7) n'est donc pas la part d'un poste. Elle est balayée
de 0 à 0,3.

## Ce qui ne change pas

La règle de décision, les bandes, la fenêtre, ses conditions d'ouverture et d'abandon, et le
critère de qualité de collecte restent ceux de `prereg-v1`. Le verdict sera calculé par
`python scripts/preenregistrement.py tester` et lui seul. Cet addendum fixe seulement,
avant les données, ce que nous attendons et ce qu'une réfutation pourra ou ne pourra pas
dire.
