# Lancement sur le compte démo MetaQuotes-Demo — autorisé pour Pilot 0.3.1 du 2026-11-16 au 2026-11-20 seulement

**AUTORISÉ PAR ÉCRIT LE 2026-11-09, ET SEULEMENT POUR :** le robot `ATO_Gold_Pilot_Demo` (Pilot 0.3.1 et correctif `c0425dbdb3000f4d`), le nouveau compte MetaQuotes-Demo, **du lundi 16 au vendredi 20 novembre 2026**, avec un plafond de 0,10 lot. Avant le 16 et après le 20, aucun ordre. Binaire à attacher : `ATO_Gold_Pilot_Demo.ex5`, sha256 `0b034b77d94df8f1ab48050048ec94dcf1d456b02580e1cbb0a27158632fa51c`. Procédure à suivre : `DEMO_ACCOUNT_SETUP.md` et `DEMO_PREFLIGHT.md`. Le texte ci-dessous décrit la préparation, faite.

Ce document et le correctif `demo/ATO_Gold_Pilot_demo.patch` préparent un éventuel lancement de **ATO Gold Pilot 0.3.1**, qui remplace `ATO_Gold_EA` pour cet usage. Le contrôle à faire avant toute session, avec le déroulement détaillé dans MT5, est dans `DEMO_PREFLIGHT.md`. **Ils n'autorisent aucun
ordre.** Tant que l'étape 2 n'a pas eu lieu :
- le robot du dépôt refuse de démarrer hors du testeur ;
- la règle 1 de `AGENTS.md` s'applique ;
- le correctif reste non appliqué et aucun binaire démo n'existe.

## 1. Conditions préalables, toutes vérifiables
| # | Condition | Preuve |
|---|---|---|
| 1 | Le robot a ouvert et clôturé des positions dans le testeur | `results/gold/pilot_base_2024.json` : 187 trades |
| 2 | Toutes les protections ont été vues en action | `run_pilot.py protections` et `restart` ; état réel : `python3 mt5/preflight_demo.py` |
| 3 | Version gelée, répétition unique en ticks réels sur 2025-05 → 2026-10 | `pilot_rehearsal_2025`, `pilot_rehearsal_2026` : 0 erreur d'exécution, **sur 0.3.0** ; 0.3.1 prend les mêmes trades sur 2023 et 2024 |
| 4 | Variante démo rejouée dans le testeur : mêmes trades que la version gelée | `run_pilot.py demo-replay` : copie temporaire, supprimée ensuite |
| 5 | Mots de passe du compte démo changés | votre confirmation : **à faire**, voir `docs/project/ASSAINISSEMENT_DEPOT.md` |

Ces conditions ne demandent pas que le robot soit rentable. Un robot non rentable peut être testé sur démo pour vérifier
son exécution, à condition que ce soit dit explicitement.

## 2. Validation humaine
**Vous seul** l'accordez, par écrit et pour une version précise. L'agent ne la déduit jamais d'une demande générale, ne la
reporte pas d'une version à l'autre, et n'attache lui-même aucun robot à un graphique.

## 3. Ce que change le correctif
| Élément | Version testeur (dépôt) | Variante démo |
|---|---|---|
| Où il démarre | testeur uniquement | testeur, ou compte de type démo **et** serveur `MetaQuotes-Demo` |
| Compte réel | refusé | **refusé**, au démarrage et avant chaque ordre |
| Validation | sans objet | `InpHumanApproval` = `VALIDE-DEMO-<version>-<AAAA.MM.JJ>`, **valable un jour** (date du serveur) ; expirée, aucune nouvelle entrée, mais une position ouverte reste gérée |
| Plafonds imposés | sans objet | risque ≤ 0,5 %, perte journalière ≤ 1 %, drawdown ≤ 10 %, 1 position, 2 entrées par jour, 0,10 lot, 4 pertes, spread, écart et durée |
| Stratégie et fichiers | libres | ceux qui ont été testés, sinon démarrage refusé |
| Injection de panne | possible | **refusée** |
| Redémarrage | état conservé si demandé | reprise d'état **obligatoire** (`InpResumeState`) ; pic, début de journée, pause et arrêt conservés ; le journal continue |
| Identifiants | aucun | aucun : le terminal utilise le compte qu'il connaît déjà |

Les tests `quant/tests/test_mt5_experts.py` échouent dès que le correctif est appliqué : c'est voulu. Les modifier sera un
acte conscient, à faire dans le même changement.

## 4. Lancement, après validation uniquement
1. Appliquer le correctif : `patch -p1 < mt5/demo/ATO_Gold_Pilot_demo.patch`.
2. Mettre à jour les tests et `AGENTS.md` pour enregistrer l'autorisation datée, puis compiler.
3. Rejouer la variante dans le testeur (condition 4).
4. Dans MT5, **vous** : vérifier le compte (démo, `MetaQuotes-Demo`), activer *Algo Trading* **d'abord**, attacher le robot à
   XAUUSD, saisir la validation du jour. Déroulement complet : `DEMO_PREFLIGHT.md`, section 8.
5. Vérifier le journal : une ligne `START`, aucun `HALT`.
6. Limites conseillées pour un premier essai : réglages par défaut, plafond de 0,10 lot, 5 jours ouvrés.

## 5. Arrêt d'urgence
Du plus rapide au plus complet :
1. **Bouton *Algo Trading*** dans MT5 : plus aucun nouvel ordre automatique. Les positions ouvertes restent ouvertes avec
   leurs stops.
2. **Fichier d'arrêt** : créer `ATO/EMERGENCY_STOP` dans les fichiers communs de MT5. En 5 secondes au plus, le robot écrit
   l'arrêt, clôture tout et s'arrête définitivement. Marché fermé, sans connexion ou *Algo Trading* coupé, la clôture attend.
3. **Clôture manuelle** des positions dans MT5, puis retrait du robot du graphique.

**Reprise après un arrêt** : seul un humain la décide, après relecture du journal, en supprimant `ATO/EMERGENCY_STOP` s'il existe
et le fichier d'état `ATO/gold_pilot_state.txt` des fichiers communs de MT5.

## 6. Suivi
- Chaque jour : journal, `EXEC_ERROR`, `REJECTED`, équité, écarts avec le testeur.
- **On arrête** dès qu'un ordre sort des limites, qu'une position n'a pas de stop, ou que le journal et l'historique du
  compte divergent.
- Le compte réel reste hors du périmètre : aucune variante ne l'accepte, et rien dans cette procédure n'y conduit.
