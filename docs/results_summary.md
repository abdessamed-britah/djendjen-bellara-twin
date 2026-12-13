# Tableau unique des résultats

Une ligne par chiffre destiné à l'article *Computers & Industrial Engineering* et au papier
de conférence (`paper/`). Figé à l'étiquette git **`v0.2-resultats`** (2026-11-22), qui
étend `v0.1-resultats` (2026-11-06) des lignes M2b, M2c, M3b et de la rubrique 6, et
remplace M5 par un recalcul ; l'étape 10 (2026-12-12, commits postérieurs à `v0.2-resultats`)
ajoute M2d, M2e et H11 ;
commandes et durées dans [`REPRODUIRE.md`](../REPRODUIRE.md). Détail, figures et discussion
dans le README.

**Colonnes.** *Commit* : celui qui a produit le chiffre tel qu'il est écrit ici ;
`v0.1` = régénéré ou calculé à l'étape 9, sur le commit étiqueté ; `v0.2` = recalculé pour
le papier, sur le commit étiqueté `v0.2-resultats`. *Graine* : graine
maîtresse ; la réplication i de toutes les configurations d'un même script en dérive, d'où
des comparaisons appariées. *Rép.* : réplications par configuration (ou tirages, ou effectif
observé). *Variante* : C/D = arrêts du four continus/discrets, p/i = dépassements en mer
permis/interdits, « exo. » = approvisionnement exogène (modèle historique), « — » = sans
simulation. *Statut* : **calculé** (sortie d'un script relancé, sauvegardée par lui),
**reconstruit** (relevé dans une sortie imprimée, non recalculé depuis), **fixé par
hypothèse** (valeur de travail de `config/assumptions.yaml`, pas un résultat).
Intervalles : IC 95 % (± 1,96 σ/√n) pour les moyennes et différences appariées ; [q05 ; q95]
pour les distributions sur tirages ; Wilson 95 % pour les proportions observées ; bootstrap
percentile pour c_a² et les parts.

**Réserve générale, valable pour toutes les lignes en USD** : la marge par tonne, le taux de
surestaries, le prix des pellets et le taux de portage sont des valeurs de travail sans
source locale (lignes H6-H9) ; les surestaries sont comptées sans franchise de staries,
donc en borne haute. Les deux capacités de stockage sont `inconnu` (H4-H5).

## 1. Données observées

| ID | Chiffre | Valeur | Intervalle | Script | Commit | Graine | Rép. | Variante | Statut | Réserve |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| O1 | Irrégularité des débarquements de minerai, I (lu comme c_a²) | 0,83 | [0,21 ; 1,73] bootstrap | `arrival_dispersion.py` | 3c41062 | 20260924 | 16 trimestres, 10 000 tirages | — | calculé | 0,45 sans 2022 T3 ; ne vaut c_a² que si les arrivées sont exogènes (étape 3) |
| O2 | Cadence apparente de déchargement | 24 000 t/j | centres des 3 escales à ± 2,5 % | `ore_calls_report.py` | f7a7044 | — | 3 escales | — | calculé | 3 navires, un seul poste (QW/7), un seul gabarit |
| O3 | Attente en rade de BERGE NIMBA | 183,2 h | — | `ore_calls_report.py` | 2fb8f82 | — | 1 escale | — | calculé | censurée à gauche ; 0,0 h de poste démontré libre |
| O4 | Attente en rade de IAN M (minerai, QW/7) | 159,4 h | — | `ordre_accostage.py` | v0.1 | — | 1 escale | — | calculé | seconde attente minerai mesurée, collecte jusqu'au 2026-11-05 |
| O5 | Test FIFO au quai : paires de vraquiers ayant attendu ensemble, second accosté le premier | 6 sur 8 = 75 % | [41 ; 93] % Wilson | `ordre_accostage.py` | v0.1 | — | 13 vraquiers, 8 paires | — | calculé | toutes les paires à des postes différents, 5 sur 8 à cargaisons différentes : ne teste pas la file d'un même poste |
| O6 | Ordre en mer (indirect) : paires de vraquiers annoncés dans un ordre, arrivés dans l'autre | 2 sur 148 = 1 % | [0 ; 5] % Wilson | `ordre_accostage.py` | v0.1 | — | 18 vraquiers | — | calculé | horizon d'annonce ~1,5 j : mesure l'erreur d'ETA, pas l'ordre des commandes ; ne tranche pas p/i |
| O7 | Contrôle descriptif **hors fenêtre** du pré-enregistrement (24/09 → 04/12/2026, 71,2 j), code figé : N, W, CA2 des minéraliers arrivés | N = 4 ; W = 74,1 h ; CA2 = 0,87 | — | `controle_prereg.py` | étape 11 | — | 4 escales (6 dans la série, 2 arrivées avant) | — | calculé | **pas le verdict** ; W au-dessus des bandes figées des quatre variantes (≤ 56,5 h) ; des deux attentes comptées, IAN M (159,4 h) attend derrière deux navires d'autres cargaisons, GENCO INTREPID (136,8 h) derrière un minéralier arrivé 45 min avant ; couverture de collecte 86 %, plus long trou 28 h |

## 2. Validation du modèle

| ID | Chiffre | Valeur | Intervalle | Script | Commit | Graine | Rép. | Variante | Statut | Réserve |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | Attente M/G/1 simulée contre Pollaczek-Khinchine (38,53 h) | 37,96 h | ± 1,40 h | `tests/test_analytic.py` | 959c7b3 | 20260924 | 200 × 8 ans | exo. | calculé | ne valide que la file devant le poste ; le test revérifie l'inclusion à chaque `pytest -m slow` |
| V2 | Modèle à consommation continue : I médian simulé (contre 0,83 observé) | 0,067 à 0,089 | P(I ≥ 0,45) = 0 | `validation_ca2.py` | 50fee4e | 20260924 | 8 graines × 100 ans | C p/i | calculé | réfuté : trop régulier |
| V3 | CV² intra-annuel des tonnages débarqués, observé contre simulé continu | 0,174 contre [0,006 ; 0,032] | — | `diagnostic_dispersion.py` | 576420b | 20260924 | 8 graines × 100 ans | C | calculé | l'écart n'est pas un artefact de mesure |
| V4 | Arrêts discrets, 2023-2025 : combinaisons compatibles | 118 sur 126 | — | `validation_arrets.py` | v0.1 (étape 5 : 5d741e7) | 20260924 | 4 graines × 60 ans | D p/i | calculé | **régénéré** : 0 verdict changé sur les 84 combinaisons de l'étape 5 ; faible puissance ; période choisie après avoir vu 2022 |
| V5 | Compatibilité par cv_delai, 2023-2025, dépassements permis (0,10 / 0,25 / 0,40 / 0,50 / 0,60) | 18 / 19 / 21 / 21 / 21 sur 21 | — | `validation_arrets.py` | v0.1 | 20260924 | 4 × 60 ans | D p | calculé | ne discrimine pas cv_delai ; 0,25 interdits : 18 sur 21 |
| V6 | Arrêts discrets, 2022-2025 : combinaisons compatibles | 15 sur 126, toutes à 30 j d'arrêt | — | `validation_arrets.py` | v0.1 | 20260924 | 4 × 60 ans | D p/i | calculé | montée en cadence 2022 |
| V7 | Taille et puissance de la règle de `prereg-v1` (fenêtres de 182 j, règle figée) : P(« réfuté ») si la vérité est… le modèle pré-enregistré / l'exogène Poisson / un poste partagé ρ_autre = 0,1 / 0,2 / 0,3 | 1,6 à 2,8 % / 64 à 66 % / 29 à 31 %, 50 à 52 %, 68 à 70 % | — | `controle_prereg.py` | étape 11 | 20261213 (hors échantillon des bandes) | 100 tirages × 15 fenêtres par variante | C p/i, D p/i | calculé | la puissance contre l'exogène passe surtout par W (attente médiane 629-740 h) et N ; poste partagé : approximation hors modèle (Lindley, FIFO, autres navires de Poisson, séjours exponentiels de 414 h), ρ_autre non mesuré, balayé |

## 3. Résultats du modèle

| ID | Chiffre | Valeur | Intervalle | Script | Commit | Graine | Rép. | Variante | Statut | Réserve |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M1 | Effet de la capacité de stockage (× 12) sur la production, stock initial figé | < 0,002 % | — | `tests/test_sim_model.py` | 3d0fa1d | 20260924 | 1, 4, 12 ans | exo. | calculé | modèle exogène sans régime stationnaire (limite 0) : motive le modèle endogène |
| M2 | Exposant du déficit cumulé, approvisionnement exogène, **avec** le stock initial nominal | 0,578 | [0,434 ; 0,718] bootstrap | `convergence_horizon.py` | v0.2 (9802faf) | 20260924 | 20 | exo. | calculé | **recalculé** : identique ; marche sans dérive, aucun β stationnaire ; le stock initial raidit la pente apparente |
| M2b | Exposant du déficit cumulé, approvisionnement exogène, **à stock initial nul** | 0,492 | [0,367 ; 0,599] bootstrap | `convergence_horizon.py` | v0.2 (9802faf) | 20260924 | 20 | exo. | calculé | **recalculé** : identique au README ; l'exposant qui décrit la marche elle-même |
| M2c | β exogène selon l'horizon (1 / 2 / 4 / 8 / 16 / 32 / 50 ans) | 0,858 / 0,888 / 0,919 / 0,944 / 0,958 / 0,967 / 0,971 | ± 0,060 / 0,043 / 0,026 / 0,018 / 0,013 / 0,010 / 0,012 | `convergence_horizon.py` | v0.2 (9802faf) | 20260924 | 20, une trajectoire par réplication lue à tous les horizons | exo. | calculé | **recalculé** : identique ; croît sans palier ; Poisson, stock initial nominal |
| M2d | Condition limite : arrivées exogènes **planifiées** (créneau n × intervalle moyen, retard uniforme ± 3 j), tailles de navires dispersées (cv 0,02) — β selon l'horizon (1 / 2 / 4 / 8 / 16 / 32 / 50 ans) | 1,0000 / 1,0000 / 0,9998 / 0,9996 / 0,9996 / 0,9996 / 0,9997 ; perte 0,03-0,04 % | ± 0,0000 / 0,0000 / 0,0002 / 0,0002 / 0,0002 / 0,0002 / 0,0002 | `convergence_horizon.py --arrivees planifie --lots-annees 400` | étape 10 | 20260924 | 20, une trajectoire lue à tous les horizons ; 400 ans par lots | exo. | calculé | **l'hypothèse « β converge vers une limite < 1, exposant ≈ 1 » n'est pas confirmée** : plateau sans différence significative au-delà de 8 ans et exposant hors transitoire 0,942 [0,633 ; 1,305], mais lots sur 400 ans 0,9999 ± 0,0001 en désaccord avec les réplications à 50 ans (+0,0003 ± 0,0002 ; lots autocorrélés, 0,28) ; à stock initial nul l'exposant vaut 0,080 [0,054 ; 0,103] ; l'ajustement sur tous les horizons n'a pas de sens (déficit nul à 1 et 2 ans) |
| M2e | Même condition limite, **tailles constantes** (cv 0) | aucune rupture : β = 1,0000 à tous les horizons et sur 400 ans par lots ; exposant à stock initial nul 0,019 [0,016 ; 0,023] | — | `convergence_horizon.py --arrivees planifie --tailles-constantes --lots-annees 400` | étape 10 | 20260924 | 20 ; 400 ans par lots | exo. | calculé | les pertes de M2d viennent de la marche aléatoire des tailles, pas de la gigue ; déficit borné (démarrage seul) : β → 1, aucun régime stationnaire avec β < 1 |
| M2f | **Offre perdue** (étape 12) : `baseline` exogène de Poisson, navire dérouté si sa cargaison ne tient pas au stockyard (`navires_si_parc_plein: deroutement`) ; β par horizon et β∞ par lots | β de 0,814 ± 0,056 (1 an) à 0,822 ± 0,010 (50 ans), aucune différence appariée significative au-delà de 8 ans ; **β∞ par lots 0,8247 ± 0,0118** (99 lots de 4 ans, autocorrélation −0,002), écart aux réplications à 50 ans +0,0028 ± 0,0154 ; exposant hors transitoire 1,028 [0,976 ; 1,084] ; ruptures 17,5 % des heures ouvrées | — | `convergence_horizon.py --parc-plein deroutement --lots-annees 400` | étape 12 | 20260924 | 20 ; 400 ans par lots | exo. | calculé | règles R1-R3 de `docs/precision_offre_perdue.md`, écrites avant le calcul : « β converge », « pertes », « régime stationnaire avec pertes ». **Mécanisme de portée, pas une description du site** |
| M2g | Offre perdue : β (16 ans après 4 d'échauffement) quand les deux capacités sont multipliées par f = 0,5 / 1 / 2 / 4, stock initial à la même fraction | déroutement : 0,623 / 0,828 / 0,915 / 0,960 (± 0,010 à 0,015) ; différences appariées +0,205 ± 0,007, +0,087 ± 0,006, +0,044 ± 0,006, toutes significatives → **levier** ; pente de log(1 − β) contre log f −1,07 (−1 attendu pour un brownien réfléchi aux deux bornes) ; dérouté 38,2 / 17,8 / 9,0 / 4,8 % de la demande ; bilan (dérouté − manque) / demande +0,6 ± 2,9 % → conforme. Attente (contraste) : 0,9737 / 0,9737 / 0,9740 / 0,9759, seule la dernière différence significative (+0,0020 ± 0,0016) | — | `offre_perdue.py --processus 8` | étape 12 | 20260924 | 20 | exo. | calculé | règles R4-R5 ; en attente, la fenêtre de 16 ans reste un transitoire et f y relève aussi le stock initial (limite 0) : le +0,0020 à f = 4 est un cadeau de stock initial, pas un effet de capacité démontré |
| M3 | β∞ approvisionnement, baseline endogène | 0,9867 | ± 0,0012 | `convergence_horizon.py` | v0.2 (92d2fe6) | 20260924 | 400 ans par lots | C p | calculé | **recalculé** : identique ; s = 30 j fixé par hypothèse |
| M3b | β endogène selon l'horizon (1 / 2 / 4 / 8 / 16 / 32 / 50 ans), même protocole que M2c | 0,991 / 0,988 / 0,987 / 0,988 / 0,988 / 0,987 / 0,987 | ± 0,005 / 0,005 / 0,003 / 0,002 / 0,002 / 0,001 / 0,001 | `convergence_horizon.py` | v0.2 | 20260924 | 20, une trajectoire par réplication lue à tous les horizons | C p | calculé | aucune différence appariée significative au-delà de 8 ans ; accord avec les lots à 50 ans ; exposant hors transitoire (T ≥ 8 ans) 1,048 [0,952 ; 1,134] |
| M4 | β∞ approvisionnement, phase 2 endogène | 0,9912 | ± 0,0008 | `convergence_horizon.py` | 92d2fe6 | 20260924 | 400 ans par lots | C p | calculé | l'ordre phase 2 > baseline tient aux dépassements (M5) |
| M5 | β approvisionnement, dépassements permis → interdits, et différence appariée « interdits − permis » | phase 2 : 0,9912 → 0,9753, −0,0159 ; baseline : 0,9882 → 0,9863, −0,0020 | phase 2 : ± 0,0003 / ± 0,0006, différence ± 0,0005 ; baseline : ± 0,0004 / ± 0,0005, différence ± 0,0003 | `depassements.py` | v0.2 | 20260924 | 200 × 16 ans (4 d'échauffement), appariées | C p/i | calculé | **recalculé** par l'option `simulation.depassements_autorises` ; remplace 0,9917 → 0,9749 (phase 2) et 0,9893 → 0,9878 (baseline), mesurés à l'étape 1 par un script de substitution sur 12 graines × 20 ans depuis le démarrage ; le classement phase 2 > baseline ne tient qu'avec dépassements |
| M6 | Coût total à s = 30 j, phase 2 (arrêts + surestaries + portage) | 4,90 M USD/an (p) ; 7,03 (i) | ± 0,13 ; ± 0,26 | `politique_commande.py` | 712d0e5 | 20260924 | 16 × 16 ans | C p/i | calculé | coûts non sourcés |
| M7 | Asymétrie de la courbe de coût en s, baseline | 15 j trop bas : +10,8 M ; 30 j trop haut : +3,0 M USD/an | — | `politique_commande.py` | 712d0e5 | 20260924 | 16 | C p | calculé | coûts non sourcés |
| M8 | Effet des arrêts discrets sur β approvisionnement | −1,3 à −2,1 points | — | `effet_arrets.py` | 5d741e7 | 20260924 | 16 | C→D | calculé | discret = borne haute de l'irrégularité |
| M9 | Effet des arrêts discrets sur le coût total | +0,9 (baseline) ; +1,8 à +2,3 (phase 2) M USD/an | — | `effet_arrets.py` | 5d741e7 | 20260924 | 16 | C→D | calculé | coûts non sourcés |
| M10 | Second poste, effet sur β (stockage de base) | +0,005 / +0,007 / +0,021 / +0,058 point | ± 0,002 / 0,002 / 0,005 / 0,014 | `factoriel_endogene.py` | v0.1 (étape 6 : 181c52a) | 20260924 | 200 × 16 ans | C p / C i / D p / D i | calculé | **régénéré** : inchangé ; significatif mais négligeable |
| M11 | Second poste, effet sur les surestaries (stockage de base) | −1,96 / −2,87 / −2,77 / −3,56 M USD/an | ± 0,02 / 0,02 / 0,02 / 0,03 | `factoriel_endogene.py` | v0.1 | 20260924 | 200 | C p / C i / D p / D i | calculé | surestaries en borne haute ; C i : −2,88 publié, −2,875 → arrondi |
| M12 | Second poste, effet sur le coût total (stockage de base) | −1,61 / −2,37 / −2,35 / −3,03 M USD/an | ± 0,01 / 0,02 / 0,02 / 0,03 | `factoriel_endogene.py` | v0.1 | 20260924 | 200 | C p / C i / D p / D i | calculé | gain **brut** : ni investissement ni exploitation du quai ; poste 2 non observé |
| M13 | Stockage haut, effet sur β (1 poste) | −0,007 / −0,007 / −0,020 / −0,022 point | ± 0,011 / 0,006 / 0,013 / 0,024 | `factoriel_endogene.py` | v0.1 | 20260924 | 200 | C p / C i / D p / D i | calculé | capacités `inconnu` ; le stockage ne sert pas la production |
| M14 | Coût total, case de base (1 poste, stockage de base) | 4,96 / 6,53 / 6,46 / 8,43 M USD/an | — | `factoriel_endogene.py` | v0.1 | 20260924 | 200 | C p / C i / D p / D i | calculé | coûts non sourcés |
| M15 | Règle s\*(cv_delai) : s optimal de cv = 0,10 à 0,60 | C p 27,5→35,2 ; C i 27,5→44,4 ; D p 31,7→36,1 ; D i 31,7→44,8 j | — | `point_de_commande_adaptatif.py` | e12ad9a | 20260924 | **40** par point | 4 variantes | calculé | 40 réplications ; grille de s au pas de la grille ; coûts non sourcés |
| M16 | Politique (b) « rythme moyen » : part des ruptures dues aux arrêts récupérée | 20 % (p) ; 25 % (i) | [17 ; 23] ; [23 ; 28] | `politique_arrets.py` | e12ad9a | 20260924 | 200 | D p / D i | calculé | coûte +1,32 ± 0,07 et +1,03 ± 0,08 M USD/an : hypothèse « l'essentiel à coût nul » infirmée |
| M17 | Politique (c) « date de reprise » : part récupérée | 8 % | — | `politique_arrets.py` | e12ad9a | 20260924 | 200 | D p / D i | calculé | coût +0,05 / −0,03 M USD/an |
| M18 | Risque relatif de rupture dans les 22 j suivant une reprise du four | 0,20 (p) ; 0,30 (i) | [0,16 ; 0,26] ; [0,27 ; 0,35] | `attribution_ruptures.py` | fffc2b9 | 20260924 | 200 | D p / D i | calculé | « pleine cadence après la reprise » infirmée |
| M19 | Épisodes de rupture précédés d'un retard au-delà du 90e centile | 98 / 98 / 89 / 85 % (21-23 % des instants quelconques) | RR ≈ 3,9 à 4,4 | `attribution_ruptures.py` | fffc2b9 | 20260924 | 200 | C p / C i / D p / D i | calculé | une attribution, pas une causalité démontrée |
| M20 | Épisodes de rupture par an | 0,15 / 0,85 / 2,50 / 5,42 | — | `attribution_ruptures.py` | fffc2b9 | 20260924 | 200 | C p / C i / D p / D i | calculé | s = 35 j |
| M21 | Point de commande au rythme de marche : part de l'écart continu–discret réduite (épisodes/an) | 100 % (p) ; 92 % (i) | [98 ; 103] ; [88 ; 94] bootstrap | `rythme_de_marche.py` | v0.1 | 20260924 | 200 | D p / D i | calculé | en tonnes, identique à s = 41,2 j de consommation moyenne au lieu de 35 : coûte +89 / +82 kt de stock et +1,64 ± 0,03 / +0,74 ± 0,06 M USD/an face à D ; C et D repris des étapes 7-8, D′ seul simulé |
| M22 | Point de commande au rythme de marche : part de l'écart réduite (heures de rupture) | 109 % (p) ; 122 % (i) | [108 ; 111] ; [119 ; 124] bootstrap | `rythme_de_marche.py` | v0.1 | 20260924 | 200 | D p / D i | calculé | > 100 % : D′ porte plus de stock que la référence continue ; même réserve que M21 |
| M23 | s pour tenir β = 98 %, D i, cv = 0,6 | 58,7 j, 23,4 M USD/an | [57,7 ; 59,8] j | `regle_service.py` | fffc2b9 | 20260924 | **40** | D i | calculé | contre s\* = 44,8 j (93,3 %, 19,2 M) ; β = 99 % hors domaine (> 60 j) |
| M24 | Sensibilité de s\* aux prix ± 50 % | 1-3 j (cv 0,1) ; 10-11 j (cv 0,6, i) | — | `regle_service.py` | fffc2b9 | 20260924 | 40 | 4 variantes | calculé | autant que l'écart des cibles 98/99 % |

## 4. Chiffre appliqué au site (distribution sur 500 tirages)

Méthode de propagation : chaque tirage prend un jeu de paramètres dans les fourchettes de
`assumptions.yaml` (capacités, délai, cv_delai, prix), une graine propre, et simule 16 ans
en régime stationnaire ; la plage est [q05 ; q95] des 500 tirages, valeur = médiane.

| ID | Chiffre | Valeur | Intervalle | Script | Commit | Graine | Rép. | Variante | Statut | Réserve |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | β de long terme, s fixe | 98,4 / 97,7 / 98,9 / 94,9 % | [96,0 ; 100,0] / [89,3 ; 100,0] / [97,2 ; 100,0] / [85,8 ; 100,0] | `chiffre_site_endogene.py` | 181c52a | 20260924 | 500 tirages | C p / C i / D p / D i | calculé | capacités `inconnu`, cv_delai non mesuré ; D = borne haute des arrêts |
| S2 | Enveloppe des quatre variantes, s fixe | β 85,8-100 % ; coût 3,2-22,1 M USD/an | — | `chiffre_site_endogene.py` | 181c52a | 20260924 | 500 | 4 variantes | calculé | coûts non sourcés |
| S3 | β de long terme, s adapté à cv_delai | 99,5 / 98,7 / 99,0 / 97,4 % | [98,8 ; 99,9] / [95,2 ; 99,9] / [97,7 ; 99,8] / [92,3 ; 99,7] | `chiffre_site_endogene.py --adaptatif` | e12ad9a | 20260924 | 500 | C p / C i / D p / D i | calculé | suppose cv_delai connu de l'exploitant ; règle M15 à 40 réplications |
| S4 | Coût total, s adapté | 5,8 / 9,1 / 7,6 / 11,7 M USD/an | [2,8 ; 7,5] / [2,9 ; 16,6] / [4,5 ; 9,9] / [4,7 ; 20,2] | `chiffre_site_endogene.py --adaptatif` | e12ad9a | 20260924 | 500 | C p / C i / D p / D i | calculé | coûts non sourcés |
| S5 | Part de la dispersion d'une année due à l'aléa (horizons appariés) | un tiers à deux tiers | — | `chiffre_site_endogene.py` | e12ad9a | 20260924 | 500 | 4 variantes | calculé | dépend de la largeur des fourchettes de paramètres |
| S6 | cv_delai mesurable sur la collecte (provisoire) | 0,028 | — | `etat_mesure_delai.py` | e12ad9a | — | 34 paires, 1 minerai | — | calculé | ne mesure pas le délai de commande ; inutilisable pour la plage |

## 5. Valeurs fixées par hypothèse (pas des résultats)

| ID | Paramètre | Valeur | Fourchette | Source | Statut |
| --- | --- | --- | --- | --- | --- |
| H1 | Délai d'approvisionnement moyen | 22 j | [15 ; 30] | ordre de grandeur de traversée | fixé par hypothèse (`estimé`) |
| H2 | cv_delai | 0,25 | [0,10 ; 0,60] | aucune | fixé par hypothèse (`estimé`) |
| H3 | Point de commande s | 30 j (C p) ; 35 j (C i, D p, D i) | [15 ; 60] | optimum de M6 | fixé par hypothèse (`estimé`) |
| H4 | Stockyard à pellets du port | 300 kt | [150 ; 600] kt | aucune | fixé par hypothèse (`inconnu`) |
| H5 | Stock de pellets de l'usine | 150 kt | [50 ; 300] kt | aucune | fixé par hypothèse (`inconnu`) |
| H6 | Coût d'une journée d'arrêt du DRI | 130 000 USD | [40 000 ; 230 000] | marges de fours chinois | fixé par hypothèse (`estimé`) |
| H7 | Surestaries | 1 250 USD/h | [400 ; 3 000] | aucune locale | fixé par hypothèse (`estimé`) |
| H8 | Prix des pellets | 140 USD/t | [100 ; 180] | aucune locale | fixé par hypothèse (`estimé`) |
| H9 | Taux de portage | 0,10 /an | [0,06 ; 0,15] | aucune locale | fixé par hypothèse (`estimé`) |
| H10 | Durée moyenne d'un arrêt discret du four | 7 j | [2 ; 30] | aucune ; 2 j écarté par V4 | fixé par hypothèse (`estimé`) |
| H11 | Gigue des arrivées planifiées (condition limite M2d, M2e) | ± 3 j | [0 ; 8] j | aucune ; valeur de travail de l'expérience | fixé par hypothèse (`estimé`) |

## 6. Paramètres de méthode (pas des résultats)

Des choix de méthode que le papier cite : relevés dans le code ou recalculés, pas recopiés.

| ID | Paramètre | Valeur | Où il est fixé | Vérification | Commit |
| --- | --- | --- | --- | --- | --- |
| P1 | Cadence de collecte de la situation portuaire | 3 par jour programmées (05:00, 13:00, 21:00 UTC) ; **2,91 par jour réalisées** (123 collectes du 2026-09-24 au 2026-11-05) | `.github/workflows/scrape.yml` (cron) | réalisée : calculée sur `data/raw/port_status/_manifest.csv` (GitHub retarde ou saute des créneaux) | v0.2 |
| P2 | Codes d'anomalie de la reconstruction des escales | 13 | `ANOMALY_CODES`, `corridor.transform.build_escales` | `len(ANOMALY_CODES)` | v0.2 |
| P3 | Bande de la règle de verdict de la validation | quantiles 5 % et 95 % de la distribution simulée | `QUANTILES_DU_VERDICT = (0.05, 0.95)`, `scripts/validation_arrets.py` | relu dans le code | v0.2 |
| P4 | Protocole de régime stationnaire | 4 ans d'échauffement, 16 ans mesurés | `ECHAUFFEMENT_STATIONNAIRE_ANS`, `FENETRE_STATIONNAIRE_ANS`, `corridor.sim.run` | relu dans le code | v0.2 |
| P5 | Taille de commande de la politique (s, Q) | Q = 1 navire ; commandes répétées tant que la position reste sous s | boucle de commande, `corridor.sim.model` (`while self.position_de_stock() … < seuil`) | relu dans le code | v0.2 |
| P6 | Règle du pré-enregistrement | fenêtre de 182 j, délai d'observation 30 j ; trois statistiques (N, W, CA2) ; risque global 5 % réparti par Bonferroni ; réfuté seulement si une statistique sort des bandes des quatre variantes ; non concluant sous 80 % de couverture ou au-delà d'un trou de 72 h | `DUREE_FENETRE_J`, `DELAI_OBSERVATION_J`, `ALPHA_GLOBAL`, `COUVERTURE_MIN`, `TROU_MAX_H`, `scripts/preenregistrement.py` | relu dans le code figé (`prereg-v1`) | prereg-v1 |

## 7. Littérature (pas des résultats du projet)

Constats d'une revue de la littérature : décomptes sur un codage, pas des sorties de script.

| ID | Objet | Valeur | Source | Vérification | Commit |
| --- | --- | --- | --- | --- | --- |
| L1 | Revue **ciblée, non systématique** des modèles publiés où des navires approvisionnent un stock (ou y chargent) : processus d'arrivée, calage, horizon, boucle stock → arrivées | 15 modèles ; arrivées R (processus aléatoire ajusté) 7, P (calendrier ou rejeu) 3, S (pilotées par le stock) 5 dont 2 en variante ; horizon d'environ un an dans 6 des 8 cas où il est déclaré ; 0 vérification de régime stationnaire rapportée ; 1 transitoire initial d'environ 3 000 h non retiré (n° 11) ; 4 modèles dans la configuration de la proposition (n° 2, 3, 4, 8) ; 6 classés sur résumé ou extrait | [`docs/revue_ciblee.md`](revue_ciblee.md), sections 3 et 4 | recherche du 2026-12-13, un seul codeur | — |

## Ce que ce tableau ne contient pas

Les résultats antérieurs à l'étape 0 qui dépendent de l'axe τ (frontière de service, H4,
métamodèle, frontière directe, gain du stockage du plan factoriel exogène) sont **invalidés**
par la limite 0 et n'entrent pas dans l'article. Ils restent dans le README, marqués comme
tels.
