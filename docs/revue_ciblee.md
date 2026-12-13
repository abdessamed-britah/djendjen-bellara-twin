# Revue ciblée : comment les modèles publiés génèrent les arrivées de navires

Date de la recherche : 13 décembre 2026. Revue **ciblée, non systématique**.

## Résultat en une phrase

Sur 15 modèles publiés de terminaux et de chaînes d'approvisionnement par navire, 7 génèrent les arrivées par un processus aléatoire ajusté, l'horizon déclaré est d'environ un an dans 6 des 8 cas où il est indiqué, et aucun des textes lus ne rapporte une vérification de l'existence d'un régime stationnaire. Quatre combinent des arrivées exogènes calées sur la demande ou la production avec un stock tampon fini, la configuration que couvre la proposition du papier.

## 1. Question

Les modèles publiés de simulation de terminaux et de corridors port-usine :

1. génèrent-ils les arrivées de navires de façon exogène (processus aléatoire ou calendrier) ou en fonction du stock ?
2. calent-ils ce processus sur la demande ou la production ?
3. lisent-ils un indicateur de service ou de stock à un horizon fini sans vérifier qu'un régime stationnaire existe ?

## 2. Protocole

- **Sources.** Archive en accès libre de la Winter Simulation Conference (informs-sim.org), puis recherche générale vers les revues (*Simulation Modelling Practice and Theory*, *Interfaces*, *Production Planning & Control*, *Promet*, *Pesquisa Operacional*, WIT Transactions) et la littérature grise industrielle.
- **Requêtes.** Terminal vraquier et parc ; terminal GNL et réservoirs ; centrale à charbon importé ; raffinerie et pétrole brut ; aciérie et matières premières ; raffinerie d'alumine et bauxite ; politiques d'approvisionnement par navire.
- **Inclusion.** Un modèle de simulation où des navires approvisionnent un stock, ou sont chargés depuis un stock, et dont le texte accessible permet de dire au moins comment les arrivées sont générées. Deux exceptions gardées volontairement (n° 13 et 14) parce que leur silence est lui-même un constat.
- **Exclus.** Modèles de terminaux à conteneurs, et travaux purement d'optimisation sans simulation (routage maritime avec stocks, cité à part dans le papier).
- **Limites.** Voir la section 6. Pour plusieurs papiers, seul un résumé ou un extrait était accessible : la colonne correspondante porte alors « n.d. » (non déterminable), jamais une supposition.

### Grille de codage

| Code | Arrivées |
| --- | --- |
| R | Exogènes, processus aléatoire ajusté (Poisson, loi ajustée, Poisson non homogène) |
| P | Exogènes, calendrier fixe, avec ou sans retard aléatoire, ou rejeu de données |
| S | Pilotées par le stock (seuil, point de commande, planification sur stock prévu) |
| n.d. | Non déterminable dans le texte accessible |

## 3. Tableau

