# Chaque nombre du papier, et d'où il vient

Correspondance entre les nombres de `paper/main.tex` (texte, tableau, légendes) et de
`paper/figures/structure.tex` d'une part, et les lignes de
[`docs/results_summary.md`](../docs/results_summary.md) d'autre part (étiquette
`v0.2-resultats`). Les identifiants (O1, V4, M12, P3…) sont ceux de ce tableau. Les nombres de
pure notation mathématique (exposant 1/2, indices, constantes de la démonstration) et les
coordonnées TikZ ne sont pas listés.

**État : tous les nombres ont une ligne correspondante. Aucun n'est sans correspondance.**

✅ = la valeur figure dans la ligne citée (arrondie au nombre de décimales du papier quand
c'est précisé).

## Littérature citée

| Nombre | Source | Statut |
| --- | --- | --- |
| « more than fivefold » (surestarie selon la loi d'arrivée ajustée) | rodrigues2016, commentaire de `paper/refs.bib` : rapport de 1 à 5,7 | écrit en toutes lettres ; chiffre de la littérature, pas un résultat du projet |
| revue ciblée : 15 modèles ; 7 R, 3 P, 5 S dont 2 en variante ; « about one year in 6 of 8 cases » ; aucune vérification de régime stationnaire ; « about 3000 h » ; 4 dans la configuration ; 6 sur résumé ou extrait | L1 ; `docs/revue_ciblee.md`, sections 3, 4 et 7 | ✅ ; décomptes d'un codage à un seul lecteur |
| Tableau I (revue) : codes R/P/S, calage, horizons (1 y, 13 mo, 3 runs, 1 run, 50-y life), boucle, exposition | `docs/revue_ciblee.md`, section 3 (colonnes condensées) | ✅ ; « 2020 » (rapport ERIA, note du tableau) est une date |

## Résumé (abstract)

Texte du porteur du projet (étape 13), repris mot pour mot ; chaque nombre vérifié le 2026-12-14.

| Nombre dans le papier | Ligne | Statut |
| --- | --- | --- |
| « a year or so », « a one-year value » | M2c (β à 1 an) ; L1 (horizon d'environ un an) | ✅ (ordre de grandeur) |
| « 15 published models, 4 combine such arrivals with a finite buffer stock », aucune vérification « of the texts we could read » | L1 | ✅ |
| « a transient of several points » (renouvellement) ; « fast » (planifiées) | M2c ; M2d | ✅ (ordres de grandeur, sans nombre) |
| « only in the second case does storage become a lever » (offre perdue) | M2g ; M1 (stockage sans effet, navires en attente) et M13 (stockage sans effet sur β, endogène) | ✅ |
| exponent 0.492 [0.367; 0.599] | M2b (« once the initial stock is removed » : à stock initial nul) | ✅ |
| service level 0.858 at one year → 0.971 at fifty | M2c | ✅ |
| « twelvefold storage increase », < 0.002 % | M1 | ✅ |
| (s, Q) restores a stationary service level | M3, M4 | ✅ (sans nombre) |

## 1. Introduction

| Nombre | Ligne | Statut |
| --- | --- | --- |
| « 15 published models », « in 4 of them » | L1 | ✅ |

## 2. Reconstructing vessel calls

| Nombre | Ligne | Statut |
| --- | --- | --- |
| collecte « three times a day » | P1 (cadence programmée ; 2,91 par jour réalisées) | ✅ |
| 13 anomaly codes | P2 | ✅ |
| 24 000 t/day, 3 calls, one berth, one size | O2 | ✅ |
| 183.2 h | O3 | ✅ |
| 159.4 h | O4 | ✅ |
| 13 bulk carriers, 6 of 8 pairs, 75 % [41; 93] %, all 8 at different berths, 5 of 8 different cargo | O5 | ✅ |
| announced about 1.5 days ahead | O6 (réserve) | ✅ |
| mean lead time 22 days | H1 | ✅ |
| coefficient of variation 0.028 | S6 | ✅ |
| 2 of 148 pairs, 1 % [0; 5] %, 18 bulk carriers | O6 | ✅ |
| 0.83 [0.21; 1.73], 16 quarters ; 0.45 without one quarter | O1 | ✅ |

## 3. The trap

| Nombre | Ligne | Statut |
| --- | --- | --- |
| replicated 20 times | M2, M2b, M2c (Rép.) | ✅ |
| horizons from 1 to 50 years | M2c | ✅ |
| p = 0.578 [0.434; 0.718] **with** the nominal initial stock | M2 | ✅ |
| p = 0.492 [0.367; 0.599] **with zero** initial stock | M2b | ✅ |
| 0.858 at one year, 0.971 at fifty years | M2c | ✅ |
| capacities × 12, < 0.002 %, horizons 1, 4, 12 years | M1 | ✅ |
| condition limite : delay uniform on ± 3 days | H11, M2d | ✅ |
| losses 0.03–0.04 %, no significant paired difference beyond 8 years | M2d | ✅ |
| batch means over 400 years 0.9999 ± 0.0001, above the 50-year replications | M2d | ✅ |
| constant sizes : no stock-out at any horizon | M2e | ✅ |
| cas (d), offre perdue : same 20 replications, no significant paired difference beyond 8 years, batch means over 400 years β∞ = 0.8247 ± 0.0118, agreement with the 50-year replications, exponent 1.028 [0.976; 1.084] | M2f | ✅ |
| capacities × 0.5 / 1 / 2 / 4 → β = 0.623 / 0.828 / 0.915 / 0.960 ; 16 years after a 4-year warm-up ; all differences significant ; slope −1.07 (−1 predicted) ; waiting vessels 0.9737 to 0.9759 | M2g ; P4 (protocole) | ✅ |
| proposition (d) : taux de perte σ²/(2K), 1 − β∞ ≈ σ²/(2Kd), pente −1 ; « measures at −1.07 » | — ; M2g | notation (résultat connu, harrison1985) ; −1,07 : ✅ M2g |
| [gross2008, Sect. 5.2] | table des matières de la 4e édition publiée par J. Shortle (mason.gmu.edu/~jshortle/toc.html), lue le 2026-12-14 : « 5.2 General Service, Multiserver (M/G/c/., M/G/Infinity) » | numéro de section, pas un nombre du projet |
| Fig. 1 : same 20 paired replications per model, 95 % intervals, 400-year run | M2c, M3b (Rép.), M3 (400 ans par lots), en-tête (IC 95 %) | ✅ ; la figure trace les sept valeurs de M2c et de M3b et la bande de M3, lues dans `data/sim/convergence_horizon_baseline.json` et `…_baseline_endogene.json` ; courbe grise (arrivées planifiées) : M2d, lue dans `…_baseline_planifie.json` |

## 4. The corrective model

| Nombre | Ligne | Statut |
| --- | --- | --- |
| Q = one vessel, repeated until the position is back at or above s (texte et Fig. 2) | P5 | ✅ |
| lead time 22 days [15; 30] | H1 | ✅ |
| cv 0.25 [0.10; 0.60] | H2 | ✅ |
| reorder point 30 or 35 days, [15; 60] | H3 | ✅ |
| outages 7 days [2; 30] | H10 | ✅ |
| Pollaczek–Khinchine : 200 runs × 8 years, 37.96 ± 1.40 h vs 38.53 h | V1 | ✅ |
| continuous : 8 seeds × 100 years, median 0.067–0.089 vs 0.83, P(I ≥ 0.45) = 0 | V2 | ✅ |
| within-year CV² 0.174 vs [0.006; 0.032] | V3 | ✅ |
| 2023–2025 : 118 of 126, 4 seeds × 60 years, 2-day outages rejected | V4, H10 | ✅ |
| simulated 5–95 % band (texte, tableau II, légende de la Fig. 3) | P3 | ✅ |
| 2022–2025 : 15 of 126, all at 30 days | V6 | ✅ |
| prospective test : 182-day window, three statistics, global risk 5 %, bands of all four variants | P6 | ✅ |
| rule refutes 1.6 to 2.8 % (model true), 64 to 66 % (exogenous Poisson) ; does not discriminate the four variants | V7 | ✅ |
| descriptive check, outside the window : 4 arrivals, mean wait 74.1 h, above the bands of all four variants ; two vessels 45 minutes apart | O7 | ✅ |
| 18, 19, 21, 21, 21 of 21 at cv 0.10, 0.25, 0.40, 0.50, 0.60 | V5 | ✅ |
| warm-up 4 years, measured over 16 | P4 | ✅ |
| 95 % intervals | en-tête du tableau (« IC 95 % ») | ✅ |
| Fig. 3 : cv 0.25, three storage levels, 2023–2025 | V5, H2, V4 | ✅ |

## 5. Results

| Nombre | Ligne | Statut |
| --- | --- | --- |
| endogenous β between 0.987 and 0.991 at every horizon | M3b | ✅ (min 0,987, max 0,991) |
| no significant paired difference beyond 8 years | M3b (réserve) | ✅ |
| exponent 1.048 [0.952; 1.134], fitted on horizons **of 8 years and more** (endogène) | M3b (réserve) | ✅ |
| batch means over 400 years, 0.9867 ± 0.0012, 0.9912 ± 0.0008 | M3, M4 | ✅ |
| 200 paired replications ; expansion 0.9912 ± 0.0003 → 0.9753 ± 0.0006, difference −0.0159 ± 0.0005 ; current 0.9882 ± 0.0004 → 0.9863 ± 0.0005, difference −0.0020 ± 0.0003 | M5 | ✅ (recalculé par `depassements.py`) |
| 2 × 2 design, 200 paired replications of 16 years, four variants | M10–M14 | ✅ |
| storage : −0.007 to −0.022 points | M13 | ✅ |
| second berth : +0.005 to +0.058 points | M10 | ✅ |
| demurrage −1.96 to −3.56 M USD/year | M11 | ✅ (avec la mention coûts non sourcés, surestaries en borne haute) |
| total −1.61 to −3.03 M USD/year | M12 | ✅ (même mention) |
| base-case total 4.96 to 8.43 M USD/year | M14 | ✅ (même mention) |
| discrete outages −1.3 to −2.1 points | M8 | ✅ |
| 0.15, 0.85, 2.50, 5.42 episodes per year | M20 | ✅ |
| relative risk 0.20 and 0.30, 22 days after a restart | M18 | ✅ |
| delay beyond 90th percentile precedes 85 to 98 %, vs 21 to 23 % | M19 | ✅ |
| full-rate reorder point closes 100 % and 92 %, adds 89 and 82 kt | M21 | ✅ |
| s\* 27.5 → 44.4 (Ci), 31.7 → 44.8 (Di), 27.5 → 35.2 (Cp), 31.7 → 36.1 (Dp), cv 0.10 → 0.60 | M15 | ✅ |
| 500 draws ; 5th percentile 85.8 % to 97.2 % (fixed s) | S1 | ✅ (q05 des quatre variantes : 96.0 / 89.3 / 97.2 / 85.8) |
| 5th percentile 92.3 % to 98.8 % (adapted s) | S3 | ✅ (q05 : 98.8 / 95.2 / 97.7 / 92.3) |
| Fig. 4 : 200 replications, 16 years, 95 % intervals | M10–M13 | ✅ ; la figure trace les 6 effets × 3 indicateurs × 4 variantes de `data/sim/factoriel_endogene.json`, dont les valeurs publiées sont M10–M13 ; les effets « both levers » et « interaction » sont tracés sans être cités dans le texte |

## 6. Limitations and conclusion

| Nombre | Ligne | Statut |
| --- | --- | --- |
| unloading rate on 3 calls | O2 | ✅ |

## Déclarations

| Nombre | Statut |
| --- | --- |
| tag `v0.2-resultats` | nom d'étiquette git, pas un résultat |

## Les deux exposants du modèle exogène

Ils ne sont jamais cités sans leur condition : **0.578** [0.434; 0.718] *avec* le stock
initial nominal (M2), **0.492** [0.367; 0.599] *à stock initial nul* (M2b). Le résumé ne cite
que le second, avec « once the initial stock is removed » ; la section 3.2 cite les deux, avec
« with the nominal initial stock » et « with zero initial stock », et dit pourquoi le second
décrit la marche elle-même. L'exposant **1.048** de la section 5.1 est celui du modèle
*endogène*, sur les horizons de 8 ans et plus.
