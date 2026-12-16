# PLAN REA (écrit avant tout run)
Seed maître: 90210 (SeedSequence, un enfant par tâche). Simulateur indépendant: sim.py (n'importe pas stats.py).
Porte: t_NW>=2.5 (Bartlett, lag floor(4(T/100)^(2/9)), choix à comparer à stats.py ensuite) ET DSR>=0.90,
SR*=sqrt(V)((1-g)Φ^-1(1-1/N)+gΦ^-1(1-1/(Ne))); G0: V=var observée des SR par jour; G1: V=1/T. SR par jour, DSR avec skew/kurt brutes.
Monde "faux gagnant" = vrai Sharpe net <=0 partout; gagnant faux = au moins 1 essai passe. T=1260.
Cellules faux-gagnant (>=1000 mondes, Wilson 95%): N=10/50/378/1532 iid normal; N=378: activité 10/5/2 %; AR(1) 0.1/0.2/0.3;
régimes de moyenne (commun, indépendant) ; régimes de volatilité (commun, indépendant); asymétrie négative q=1/250,1/750,1/1500; positive idem;
coûts dispersés (net<=0, meilleur à 0); t(3); corrélation commune rho=0.5.
Puissance: 1 essai de vrai Sharpe annuel s in {0.5,1,1.5,2,3}, autres nuls, N in {10,50,378,1532}, 300 mondes.
Règle: CONFIRMÉ si toutes les cellules faux-gagnant ont borne haute Wilson <=5 % (ou taux<=5%) et puissance(s=2,N=378)>=50 %.
CONFIRMÉ SOUS CONDITIONS si les cellules iid passent mais certaines cellules réalistes (hors périmètre iid) dépassent 5 % (borne basse Wilson >5 %): on liste le domaine.
RÉFUTÉ si le cas iid de référence (N=378) dépasse 5 % ou puissance <50 %.
Compute: <=4 processus, VECLIB_MAXIMUM_THREADS=1.
