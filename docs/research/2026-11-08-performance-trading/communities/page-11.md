In your experience, what caused a difference between live and demo, why would there be a difference in the Algo’s behaviour. I.e why would it ‘misbehave’? 

## u/Greedy_Usual_439 · 13 points

Slippage for the most part. You get filled at the price it's at right now, but if there is no liquidity in that level and you send a "market order" you will most likely get a slippage of a few ticks. 

If you don't have market data, the delay is also a big issue. 

Hope this answers your question

## ↳ u/mahoganybroski · -3 points

Thank you, new screenshot gives new perspective. It’s just a weirdly damaged algo, but only on live for some weird reason.

## ↳ ↳ u/ogb3ast18 · 1 points

For me personally I generated use the visual model for every single ticker that I trade on. You also might want to try to walk forward Opt. U could be overfitting.

## ↳ ↳ ↳ u/mahoganybroski · 1 points

Thanks man, all good now. The algo was broken, my development team has fixed it.

## u/zdzfwweojo · 6 points

if you use order types that don’t work well in realtime, setexitonclose, in sim, exits at 5pm EST. at 5:00:000 PM EST markets close and cannot accept any new orders and so algo exited but you’re still in the position etc.

## ↳ u/mahoganybroski · -6 points

Limit orders and markets orders… I’ll take this back to my development team. This may be part of the issue.

## u/TX_RU · 5 points

Forward test paper money on live data.
Then do the same with live money.

A lot of your questions will be answered. 

Generally look ahead bias in backtests is your #1 killer.
#2 is probably incorrect slippage assumptions but it really depends on timeframes on whether that matters.

## ↳ u/Easy-Echidna-7497 · 1 points

this is mainly wrong and misleading, the main issue with backtesting is that it will never confirm a strategy will perform well on OOS data. 

once you go live, you will most likely quickly realise how the model you built was overfitting and as a result, will break down in live or it was underfitting and didnt capture the true underlying pattern.

this is all useless anyways since financial markets move in states and no one strategy will work for years and years

## ↳ ↳ u/TX_RU · -2 points

You assume everybody is a dumbass and doesn’t know what OOS testing is. That’s generally not the case, and OP made no mention of being a beginner.

Don’t gatekeep. This isn’t rocket science

## ↳ ↳ ↳ u/Easy-Echidna-7497 · 2 points

This is definitely rocket science, the financial market is the most complex statistical domain in the world and a bunch of people on reddit won't crack it even if they live for 1000 years. 

You cannot approach this open ended problem with complete naivety and no formal education.

If you knew what OOS testing is then you would realise that backtesting does not speak to the strategy's performance in live at all, backtesting only invalidates strategies not reinforces them. If you didn't know this then you're approaching this wrong

## u/Lopsided-Rate-6235 · 1 points

There should be no difference in how the algorithm performs. Your data provider is still providing the same tick data. Whether you are trading on a demo account or live account.

## u/mahoganybroski · 1 points

**update** 

Fixed! The algo had a weird calculation method that made it bug out and place trades in all the wrong places. Now we just need to address slippage.

## u/false79 · 1 points

One of things you cannot easily simulate in a backtest is when a market halts and when it resumes, you may or may not be able to get your limit order at the price you want cause the price can be extremely volatile. You can try to have some sort of retry mechanism but it will be messy conditional logic.

If if you need an asap exit, what price you would get in live with a market order will not be reflected in a demo market. You just don't know how it will fill when a buyers/sellers are going in hard.

## u/Impressive_Standard7 · 1 points

Slippage could be a problem, especially in CFDs because you often get a bad entrie from the broker. 
That could destroy your whole performance. 
But it depends on the broker. 

Thats am advantage on futures if you have a market with high liquidity like S&P500. 
One more thing is order commissions for broker and datafeed.
If you trade very much, have high win and lose amounts then the slippage could completely kill your profit. 

And furthermore, your strategy could work in backtests but not in live trading. One example is a volume based strategy.
If the volume is just building, the backtest maybe could not  calculate that and your algo just don't work live.

## u/zdzfwweojo · 1 points