| n° | Référence | Système | Arrivées | Calées sur demande ou production | Horizon, répétitions, stationnarité | Boucle stock → arrivées | Indicateur publié | Exposition au piège |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | van Asperen et al. 2003, WSC | Usine chimique, port de Rotterdam ; réservoirs de matières et de produits | Compare S, P (équidistantes) et R (Poisson) | Volumes annuels du cas | n.d. dans le texte lu | Oui pour la variante S | Attente des navires, étendue du stock | Prédécesseur direct : constate que l'étendue du stock est non bornée sous Poisson |
| 2 | Fioroni et al. 2010, WSC | Port d'export de minerai (Porto do Açu) | R : inter-arrivées exponentielles dont la moyenne vient du plan | Oui : le volume total doit égaler le plan de production | n.d. dans l'extrait lu | Non | Production et expédition, niveau du parc, occupation | **Forte** (côté export : le parc dérive) ; à confirmer sur le texte intégral |
| 3 | Anauate et al. 2019, WSC | Terminal vraquier brésilien (export de minerai, import de charbon) | R : lois ajustées sur l'historique | n.d. | 1 an ; ni répétitions ni chauffe mentionnées | Non (le parc conditionne l'accostage, pas les arrivées) | Taux de service (part de la demande servie), files | **Possible** : taux de service lu à un an sous arrivées exogènes |
| 4 | Rodrigues et Rangel 2016, *Pesquisa Operacional* | Terminal d'export de minerai | R : Pearson 6 (et exponentielle, Erlang, Weibull) ajustées sur 2 518 arrivées | Entrée annuelle de minerai fixée | 13 mois, 3 répétitions, sans chauffe | Non | Surestaries, occupation, file, délai | **Possible** : le délai dépend de la disponibilité du produit au parc |
| 5 | van Vianen et al. 2014, SMPT | Terminal vraquier, dimensionnement du parc (cas d'import) | R : inter-arrivées et tailles stochastiques, durées de stockage tirées | Débit annuel | n.d. (résumé seul) | Non | Taille de parc requise | Faible si chaque lot repart après une durée de séjour tirée (précision 1) |
| 6 | Cimpeanu et al. 2015, SMPT | Raffinerie d'alumine RUSAL Aughinish (export d'alumine, import de matières hors bauxite) | R : inter-arrivées ajustées par type de navire | n.d. | 365 jours, 7 500 à 15 000 simulations, sans chauffe | Non ; matière supposée toujours disponible | Production, surestaries, occupation des postes | Sans objet : aucun stock modélisé |
| 7 | Dundović et al. 2009, *Promet* | Terminal de réception de GNL | P : un méthanier tous les 6 jours, retard triangulaire de 0 à 24 h | Plan | 1 an (8 760 h), sans chauffe | Non | Retards de distribution de gaz, réservoir, poste | Faible : retards bornés, cas (c) de la proposition |
| 8 | Teucke et al. 2025, WSC | Hub d'import d'hydrogène, Brême | P fixe et déterministe, comparé à S (commande sous 50 % du stockage) | Oui : demande moyenne prévue | 1 an ; ni répétitions, ni chauffe, ni intervalles | Oui pour S | Stock minimum, moyen, maximum ; demande servie | **Forte** pour P : offre fixe et demande aléatoire (±25 %) forment une marche sans dérive ; le stock y touche zéro (lecture nôtre) |
| 9 | Kawakami et al. 2021, *Interfaces* | Matières premières de Nippon Steel | R : Poisson non homogène ajusté sur environ 10 ans ; loi gamma par usine | Données historiques | n.d. | Non ; stock de sécurité calculé par cycle | Stock de sécurité en jours, surestaries | Faible : pas de lecture d'un service de long terme |
| 10 | Seong et Suh, PPC | Approvisionnement en matières d'une aciérie | Calendrier issu d'un modèle d'ordonnancement des navires | Plan | n.d. (résumé) | Oui, par la planification sur stock prévu | Stocks futurs au parc | Faible : arrivées planifiées par le stock |
| 11 | Anderson et al. 2003, WSC | Barges de carburant, rivière Ohio | S : point de commande | Sans objet | Démarrage à stock nul ; transitoire d'environ 3 000 h, sans chauffe formelle | Oui | Nombre de ruptures | Autre biais : transitoire initial non retiré |
| 12 | Tikasz et al. 2015, ICSOBA | Alumine, fonderie Alba (Bahreïn) | P : rejeu des arrivées de 2012, plus des navires ajoutés | Demande accrue du scénario | n.d. | Non | Silos, files, surestaries | n.d. |
| 13 | Sánchez et al. 2005, WIT | Charbon importé, centrale de Lázaro Cárdenas | n.d. (résumé) | 9,5 Mt/an, consommation journalière de la centrale | Vie utile de 50 ans considérée | n.d. | Nombre et taille des postes, stockage | **À lire en priorité** : horizon long et arrivées calées sur la consommation |
| 14 | Kumano et Yamamoto 2024, WSC | Logistique des matières, JFE Steel | n.d. | n.d. | n.d. ; « retour à l'état stationnaire en 11 jours » après une semaine de mauvais temps | n.d. | Couverture de la demande, stock des trémies | n.d. : illustre le sous-signalement |
| 15 | ERIA 2020, rapport | Livraisons de GNL, Indonésie | S : méthanier appelé à un seuil de stock | Sans objet | 1 an | Oui | Livraisons | Faible (littérature grise) |

## 4. Constats

1. **Le processus d'arrivée est presque toujours exogène.** 7 modèles sur 15 utilisent un processus aléatoire ajusté, 3 un calendrier ou un rejeu. Seuls 5 font dépendre les arrivées du stock, dont 2 comme variante de comparaison (n° 1 et 8).
2. **L'horizon est court, et sa justification n'est pas donnée.** Quand il est déclaré, il vaut environ un an dans 6 cas sur 8 (1 an ou 13 mois). Une exception : la vie utile de 50 ans du n° 13.
3. **Aucune vérification du régime stationnaire n'est rapportée** dans les textes lus : ni chauffe justifiée, ni tracé d'un indicateur contre l'horizon. Le n° 11 signale même un transitoire initial de 3 000 h sans le retirer.
4. **Quatre modèles sont dans la configuration de la proposition** (n° 2, 3, 4 et 8) : arrivées exogènes calées sur la demande ou la production, et un stock tampon fini. Le n° 13 pourrait en être un cinquième, avec un horizon de 50 ans, mais son texte intégral reste à lire.
5. **Le prédécesseur direct est le n° 1**, qui a déjà constaté l'étendue non bornée du stock sous Poisson. Le n° 8, présenté à WSC 2025, refait la comparaison entre offre fixe et offre pilotée par le stock sur un horizon d'un an, sans répétitions. C'est l'exemple le plus récent que le problème n'est pas résolu dans la pratique.
6. **Le sous-signalement est en lui-même un constat.** Deux modèles sur 15 ne disent pas comment les arrivées sont générées, et 7 ne disent pas sur quel horizon ils mesurent.

