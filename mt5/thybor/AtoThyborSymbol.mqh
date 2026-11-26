//+------------------------------------------------------------------+
//| AtoThyborSymbol.mqh — reconnaissance de l'or contre le dollar     |
//| pour l'édition ATO_Gold_Thybor_Backtest. Fonction PURE : aucun    |
//| ordre, aucun accès au compte.                                     |
//|                                                                   |
//| Remplace le seul contrôle de nom de Pilot 0.3.1 (« XAUUSD »       |
//| exact) par : (1) un nom déclaré explicitement dans les réglages,  |
//| égal au symbole du graphique, et (2) les propriétés de            |
//| l'instrument. Tout ce qui ne correspond pas est refusé.           |
//+------------------------------------------------------------------+
#ifndef ATO_THYBOR_SYMBOL_MQH
#define ATO_THYBOR_SYMBOL_MQH

//--- "" = instrument et compte acceptés ; sinon, chaque raison du refus, séparée par « ; »
string AtoThyborSymbolBlock(const string chartSymbol, const string configuredSymbol, const string baseCcy, const string profitCcy,
                            const double contractSize, const long calcMode, const string accountCcy, const bool hedging)
  {
   string out = "";
   if(configuredSymbol == "")
      out += "SYMBOL_NOT_CONFIGURED;";                       // le nom exact doit être déclaré : aucune devinette
   else
      if(chartSymbol != configuredSymbol)
         out += "SYMBOL_NOT_THE_CONFIGURED_ONE;";            // égalité exacte, préfixe et suffixe compris
   if(baseCcy != "XAU")
      out += "BASE_NOT_XAU;";                                // l'instrument doit être de l'or
   if(profitCcy != "USD")
      out += "PROFIT_CURRENCY_NOT_USD;";                     // … contre le dollar
   if(MathAbs(contractSize - 100.0) > 1e-9)
      out += "CONTRACT_NOT_100_OZ;";                         // même contrat que nos tests : 1 lot = 100 onces
   if(calcMode != SYMBOL_CALC_MODE_FOREX && calcMode != SYMBOL_CALC_MODE_FOREX_NO_LEVERAGE
      && calcMode != SYMBOL_CALC_MODE_CFD && calcMode != SYMBOL_CALC_MODE_CFDLEVERAGE)
      out += "CALC_MODE_UNEXPECTED;";                        // ni action, ni future, ni option
   if(accountCcy != "USD")
      out += "ACCOUNT_CURRENCY_NOT_USD;";                    // inchangé par rapport à Pilot 0.3.1
   if(!hedging)
      out += "ACCOUNT_NOT_HEDGING;";                         // inchangé par rapport à Pilot 0.3.1
   return(out);
  }

#endif
