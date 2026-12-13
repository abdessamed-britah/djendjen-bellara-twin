# Précision de portée 2 : l'offre perdue — règles de décision

Écrites le 2026-12-14, **avant tout calcul** (commit séparé, antérieur au code de l'option et
au script). Source de la question : `docs/revue_ciblee.md`, section 5, précision 2.

## Question

La proposition du papier suppose qu'aucune offre n'est perdue : quand le parc est plein, le
navire attend en rade ou à quai, sans plafond. Si au contraire l'offre excédentaire est
**perdue**, la marche offre − demande est réfléchie aux deux bornes, et la théorie (Harrison
1985, ch. 2, réflexion bilatérale) lui donne un régime stationnaire, avec des pertes aux deux
extrémités. Le modèle le confirme-t-il, et la capacité de stockage redevient-elle un levier ?

## Le mécanisme simulé

Option `simulation.navires_si_parc_plein` : `attente` (défaut, modèle actuel, identique au bit
près) ou `deroutement`.

En `deroutement`, un navire qui arrive est **dérouté** si sa cargaison ne tient pas dans la
place libre du stockyard, **déduction faite de ce que les navires déjà présents (en rade, et
encore à bord à quai) doivent y décharger**. Il n'attend pas, n'occupe pas le poste, et sa
cargaison est perdue pour le corridor ; elle est comptée à part (navires et tonnes déroutés).
C'est une réservation de place, comme la politique `pull` des rames : la somme
stockyard + cargaisons au port reste sous la capacité du stockyard, ce qui place la barrière
haute. Le tirage des navires (intervalle, taille, cadence) se fait avant la décision et ne
consomme aucun aléa de plus : deux capacités voient la même suite de navires.

Bilan amont, étendu : engagé = déchargé + à flot + dérouté.

## Plan

- Scénario `baseline`, approvisionnement exogène, arrivées de Poisson (c_a² = 1), comme les
  lignes M2 et M2b de `docs/results_summary.md`.
- **Convergence** : `convergence_horizon.py --parc-plein deroutement`, les mêmes 20 graines
  (graine maîtresse 20260924), horizons 1, 2, 4, 8, 16, 32 et 50 ans, avec et sans stock
  initial, plus une réplication de 400 ans en moyennes par lots (4 ans écartés, lots de 4 ans).
- **Capacité** : les deux capacités (stockyard et usine) multipliées par f ∈ {0,5 ; 1 ; 2 ; 4},
  stock initial à la même fraction de la capacité, protocole stationnaire (4 ans
  d'échauffement, 16 ans mesurés), mêmes 20 graines, données appariées entre capacités. Les
  deux modes (`attente` et `deroutement`) sont joués sur la même grille.

## Règles, et les verdicts qu'elles autorisent

**R1 — régime stationnaire.** Verdict « β converge » de `convergence_horizon.py` : aucune
différence appariée de β significative entre horizons successifs au-delà de 8 ans
(critère 1), **et** accord entre les moyennes par lots et les réplications à 50 ans
(critère 3). Sinon : « pas de régime stationnaire démontré ».

**R2 — limite inférieure à 1.** La borne haute de l'IC 95 % de β∞ par lots est < 1. Sinon :
« pertes non démontrées ».

**R3 — forme du déficit (secondaire).** Exposant du déficit hors transitoire (T ≥ 8 ans) :
issue « régime stationnaire avec pertes » (IC contenant 1, excluant 0,5 et 0). Lu comme
confirmation, pas comme critère : c'est β qui juge (leçon de l'étape 1).

**R4 — bilan des deux barrières.** L'offre moyenne égale exactement la demande ; en régime
stationnaire, le stock étant borné, ce qui est perdu en haut (dérouté) doit égaler ce qui
manque en bas (pellets non consommés faute de stock), à la variation de stock près. Sur la
fenêtre de 16 ans, à f = 1 : l'IC 95 % apparié de (dérouté − manque) / demande de pellets
contient 0 → « bilan conforme » ; sinon « bilan non conforme », publié avec son écart.

**R5 — la capacité redevient-elle un levier ?** En `deroutement`, différences appariées de β
entre capacités successives (0,5 → 1, 1 → 2, 2 → 4) :
- toutes positives et significatives → « levier » ;
- certaines seulement → « levier partiel » ;
- aucune → « pas un levier ».
Le même calcul en `attente` sert de contraste. Attendu : aucune différence au-delà de
0,01 point, comme la limite 0, mais ce n'est pas une règle : ce mode n'a pas de régime
stationnaire, et la fenêtre de 16 ans y reste un transitoire.

**Attendu théorique (descriptif, pas une règle).** Pour un mouvement brownien sans dérive
réfléchi sur [0, b], le taux de perte en bas vaut σ²/(2b) : 1 − β devrait décroître à peu près
comme 1/f, soit une pente de −1 de log(1 − β) contre log f. La pente mesurée est publiée ; un
écart s'interpréterait par la granularité des navires (environ 140 kt pour une capacité de
quelques centaines de kt), sans être tranché.

## Ce que la réponse peut changer

Rien n'est écrit dans le papier avant le compte rendu au porteur du projet. Si R1, R2 et R5
donnent « β converge », « pertes » et « levier », la précision 2 se confirme : la proposition
ne vaut que si aucune offre n'est perdue, et un modèle qui déroute les navires a un régime
stationnaire où le stockage compte.