## 5. Deux précisions de portée pour le papier

Ce sont des déductions de ma part, appuyées sur la théorie des stocks, à vérifier avant d'être écrites comme résultats.

**Précision 1 : les terminaux à durée de séjour.** Si chaque lot quitte le parc après une durée de séjour tirée au hasard (n° 5), le contenu du parc est celui d'une file à une infinité de serveurs, et il a un régime stationnaire. Le piège ne s'applique qu'à un consommateur à débit à peu près constant, comme une usine. C'est probablement pourquoi les études de terminaux ne le voient pas.

**Précision 2 : l'offre perdue.** Si l'offre excédentaire est perdue, par exemple parce que la mine s'arrête quand le parc est plein, la marche est réfléchie aux deux bornes. Elle a alors un régime stationnaire, avec des pertes aux deux extrémités (Harrison 1985, chapitre 2, réflexion bilatérale). La proposition suppose qu'aucune offre n'est perdue, puisque les navires attendent. Pour chaque modèle classé « forte » ou « possible », il faut vérifier sur le texte intégral laquelle des deux situations il représente.

## 6. Ce que cela change dans le papier

1. **Remplacer l'affirmation « choix courant » par le constat chiffré** de la section 4, avec le tableau en tableau du papier : WSC accepte 12 pages, donc il a sa place.
2. **Être juste envers ces travaux.** Pour une simulation à horizon fixé (« que se passera-t-il l'an prochain ? »), un horizon d'un an est légitime. Le piège ne mord que si ce chiffre est lu comme un niveau de service de long terme, ou sert à dimensionner un stockage. La plupart de ces modèles répondaient à d'autres questions (attente, occupation des postes). Il faut l'écrire, sinon les auteurs cités, qui peuvent être relecteurs à WSC, liront une attaque injuste.
3. **Ajouter les deux précisions de la section 5** à la portée de la proposition, une fois vérifiées.
4. **Citer le n° 8 comme exemple récent**, en signalant que l'interprétation par la marche sans dérive est la nôtre, pas celle des auteurs.

## 7. Limites de la revue

- Revue ciblée, non systématique : 15 modèles, choisis par requêtes, sans protocole de sélection exhaustif ni second codeur.
- Pour 6 modèles, le classement repose sur un résumé ou un extrait (n° 5, 10, 12, 13, 14 et en partie 2). Les colonnes « n.d. » signifient « non trouvé dans le texte lu », pas « absent du papier ».
- Biais de langue et d'accès : surtout des textes en anglais et en accès libre.
- **Textes intégraux à lire avant soumission :** Fioroni et al. 2010 (horizon), Sánchez et al. 2005 (processus d'arrivée et horizon de 50 ans ; PDF gratuit sur WIT Press) et van Vianen et al. 2014 (sortie par durée de séjour ou non).

## 8. Journal de vérification des références

| Référence | Vérifiée sur | Champs non vérifiés |
| --- | --- | --- |
| van Asperen et al. 2003 | PDF des actes WSC (en-tête) | Aucun |
| Fioroni et al. 2010 | dblp (pages 1990-1997) et PDF WSC | Aucun |
| Anauate et al. 2019 | PDF des actes WSC | Pages |
| Rodrigues et Rangel 2016 | Page SciELO et notice DOAJ | Aucun |
| van Vianen et al. 2014 | Dépôt TU Delft et dblp | Aucun |
| Cimpeanu et al. 2015 | Dépôt WRAP (Warwick) et dépôt UCD | Aucun |
| Cimpeanu et al. 2017 | Dépôt Imperial College et dépôt UCD | Aucun |
| Dundović et al. 2009 | PDF Hrčak | DOI |
| Teucke et al. 2025 | PDF des actes WSC | Pages ou numéro d'article |
| Kawakami et al. 2021 | EconPapers et IDEAS (RePEc), page INFORMS | Aucun |
| Seong et Suh | Page de l'éditeur (DOI) | Volume, numéro, année : les sources divergent |
| Anderson et al. 2003 | PDF des actes WSC | Pages |
| Tikasz et al. 2015 | PDF ICSOBA | Aucun |
| Sánchez et al. 2005 | Page WIT Press | Pages |
| Kumano et Yamamoto 2024 | PDF des actes WSC | Pages ou numéro d'article |
| Fagerholt et al. 2023 | EconBiz et notice de bibliothèque | Aucun |
| Harrison 1985 | Catalogues TUM et Texas A&M | Sous-série Wiley omise volontairement |

Le rapport ERIA (n° 15) n'est pas dans le BibTeX : c'est de la littérature grise, à ne citer que si la place le permet.
