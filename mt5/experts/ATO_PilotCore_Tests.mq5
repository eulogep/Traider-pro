//+------------------------------------------------------------------+
//| ATO_PilotCore_Tests — unit tests of AtoPilotCore.mqh, run in the  |
//| Strategy Tester. No order function. Writes the result to          |
//| ATO\gold_pilot_tests.txt (Terminal/Common/Files).                 |
//+------------------------------------------------------------------+
#property copyright "AI Trader Optimizer — simulation only"
#property version   "0.310"
#include "AtoPilotCore.mqh"

int g_pass = 0, g_fail = 0, g_out = INVALID_HANDLE;

void Check(const string name, const bool ok)
  {
   if(ok)
      g_pass++;
   else
      g_fail++;
   FileWriteString(g_out, (ok ? "PASS " : "FAIL ") + name + "\n");
  }

bool Has(const string text, const string what) { return(StringFind(text, what) >= 0); }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER))
      return(INIT_FAILED);
   g_out = FileOpen("ATO\\gold_pilot_tests.txt", FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(g_out == INVALID_HANDLE)
      return(INIT_FAILED);

   Check("contrat : XAUUSD 100 oz USD hedging accepté", AtoContractBlock("XAUUSD", 100.0, "USD", "USD", true) == "");
   Check("contrat : autre symbole refusé", Has(AtoContractBlock("XAUEUR", 100.0, "USD", "USD", true), "SYMBOL_NOT_XAUUSD"));
   Check("contrat : suffixe de courtier refusé", Has(AtoContractBlock("XAUUSD.m", 100.0, "USD", "USD", true), "SYMBOL_NOT_XAUUSD"));
   Check("contrat : autre taille refusée", Has(AtoContractBlock("XAUUSD", 10.0, "USD", "USD", true), "CONTRACT_NOT_100_OZ"));
   Check("contrat : autre devise de profit refusée", Has(AtoContractBlock("XAUUSD", 100.0, "EUR", "USD", true), "PROFIT_CURRENCY_NOT_USD"));
   Check("contrat : compte en euros refusé", Has(AtoContractBlock("XAUUSD", 100.0, "USD", "EUR", true), "ACCOUNT_CURRENCY_NOT_USD"));
   Check("contrat : compte netting refusé", Has(AtoContractBlock("XAUUSD", 100.0, "USD", "USD", false), "ACCOUNT_NOT_HEDGING"));

   Check("réessai : conditions tenues", AtoRetryAllowed(50, 100, 1500, 1000));
   Check("réessai : spread au seuil exact accepté", AtoRetryAllowed(100, 100, 1500, 1000));
   Check("réessai : spread élargi refusé", !AtoRetryAllowed(101, 100, 1500, 1000));
   Check("réessai : marge insuffisante refusée", !AtoRetryAllowed(50, 100, 1499, 1000));
   Check("réessai : marge inconnue refusée", !AtoRetryAllowed(50, 100, 1500, 0));

   datetime now = D'2026.01.05 10:00';
   Check("état : actif", AtoRunState(false, false, 0, now) == "ACTIF");
   Check("état : pause en cours", AtoRunState(false, false, now + 60, now) == "PAUSE");
   Check("état : pause terminée", AtoRunState(false, false, now, now) == "ACTIF");
   Check("état : arrêt du jour avant pause", AtoRunState(false, true, now + 60, now) == "ARRET_JOUR");
   Check("état : arrêt définitif avant tout", AtoRunState(true, true, now + 60, now) == "ARRET");

   Check("liaison : inchangée connectée, aucune alerte", AtoLinkEvent(true, true) == "");
   Check("liaison : inchangée coupée, une seule alerte", AtoLinkEvent(false, false) == "");
   Check("liaison : coupure signalée", AtoLinkEvent(true, false) == "DISCONNECTED");
   Check("liaison : retour signalé", AtoLinkEvent(false, true) == "RECONNECTED");

   Check("clôture refusée : marché fermé, attente", AtoCloseRetrySeconds(TRADE_RETCODE_MARKET_CLOSED, 60) == 60);
   Check("clôture refusée : pas de connexion, attente", AtoCloseRetrySeconds(TRADE_RETCODE_CONNECTION, 60) == 60);
   Check("clôture refusée : Algo Trading coupé dans le terminal, attente", AtoCloseRetrySeconds(TRADE_RETCODE_CLIENT_DISABLES_AT, 60) == 60);
   Check("clôture refusée : Algo Trading coupé par le serveur, attente", AtoCloseRetrySeconds(TRADE_RETCODE_SERVER_DISABLES_AT, 60) == 60);
   Check("clôture refusée : trading désactivé, attente", AtoCloseRetrySeconds(TRADE_RETCODE_TRADE_DISABLED, 60) == 60);
   Check("clôture refusée : prix changé, réessai rapide", AtoCloseRetrySeconds(TRADE_RETCODE_PRICE_CHANGED, 60) == 1);

   AtoSaved a;
   a.peakEquity = 10123.45;
   a.dayStartEquity = 10010.01;
   a.dayKey = 2026005;
   a.tradesToday = 2;
   a.pauseUntil = (long)now;
   a.consecLosses = 3;
   a.dayStopped = true;
   a.halted = true;
   a.haltReason = "MAX_DRAWDOWN";
   AtoSaved b;
   bool ok = AtoStateDecode(AtoStateEncode(a), b);
   Check("état sauvé : relu à l'identique", ok && b.peakEquity == a.peakEquity && b.dayStartEquity == a.dayStartEquity && b.dayKey == a.dayKey && b.tradesToday == 2
         && b.pauseUntil == a.pauseUntil && b.consecLosses == 3 && b.dayStopped && b.halted && b.haltReason == "MAX_DRAWDOWN");
   a.haltReason = "A;B=C";
   Check("état sauvé : un motif ne décale pas les champs", AtoStateDecode(AtoStateEncode(a), b) && b.haltReason == "A,B:C");
   a.haltReason = "";
   Check("état sauvé : motif vide relu", AtoStateDecode(AtoStateEncode(a), b) && b.haltReason == "");
   Check("état sauvé : texte vide refusé", !AtoStateDecode("", b));
   Check("état sauvé : version inconnue refusée", !AtoStateDecode("v=2;peak=1;day_start=1;day_key=1;trades=0;pause=0;losses=0;day_stopped=0;halted=0;reason=", b));
   Check("état sauvé : champ manquant refusé", !AtoStateDecode("v=1;peak=1;day_start=1;day_key=1;trades=0;pause=0;losses=0;day_stopped=0;halted=0", b));
   Check("état sauvé : champ inversé refusé", !AtoStateDecode("v=1;day_start=1;peak=1;day_key=1;trades=0;pause=0;losses=0;day_stopped=0;halted=0;reason=", b));
   Check("état sauvé : pic nul refusé", !AtoStateDecode("v=1;peak=0;day_start=1;day_key=1;trades=0;pause=0;losses=0;day_stopped=0;halted=0;reason=", b));
   Check("état sauvé : drapeau illisible refusé", !AtoStateDecode("v=1;peak=1;day_start=1;day_key=1;trades=0;pause=0;losses=0;day_stopped=0;halted=x;reason=", b));

   FileWriteString(g_out, StringFormat("RESULT pass=%d fail=%d\n", g_pass, g_fail));
   FileClose(g_out);
   return(INIT_SUCCEEDED);
  }

void OnTick() {}