power loss, internet connection loss for brief few seconds, software related issues, strategy enters or exit position but your live position remains unchanged, aka position mismatch, needing your manual input to resync.

rollovers in futures trading, real life slippage vs demo. when that software update bugged out and affected millions of systems worldwide(most famously heard through ?delta airlines losses etc) and TradeStation data server was affected, couldn’t place trades, wasn’t receiving live market data etc. 

but if you looked at algo equity performance, it would tell you, you would’ve made this much net P/L from the trades it took, assuming your real live positions matched all the trades you started trading it live from etc

## u/Big_Scholar_3358 · 1 points

Slippage and order execution is the main point. But you should also consider for any look ahead bias. Many new bots fall into that trap. Make sure your trading signals used are only the ones available at the time.

## u/RobertD3277 · 1 points

That really depends upon your broker and how close they mirror the live and demo system. Some brokers use a complete standalone demo system that has no correlation was liver to a live market but it responds with its own unique functionalities as if it were a life market, meaning that trades actually affect the demo system just as if they would the live market. 

The best way to respond to a demo system is to test it and test it aggressively. It is still going to be affected and affected by the same rules as a live market, liquidity, slippage, and volume are going to have their impact.

## ↳ u/mahoganybroski · 1 points

This may be part of it, will investigate. I think the bot is just written poorly for live acc.

## ↳ u/Patelioo · 1 points

How do you even bypass power loss, internet connection loss from breaking your entire portfolio? Let's say it was an extended period of time... how do you make an algotrader robust to those issues?

(I faced an issue where my power tapped out for about an hour and my positions cost me 5% of my portfolio because I disconnected the exact few seconds between order filling and placing a stop loss...)

## ↳ ↳ u/zdzfwweojo · 3 points

You don't, I trade on VPS and still experienced that. Using VPS at least ensures a high % of uptime, but you can never mitigate that risk fully. You have to accept that as cost of doing business.

## ↳ ↳ ↳ u/Patelioo · 1 points

Ah I see. Do you have a personal VPS setup or do you use some cloud service like aws? 

And do you have any resources on how to setup a VPS with a broker? I probably should get around to doing that this holiday season and start the new years fresh with good code and properly setup my algos.

## ↳ ↳ ↳ ↳ u/zdzfwweojo · 2 points

i did VPS but dealt with a lot lag at during times of high market activity (usually around open/close) and times when it's selling off etc. Cloud VPS, the vCPU and all is shared. I then switched to a dedicated server, cost of that went from 40/mo (with VPS) to 145/mo. but much more peace of mind with a bare metal server. No resource hog.

I don't use the VPS for anythign else but trading. only install what you need for software to work. windows license is half the cost in these packages which is frustrating but it is what it is. I use contabo.

## u/mahoganybroski · 0 points

I interesting responses, in particular with slippage. 

The more I look at it the more I realise that it’s definitely the algo at fault and NOT the markets. 

For some reason all of the trades in my algo are ‘backwards’ in my strategy and the direction of the trades is 100% wrong (grid trading), selling when it should be waiting for price to go against and the same with buying. 

Broker data is the same on ‘live demo’ as per ‘live’ right?

## ↳ u/zdzfwweojo · 1 points

yes data you see of O H L C for each bar in today's day and age is the same in live or sim. your simulated fill protocol is different than what may happen in live. In tradestation look inside bar back testing set to 1 minute helps to ensure accuracy of results when backtesting. 

"Look-Inside-Bar Back-Testing

Shows the status of the  Look-Inside-Bar Back-Testing feature that uses a specified intra-bar interval to identify price action occurring within each charted strategy bar.  This helps  to increase the accuracy of testing limit and stop orders within a strategy.ook-Inside-Bar Back-Testing

Look-Inside-Bar Back-Testing feature that uses a   
specified intra-bar interval to identify price action occurring within   
each charted strategy bar.  This helps  to increase the accuracy of   
testing limit and stop orders within a strategy."

## ↳ ↳ u/mahoganybroski · 1 points

I have updated a link on imgur in the description to make more sense of this. 

For sure I will also check out your theory.