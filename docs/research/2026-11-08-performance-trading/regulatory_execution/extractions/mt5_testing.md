# Testing Trading Strategies
* [Function Limitations in the Strategy Tester](https://www.mql5.com/en/docs/runtime/testing)
* [Tick Generation Modes](https://www.mql5.com/en/docs/runtime/testing)
* [Simulation of spread](https://www.mql5.com/en/docs/runtime/testing)
* [Using real ticks during a test](https://www.mql5.com/en/docs/runtime/testing)
* [The Global Variables of the Client Terminal](https://www.mql5.com/en/docs/runtime/testing)
* [The Calculation of Indicators During Testing](https://www.mql5.com/en/docs/runtime/testing)
* [Loading History during Testing](https://www.mql5.com/en/docs/runtime/testing)
* [Multi-Currency Testing](https://www.mql5.com/en/docs/runtime/testing)
* [Simulation of Time in the Strategy Tester](https://www.mql5.com/en/docs/runtime/testing)
* [Graphical Objects in Testing](https://www.mql5.com/en/docs/runtime/testing)
* [The OnTimer() Function in the Strategy Tester](https://www.mql5.com/en/docs/runtime/testing)
* [The Sleep() Function in the Strategy Tester](https://www.mql5.com/en/docs/runtime/testing)
* [Using the Strategy Tester for Optimization Problems in Mathematical Calculations](https://www.mql5.com/en/docs/runtime/testing)
* [The Synchronization of Bars in the "Open prices only" mode](https://www.mql5.com/en/docs/runtime/testing)
* [The IndicatorRelease() function in the Tester](https://www.mql5.com/en/docs/runtime/testing)
* [Event Handling in the Tester](https://www.mql5.com/en/docs/runtime/testing)
* [Testing Agents](https://www.mql5.com/en/docs/runtime/testing)
* [The Data Exchange between the Terminal and the Agent](https://www.mql5.com/en/docs/runtime/testing)
* [Using the Shared Folder of All of the Client Terminals](https://www.mql5.com/en/docs/runtime/testing)
* [Using DLLs](https://www.mql5.com/en/docs/runtime/testing)

...

## Function Limitations in the Strategy Tester #
### The Comment(), Print() and PrintFormat() Functions #
To increase performance [Comment()](https://www.mql5.com/en/docs/common/comment) , [Print()](https://www.mql5.com/en/docs/common/print) and [PrintFormat()](https://www.mql5.com/en/docs/common/printformat) functions are not executed when optimizing the trading robot's parameters. The exception is the use of these functions inside the [OnInit()](https://www.mql5.com/en/docs/event_handlers/oninit) handler.

...

### The Alert(), MessageBox(), PlaySound(), SendFTP, SendMail(), SendNotification(), WebRequest() Functions #
and [WebRequest()](https://www.mql5.com/en/docs/network/webrequest) functions designed for interaction with the "outside world" are not executed in the Strategy Tester.

...

## Tick Generation Modes #
The [NewTick](https://www.mql5.com/en/docs/runtime/event_fire) event (price change) is the main event for the EA and, therefore, we need to generate a tick sequence to test the EA. There are 3 modes of tick generation implemented in the Strategy Tester of MetaTrader 5 client terminal:
* Every tick
* 1 Minute OHLC (OHLC prices with minute bars)
* Open prices only

...

### "Every Tick"
The historical quotes data for financial instruments is transferred from the trading server to the MetaTrader 5 client terminal in the form of packed minute bars. Detailed information on the occurrence of requests and the construction of the required time-frames can be obtained from the [Organizing Data Access](https://www.mql5.com/en/docs/series/timeseries_access) chapter of MQL5 Reference.

...

To test the trading strategy, we need a sequence of ticks, on which the work of the Expert Advisor will be simulated. Thus, for every minute bar, we know the 4 control points , where the price has definitely been. If a bar has only 4 ticks, then this is enough information to perform a testing, but usually the tick volume is greater than 4.
Hence, there is a need to generate additional control points for ticks, which occurred between the Open, High, Low, and Close prices. The principle of the "Every tick" ticks generation mode is described in the [The Algorithm of Ticks’ Generation within the Strategy Tester of the MetaTrader 5 Terminal](https://www.mql5.com/en/articles/75) a figure from which is presented below.

...

When testing in the "Every tick" mode, the [OnTick()](https://www.mql5.com/en/docs/event_handlers/ontick) function of the EA will be called at every control point. Each control point is a tick from a generated sequence. The EA will receive the time and price of the simulated tick, just as it would when working online.

...

### "Open Prices Only"
In this mode ticks are generated based on the OHLC prices of the timeframe selected for testing. The OnTick() function of the Expert Advisor runs only at the beginning of the bar at the Open price. Due to this feature, stop levels and pending may trigger at a price that differs from the specified one (especially when testing on higher timeframes). Instead, we have an opportunity to quickly run an evaluation test of the Expert Advisor.

...

The ticks were saved into different files using the WriteTicksFromTester.mq5 EA and the ending of these files names are specified in filenameEveryTick, filenameOHLC and filenameOpenPrice [input-parameters](https://www.mql5.com/en/docs/basis/variables/inputvariables) .

...

## Using real ticks during a test #
* When launching a test, the minute data on a symbol is synchronized along with the tick one.
* Ticks are stored in the symbol cache of the strategy tester. The cache size does not exceed 128 000 ticks. When new ticks arrive, the oldest data is removed from the cache. However, the [CopyTicks](https://www.mql5.com/en/docs/series/copyticks) function allows receiving ticks outside the cache (only when testing on real ticks).

...

## Loading History during Testing #
An example of forced loading of history into the terminal is available in the [Organizing Access to Data](https://www.mql5.com/en/docs/series/timeseries_access) section of the MQL5 Reference.

...

## Multi-Currency Testing #
The Strategy Tester allows us to perform a testing of strategies, trading on multiple symbols. Such EAs are conventionally referred to as multi-currency Expert Advisors, since originally, in the previous platforms, testing was performed only for a single symbol. In the Strategy Tester of the MetaTrader 5 terminal, we can model trading for all of the available symbols.

...

During testing, the " [Market Watch](https://www.metatrader5.com/en/terminal/help/trading/market_watch) " is emulated as well, from which one can obtain [information on symbols](https://www.mql5.com/en/docs/marketinformation) .

...

[SymbolIsSynchronized](https://www.mql5.com/en/docs/marketinformation/symbolissynchronized)
5. [SymbolInfoDouble](https://www.mql5.com/en/docs/marketinformation/symbolinfodouble)
6. [SymbolInfoInteger](https://www.mql5.com/en/docs/marketinformation/symbolinfointeger)
7. [SymbolInfoString](https://www.mql5.com/en/docs/marketinformation/symbolinfostring)
8. [SymbolInfoTick](https://www.mql5.com/en/docs/marketinformation/symbolinfotick)
9.
[SymbolInfoSessionQuote](https://www.mql5.com/en/docs/marketinformation/symbolinfosessionquote)
10. [SymbolInfoSessionTrade](https://www.mql5.com/en/docs/marketinformation/symbolinfosessiontrade)
11. [MarketBookAdd](https://www.mql5.com/en/docs/marketinformation/marketbookadd)
12. [MarketBookGet](https://www.mql5.com/en/docs/marketinformation/marketbookget)
* Request of the time-series for a symbol/timeframe by using the following functions:
1.
[CopyBuffer](https://www.mql5.com/en/docs/series/copybuffer)
2. [CopyRates](https://www.mql5.com/en/docs/series/copyrates)
3. [CopyTime](https://www.mql5.com/en/docs/series/copytime)
4. [CopyOpen](https://www.mql5.com/en/docs/series/copyopen)
5. [CopyHigh](https://www.mql5.com/en/docs/series/copyhigh)
6. [CopyLow](https://www.mql5.com/en/docs/series/copylow)
7. [CopyClose](https://www.mql5.com/en/docs/series/copyclose)
8.
[CopyTickVolume](https://www.mql5.com/en/docs/series/copytickvolume)
9. [CopyRealVolume](https://www.mql5.com/en/docs/series/copyrealvolume)
10. [CopySpread](https://www.mql5.com/en/docs/series/copyspread)

...

## Simulation of Time in the Strategy Tester #
During testing, the local time [TimeLocal()](https://www.mql5.com/en/docs/dateandtime/timelocal) is always equal to the server time [TimeTradeServer()](https://www.mql5.com/en/docs/dateandtime/timetradeserver) . In turn, the server time is always equal to the time corresponding to the GMT time - [TimeGMT()](https://www.mql5.com/en/docs/dateandtime/timegmt) . This way, all of these functions display the same time during testing.

...

## The OnTimer() Function in the Strategy Tester #
MQL5 provides the opportunity for handling timer events. The call of the [OnTimer()](https://www.mql5.com/en/docs/event_handlers/ontimer) handler is done regardless of the test mode.
This means that if a test is running in the "Opening prices only" mode for the period H4, and the EA has a timer set to a call per second, then at the opening of each H4 bar, the OnTick() handler will be called one time, and the OnTimer() handler will be called 14400 times (3600 seconds * 4 hours ). The amount by which the testing time of the EA will be increased depends on the logic of the EA.

...

It can be clearly seen that the smaller is the parameter timer, during the initialization of the [EventSetTimer](https://www.mql5.com/en/docs/eventfunctions/eventsettimer) (Timer) function, the smaller is the period (Period) between the calls of the OnTimer() handler, and the larger is the testing time T, under the same other conditions.

...

## Using the Strategy Tester for Optimization Problems in Mathematical Calculations #
math_calculations
In this case, only three functions will be called: OnInit(), OnTester(), OnDeinit(). In "Math calculations" mode the Strategy Tester doesn't generate any ticks and download the history.

...

* The calculation of function value should be located in [OnTester()](https://www.mql5.com/en/docs/event_handlers/ontester) function;
* The function parameters must be defined as [input-variables](https://www.mql5.com/en/docs/basis/variables/inputvariables) of the Expert Advisor;
Compile the EA, open the "Strategy Tester" window. In the "Input parameters" tab, select the required input variables, and define the set of parameter values by specifying the start, stop and step values for each of the function variables.

...

## The Synchronization of Bars in the "Open prices only" mode #
We'll illustrate it on an example: we are testing an EA on the EURUSD, and a new H1 candlestick has been opened on EURUSD. We can easily recognize this fact - while testing in the "Open prices only" mode, the [NewTick](https://www.mql5.com/en/docs/runtime/event_fire) event corresponds to the moment of a bar opening on the tested period.

...

The code of the EA Synchronize_Bars_Use_Sleep.mq5, which shows an example of the synchronization of bars in the "Open prices only" mode:
| --- |

...

## The IndicatorRelease() function in the Tester #
The [IndicatorRelease()](https://www.mql5.com/en/docs/series/indicatorrelease) function is originally intended for releasing the calculating portion of the indicator, if it is no longer needed. This allows you to save both the memory and the CPU resources, because each tick calls for an indicator calculation. Its second purpose is to prohibit the showing of an indicator on the testing chart, after a single test run.
To prohibit the showing of the indicator on the chart after testing, call the [IndicatorRelease()](https://www.mql5.com/en/docs/series/indicatorrelease) with the handle of the indicator in the handler [OnDeinit()](https://www.mql5.com/en/docs/runtime/event_fire) . The OnDeinit() function is always called after the completion and before the showing of the testing chart.
|//+------------------------------------------------------------------+ //| Expert deinitialization function | //+------------------------------------------------------------------+ void OnDeinit ( const int reason) { //--- bool hidden= IndicatorRelease (handle_ind); if (hidden) Print ( "IndicatorRelease() successfully completed" ); else Print ( "IndicatorRelease() returned false. Error code " , GetLastError ()); } |
| --- |
In order to prohibit the showing of the indicator on the chart, after the completion of a single test, use the function IndicatorRelease() in the handler OnDeinit().

...

## Event Handling in the Tester #
When testing in an EA, we can handle custom events using the [OnChartEvent()](https://www.mql5.com/en/docs/event_handlers/onchartevent) function, but in the indicators, this function can not be called in the tester. Even if the indicator has the [OnChartEvent()](https://www.mql5.com/en/docs/event_handlers/onchartevent) event handler and this indicator is used in the tested EA, the indicator itself will not receive any custom events.
During testing, an Indicator can generate custom events using the [EventChartCustom()](https://www.mql5.com/en/docs/eventfunctions/eventchartcustom) function, and the EA can process this event in the OnChartEvent().

...

* Tester - this event is generated after completion of Expert Advisor testing on history data. The Tester event is handled using the [OnTester()](https://www.mql5.com/en/docs/event_handlers/ontester) function. This function can be used only when testing Expert Advisor and is intended primarily for the calculation of a value that is used as a Custom max criterion for genetic optimization of input parameters.
* TesterInit - this event is generated during the start of optimization in the strategy tester before the very first pass. The TesterInit event is handled using the [OnTesterInit()](https://www.mql5.com/en/docs/event_handlers/ontesterinit) function. During the start of optimization, an Expert Advisor with this handler is automatically loaded on a separate terminal chart with the symbol and period specified in the tester, and receives the TesterInit event.
The function is used to initiate an Expert Advisor before start of optimization for further [processing of optimization results](https://www.mql5.com/en/docs/optimization_frames) .
* TesterPass - this event is generated when a new [data frame](https://www.mql5.com/en/docs/optimization_frames/frameadd) is received. The TesterPass event is handled using the [OnTesterPass()](https://www.mql5.com/en/docs/event_handlers/ontesterpass) function.
An Expert Advisor with this handler is automatically loaded on a separate terminal chart with the symbol/period specified for testing, and receives the TesterPass event when a frame is received during optimization. The function is used for dynamic handling of [optimization results](https://www.mql5.com/en/docs/optimization_frames) "on the spot" without waiting for its completion.
Frames are added using the [FrameAdd()](https://www.mql5.com/en/docs/optimization_frames/frameadd) function, which can be called after the end of a single pass in the [OnTester()](https://www.mql5.com/en/docs/event_handlers/ontester) handler .
* TesterDeinit - this event is generated after the end of Expert Advisor optimization in the strategy tester.
The TesterDeinit event is handles using the [OnTesterDeinit()](https://www.mql5.com/en/docs/event_handlers/ontesterdeinit) function. An Expert Advisor with this handler is automatically loaded on a chart at the start of optimization, and receives TesterDeinit after its completion. The function is used for final processing of all [optimization results](https://www.mql5.com/en/docs/optimization_frames) .

## Testing Agents #
Testing in the MetaTrader 5 client terminal is carried out using [test agents](https://www.metatrader5.com/en/terminal/help/algotrading/testing) . Local agents are created and enabled automatically. The default number of local agents corresponds to the number of cores in a computer.
Each testing agent has its own copy of the [global variables](https://www.mql5.com/en/docs/basis/variables/global) , which is not related to the client terminal. The terminal itself is the dispatcher, which distributes the tasks to the local and remote agents. After executing a task on the testing of an EA, with the given parameters, the agent returns the results to the terminal. With a single test, only one agent is used.

...

| tester_catalog\Agent-IPaddress-Port\bases\name_source\history\symbol_name |
For example, the history for EURUSD from the server MetaQuotes-Demo can be stored in the folder tester_catalog\Agent-127.0.0.1-3000\bases\MetaQuotes-Demo\EURUSD.

...

## The Data Exchange between the Terminal and the Agent #
* Input parameters for testing (simulation mode, the interval of testing, instruments, optimization criterion, etc.)
* The list of the selected symbols in the "Market Watch"
* The specification of the testing symbol (the contract size, the allowable margins from the market for setting a StopLoss and Takeprofit, etc)
* The Expert Advisor to be tested and the values of its input parameters
* Information about additional files (libraries, indicators, data files - [# property tester_ ...](https://www.mql5.com/en/docs/basis/preprosessor/compilation) )
| tester_indicator | [string](https://www.mql5.com/en/docs/basis/types/stringconst) | Name of a custom indicator in the format of "indicator_name.ex5". Indicators that require testing are defined automatically from the call of the [iCustom()](https://www.mql5.com/en/docs/indicators/icustom) function, if the corresponding parameter is set through a constant string. For all other cases (use of the [IndicatorCreate()](https://www.mql5.com/en/docs/series/indicatorcreate) function or use of a non-constant string in the parameter that sets the indicator name) this property is required |
| tester_file | [string](https://www.mql5.com/en/docs/basis/types/stringconst) | File name for a tester with the indication of extension, in double quotes (as a constant string). The specified file will be passed to tester. Input files to be tested, if there are necessary ones, must always be specified. |
| tester_library | [string](https://www.mql5.com/en/docs/basis/types/stringconst) | Library name with the extension, in double quotes. A library can have extension dll or ex5. Libraries that require testing are defined automatically. However, if any of libraries is used by a [custom](https://www.mql5.com/en/docs/customind) indicator, this property is required |

...

After the testing, the agent returns to the terminal all of the results of the run, which are shown in the tabs "Test Results" and "Optimization Results": the received profit, the number of deals, the Sharpe coefficient, the result of the OnTester() function, etc.

...

The testing results are added up by the terminal into a special cache of results (the result cache), for a quick access to them when they are needed. For each set of parameters, the terminal searches the result cache for already available results from the previous runs, in order to avoid re-runs. If the result with such a set of parameters is not found, the agent is given the task to conduct the testing.

...

## Using the Shared Folder of All of the Client Terminals #
All testing agents are isolated from each other and from the client terminal: each agent has its own folder in which its logs are recorded. In addition, all file operations during the testing of the agent occur in the folder agent_name/MQL5/Files .

...

## Using DLLs #
[Runtime Errors](https://www.mql5.com/en/docs/runtime/errors "Runtime Errors")
[Predefined Variables](https://www.mql5.com/en/docs/predefined "Predefined Variables")