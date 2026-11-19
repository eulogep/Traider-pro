//+------------------------------------------------------------------+
//| AtoFrontierRisk.mqh — moteur de risque du robot générique        |
//| Frontier. Fonctions PURES : aucun ordre, aucun accès au compte.  |
//| Spécification de référence, testée :                             |
//|   quant/src/ai_trader_optimizer/frontier/risk.py                 |
//| En cas de doute, la réponse est un refus.                        |
//+------------------------------------------------------------------+
#property strict

struct FrLimits
  {
   double            riskPerTrade;        // fraction de l'équité perdue si le stop est touché à son prix
   double            maxDailyLoss;        // perte réalisée + risque ouvert, contre l'équité du début de journée
   double            maxDrawdown;         // depuis le pic : l'atteindre arrête le robot jusqu'à une remise à zéro humaine
   double            maxGrossExposure;    // somme des notionnels / équité
   double            maxMarginUse;        // marge de toutes les positions / équité
   int               maxPositions;
   int               maxPerSymbol;        // 1 : jamais de renfort
   int               maxQuoteAgeSec;
   int               maxConsecutiveLosses;
   double            maxSpreadPoints;
   double            maxTotalLots;        // plafond des lots ouverts : la taille est réduite, jamais augmentée
   int               maxOrdersPerDay;     // ordres ENVOYÉS par jour serveur : une stratégie en boucle ne peut pas inonder le courtier
  };

struct FrAccount
  {
   double            equity;
   double            peak;
   double            dayStart;
   long              day;                 // jours depuis 1970 (heure du serveur)
   bool              halted;
   long              pausedDay;           // aucune entrée ce jour-là ; -1 = aucune pause
   int               consecutiveLosses;
   int               ordersToday;         // ordres envoyés depuis le début du jour serveur
  };

//--- plus grand volume permis, arrondi VERS LE BAS au pas ; 0 si le lot minimal dépasserait le risque demandé
double FrFloorLots(const double lots, const double vmin, const double vstep, const double vmax)
  {
   if(!MathIsValidNumber(lots) || vstep <= 0.0 || vmin <= 0.0 || lots <= 0.0)
      return(0.0);
   double v = MathFloor(lots / vstep + 1e-9) * vstep;
   if(v > vmax)
      v = MathFloor(vmax / vstep + 1e-9) * vstep;
   return(v < vmin ? 0.0 : NormalizeDouble(v, 8));
  }

//--- met le compte à jour ; true = toutes les positions doivent être fermées
bool FrMark(const FrLimits &lim, FrAccount &acct, const double equity, const datetime now, string &haltReason)
  {
   bool flatten = false;
   if(!MathIsValidNumber(equity) || equity < 0.0)
     {
      if(!acct.halted)
         haltReason = "equite illisible";
      acct.halted = true;
      return(true);
     }
   long day = (long)now / 86400;
   if(day != acct.day)
     {
      acct.day = day;
      acct.dayStart = equity;
      acct.consecutiveLosses = 0;
      acct.ordersToday = 0;
     }
   acct.equity = equity;
   if(equity > acct.peak)
      acct.peak = equity;
   if(acct.peak > 0.0 && (acct.peak - equity) / acct.peak >= lim.maxDrawdown)
     {
      if(!acct.halted)
         haltReason = "drawdown maximal atteint";
      acct.halted = true;
      flatten = true;
     }
   if(acct.dayStart > 0.0 && (acct.dayStart - equity) / acct.dayStart >= lim.maxDailyLoss)
     {
      acct.pausedDay = acct.day;
      flatten = true;
     }
   return(flatten);
  }

void FrRecordClose(const FrLimits &lim, FrAccount &acct, const double pnl)
  {
   acct.consecutiveLosses = (pnl < 0.0 ? acct.consecutiveLosses + 1 : 0);
   if(acct.consecutiveLosses >= lim.maxConsecutiveLosses)
      acct.pausedDay = acct.day;
  }

//--- la seule porte vers une nouvelle position : "" = autorisée (lots renseigné), sinon les raisons du refus
string FrCheck(const FrLimits &lim, const FrAccount &acct, const int side, const double stop,
               const double bid, const double ask, const datetime quoteTime, const datetime now,
               const double point, const double minStopDistance, const double lossPerLotAtStop,
               const double vmin, const double vstep, const double vmax,
               const int positions, const int positionsOnSymbol, const double openRisk,
               const double grossNotional, const double notionalPerLot,
               const double marginUsed, const double marginPerLot, const double openLots, double &lots, double &risk)
  {
   string no = "";
   lots = 0.0;
   risk = 0.0;
   if(acct.halted)
      no += "robot arrete; ";
   if(acct.pausedDay == (long)now / 86400)
      no += "pause jusqu'a demain; ";
   if(side != 1 && side != -1)
      return(no + "sens invalide");
   if(!MathIsValidNumber(bid) || !MathIsValidNumber(ask) || bid <= 0.0 || ask < bid || !MathIsValidNumber(acct.equity) || acct.equity <= 0.0)
      return(no + "cotation ou equite invalide");
   long age = (long)now - (long)quoteTime;
   if(age < 0)
      no += "horloge incoherente; ";
   else
      if(age > lim.maxQuoteAgeSec)
         no += "cotation perimee; ";
   if(point > 0.0 && (ask - bid) / point > lim.maxSpreadPoints)
      no += "spread anormal; ";
   double entry = (side > 0 ? ask : bid);
   double distance = (MathIsValidNumber(stop) && stop > 0.0 ? (entry - stop) * side : -1.0);
   if(distance <= 0.0)
      return(no + "stop absent ou du mauvais cote");
   if(distance < minStopDistance)
      no += "stop plus proche que le minimum du courtier; ";
   if(positions >= lim.maxPositions)
      no += "nombre maximal de positions atteint; ";
   if(positionsOnSymbol >= lim.maxPerSymbol)
      no += "position deja ouverte sur cet instrument : aucun renfort; ";
   if(acct.ordersToday >= lim.maxOrdersPerDay)
      no += "nombre maximal d'ordres du jour atteint; ";
   if(!MathIsValidNumber(lossPerLotAtStop) || lossPerLotAtStop <= 0.0)
      return(no + "perte au stop incalculable");
   double wanted = acct.equity * lim.riskPerTrade / lossPerLotAtStop;
   double room = lim.maxTotalLots - openLots;
   double v = FrFloorLots(MathMin(wanted, MathMax(room, 0.0)), vmin, vstep, vmax);   // le plafond ne fait que réduire
   if(v <= 0.0)
      return(no + "taille sous le lot minimal : le risque demande ne peut pas etre respecte");
   double r = v * lossPerLotAtStop;
   if(!MathIsValidNumber(openRisk) || openRisk < 0.0)
      return(no + "risque ouvert incalculable : une position sans stop ?");
   if((grossNotional + v * notionalPerLot) / acct.equity > lim.maxGrossExposure)
      no += "exposition globale maximale depassee; ";
   if((marginUsed + v * marginPerLot) / acct.equity > lim.maxMarginUse)
      no += "marge maximale depassee; ";
   double dayLoss = MathMax(0.0, acct.dayStart - acct.equity);
   if(dayLoss + openRisk + r > acct.dayStart * lim.maxDailyLoss)
      no += "budget de perte journalier epuise, risque ouvert inclus; ";
   if((acct.peak - acct.equity) + openRisk + r > acct.peak * lim.maxDrawdown)
      no += "budget de drawdown epuise, risque ouvert inclus; ";
   if(no == "")
     {
      lots = v;
      risk = r;
     }
   return(no);
  }
//+------------------------------------------------------------------+
