# Stock Scanner

A Python tool that scans market news for cases where political figures or other
notable people publicly back or praise a publicly-traded company, then sends a
notification with the details so the news can be reviewed manually.

For each match the scanner identifies the company, looks up its ticker symbol,
and screens it for Shariah (halal) compliance. Each alert includes the company
name, ticker, compliance verdict, and a link to the source article.

## How it works

- Pulls recent market news from the Finnhub API
- Filters through an infulencial list of people combined with endorsement language
- Extracts candidate company names and resolves tickers via Yahoo Finance
- Screens each ticker through the Halal Terminal API
- Pushes results to my phone via ntfy

The list of tracked people and notification settings are all configurable through environment variables.

## Stack

Python, Finnhub, Yahoo Finance, Halal Terminal, ntfy.

(For my own and education purposes do not use as finacial or religious advice. I double screen all stocks myself)
