"""
Data Fetcher - Retrieves financial data from Yahoo Finance
Handles stock price queries and formats data for user display.
"""

from typing import Optional, Dict, Any

import yfinance as yf

from utils.logger import setup_logger

logger = setup_logger(__name__)


class FinanceDataFetcher:
    """
    Fetches and formats financial data from Yahoo Finance.
    """

    def __init__(self):
        """Initialize the finance data fetcher."""
        logger.info("FinanceDataFetcher initialized")

    def get_stock_info(self, ticker: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve comprehensive stock information for a given ticker.

        Args:
            ticker: Stock ticker symbol (e.g., 'AAPL', 'TSLA')

        Returns:
            Dictionary containing stock information, or None if not found
        """
        try:
            logger.info(f"Fetching data for ticker: {ticker}")

            # Create ticker object
            stock = yf.Ticker(ticker)

            # Get current data
            info = stock.info

            # Get historical data for latest prices
            hist = stock.history(period='5d')

            if hist.empty:
                logger.warning(f"No historical data found for {ticker}")
                return None

            # Get latest available data
            latest = hist.iloc[-1]
            previous_close = hist.iloc[-2]['Close'] if len(hist) > 1 \
                else latest['Close']

            # Calculate change and percentage change
            current_price = latest['Close']
            change = current_price - previous_close
            change_percent = (change / previous_close) * 100 \
                if previous_close != 0 else 0

            # Format timestamp safely
            try:
                if hasattr(latest.name, 'strftime'):
                    timestamp = latest.name.strftime('%Y-%m-%d %H:%M:%S')
                elif isinstance(latest.name, str):
                    timestamp = latest.name
                else:
                    timestamp = str(latest.name)
            except Exception:
                timestamp = 'N/A'

            # Build response data
            stock_data = {
                'ticker': ticker.upper(),
                'company_name': info.get(
                                    'longName',
                                    info.get('shortName', ticker)
                                ),
                'current_price': round(current_price, 2),
                'previous_close': round(previous_close, 2),
                'change': round(change, 2),
                'change_percent': round(change_percent, 2),
                'open': round(latest['Open'], 2),
                'high': round(latest['High'], 2),
                'low': round(latest['Low'], 2),
                'volume': int(latest['Volume']),
                'market_cap': info.get('marketCap'),
                'currency': info.get('currency', 'USD'),
                'exchange': info.get('exchange', 'N/A'),
                'timestamp': timestamp
            }

            logger.info(
                f"Successfully fetched data for {ticker}: "
                f"${stock_data['current_price']}"
            )
            return stock_data

        except Exception as e:
            logger.error(f"Error fetching data for {ticker}: {str(e)}")
            return None

    def format_stock_message(self, stock_data: Dict[str, Any]) -> str:
        """
        Format stock data into a user-friendly message.

        Args:
            stock_data: Dictionary containing stock information

        Returns:
            Formatted message string
        """
        if not stock_data:
            return "Sorry, I couldn't retrieve the stock information."

        # Determine if price went up or down
        change_symbol = "📈" if stock_data['change'] >= 0 else "📉"
        change_sign = "+" if stock_data['change'] >= 0 else ""

        # Format market cap if available
        market_cap_str = ""
        if stock_data.get('market_cap'):
            market_cap = stock_data['market_cap']
            if market_cap >= 1e12:
                market_cap_str = f"\n💰 Market Cap: ${market_cap/1e12:.2f}T"
            elif market_cap >= 1e9:
                market_cap_str = f"\n💰 Market Cap: ${market_cap/1e9:.2f}B"
            elif market_cap >= 1e6:
                market_cap_str = f"\n💰 Market Cap: ${market_cap/1e6:.2f}M"

        # Build the message
        message = f"""
{change_symbol} **{stock_data['company_name']}** ({stock_data['ticker']})

💵 **Current Price:** ${stock_data['current_price']} {stock_data['currency']}
📊 **Change:** {change_sign}${abs(stock_data['change'])} ({change_sign}{stock_data['change_percent']}%)

📅 **Today's Trading:**
  • Open: ${stock_data['open']}
  • High: ${stock_data['high']}
  • Low: ${stock_data['low']}
  • Volume: {self._format_volume(stock_data['volume'])}{market_cap_str}

🏢 Exchange: {stock_data['exchange']}
⏰ Last Updated: {stock_data['timestamp']}
        """

        return message.strip()

    def _format_volume(self, volume: int) -> str:
        """
        Format volume with K, M, B suffixes.

        Args:
            volume: Trading volume

        Returns:
            Formatted volume string
        """
        if volume >= 1e9:
            return f"{volume/1e9:.2f}B"
        elif volume >= 1e6:
            return f"{volume/1e6:.2f}M"
        elif volume >= 1e3:
            return f"{volume/1e3:.2f}K"
        else:
            return str(volume)

    def get_quick_price(self, ticker: str) -> Optional[str]:
        """
        Get a quick price quote without full details.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Quick price message or None
        """
        stock_data = self.get_stock_info(ticker)
        if not stock_data:
            return None

        change_symbol = "📈" if stock_data['change'] >= 0 else "📉"
        change_sign = "+" if stock_data['change'] >= 0 else ""

        return (f"{change_symbol} {stock_data['company_name']} "
                f"({stock_data['ticker']}): "
                f"${stock_data['current_price']} "
                f"({change_sign}{stock_data['change_percent']}%)")
