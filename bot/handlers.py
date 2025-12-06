"""
Message Handlers - Process incoming Telegram messages and commands
"""

import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from finance.data_fetcher import FinanceDataFetcher
from finance.portfolio_db import PortfolioDB
from nlp.query import Query
from utils.logger import setup_logger
import re

logger = setup_logger(__name__)

# Initialize components
data_fetcher = FinanceDataFetcher()
portfolio_db = PortfolioDB()


async def start_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Handle the /start command.

    Args:
        update: Telegram update object
        context: Telegram context object
    """
    user = update.effective_user
    logger.info(f"User {user.id} ({user.username}) started the bot")

    welcome_message = f"""
👋 Hello {user.first_name}! Welcome to **DigiChat**!

I'm your personal financial assistant.
I can help you get real-time stock prices and manage your portfolio.

📊 **What I can do:**
• Get current stock prices and information
• Execute buy/sell orders (simulated)
• Track your portfolio and holdings
• Show profit/loss on your positions

💬 **Example commands:**
• "Price of Apple"
• "Buy 10 shares of Tesla"
• "Sell 5 AAPL"
• "/portfolio" - View your holdings

Just type your request naturally, and I'll help you!

Use /help anytime for more examples.
    """

    await update.message.reply_text(
        welcome_message,
        parse_mode=ParseMode.MARKDOWN,
    )


async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Handle the /help command.

    Args:
        update: Telegram update object
        context: Telegram context object
    """
    logger.info(f"User {update.effective_user.id} requested help")

    help_message = """
📖 **DigiChat Help**

**Available Commands:**
/start - Start the bot and see welcome message
/help - Show this help message
/portfolio - View your current holdings and P&L
/transactions - View your trading history

**How to use:**
Simply type your request in natural language.

📈 **Price Queries:**
• "Price of Tesla"
• "AAPL stock price"
• "How much is Amazon stock?"

💰 **Buy Orders:**
• "Buy 10 shares of Apple"
• "Buy 5 TSLA"
• "Purchase 3 shares of Microsoft"

💸 **Sell Orders:**
• "Sell 5 shares of Apple"
• "Sell 10 TSLA"
• "Sell 2 Microsoft"

📊 **Portfolio:**
• "/portfolio" - View all your holdings with P&L
• "/transactions" - View complete trading history

💡 **Supported Formats:**
• Company names: Apple, Tesla, Microsoft
• Ticker symbols: AAPL, TSLA, MSFT

**Note:** This is a simulated trading environment.
All transactions are tracked in your personal portfolio.

Happy investing! 📊💰
    """

    await update.message.reply_text(
        help_message,
        parse_mode=ParseMode.MARKDOWN
    )


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Handle incoming text messages and process financial queries.

    Args:
        update: Telegram update object
        context: Telegram context object
    """
    user = update.effective_user
    message_text = update.message.text

    logger.info(f"Received message from {user.id}: {message_text}")

    # Parse the query
    parsed = Query(message_text)

    # Handle greetings
    if parsed.intent == "GREETING":
        await update.message.reply_text(
            f"Hello {user.first_name}! 👋\n\n"
            "How can I help you with stock information today?\n"
            "Try asking me about any stock, "
            "like 'Price of Apple' or 'Show me TSLA'."
        )
        return

    # Handle help requests
    if parsed.intent == "HELP":
        await help_command(update, context)
        return

    # Process financial query
    if parsed.intent == "INFO" and parsed.ticker:
        await process_financial_query(update, parsed.ticker)
    elif parsed.intent == "BUY" and parsed.ticker:
        await process_buy_order(update, message_text, parsed.ticker)
    elif parsed.intent == "SELL" and parsed.ticker:
        await process_sell_order(update, message_text, parsed.ticker)
    else:
        # Unknown query
        await update.message.reply_text(
            "I'm not sure what you're asking about. 🤔\n\n"
            "Try asking me about a stock like:\n"
            "• 'Price of Apple'\n"
            "• 'Show me TSLA'\n"
            "• 'How did Microsoft do today?'\n\n"
            "Use /help for more examples!"
        )


async def process_financial_query(update: Update, ticker: str) -> None:
    """
    Process a financial query and send the response.

    Args:
        update: Telegram update object
        parsed: Parsed query dictionary
    """

    # Send "typing" action to show bot is working
    await update.message.chat.send_action("typing")

    # Fetch stock data
    stock_data = data_fetcher.get_stock_info(ticker)

    if not stock_data:
        logger.warning(f"No data found for ticker: {ticker}")
        await update.message.reply_text(
            f"Sorry, I couldn't retrieve data for '{ticker}'. 😕\n\n"
            "This could be because:\n"
            "• The ticker symbol doesn't exist\n"
            "• The stock is not available on Yahoo Finance\n"
            "• There's a temporary API issue\n\n"
            "Please try again or check the ticker symbol."
        )
        return

    # Format and send response
    message = data_fetcher.format_stock_message(stock_data)

    await update.message.reply_text(
        message,
        parse_mode=ParseMode.MARKDOWN
    )

    logger.info(
        "Successfully sent stock data for "
        f"{ticker} to user {update.effective_user.id}"
    )


async def error_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Handle errors in the bot.

    Args:
        update: Telegram update object
        context: Telegram context object
    """
    logger.error(f"Update {update} caused error: {context.error}")

    # Notify user of error
    if update and update.message:
        await update.message.reply_text(
            "Oops! Something went wrong. 😓\n\n"
            "Please try again in a moment. If the problem persists, "
            "the service might be temporarily unavailable."
        )


async def process_buy_order(update: Update, message: str, ticker: str) -> None:
    """
    Process a buy order.
    
    Args:
        update: Telegram update object
        message: Original message text
        ticker: Stock ticker symbol
    """
    user = update.effective_user
    
    # Send typing action
    await update.message.chat.send_action("typing")
    
    # Extract quantity from message (look for numbers)
    quantity = extract_quantity(message)
    
    if quantity is None or quantity <= 0:
        await update.message.reply_text(
            "❌ Please specify a valid quantity.\n\n"
            "Example: 'Buy 10 shares of Apple' or 'Buy 5 TSLA'"
        )
        return
    
    # Get current price
    stock_data = data_fetcher.get_stock_info(ticker)
    
    if not stock_data:
        await update.message.reply_text(
            f"❌ Sorry, I couldn't retrieve price data for '{ticker}'.\n"
            "Please check the ticker and try again."
        )
        return
    
    price = stock_data['current_price']
    company_name = stock_data['company_name']
    total_cost = quantity * price
    
    # Record the transaction
    txn_id = portfolio_db.queue_transaction(
        user_id=user.id,
        transaction_type='BUY',
        asset=ticker,
        quantity=quantity,
        price=price,
    )

    if txn_id:
        # Send pending confirmation with inline buttons
        pending_msg = f"""
🕒 **Pending Buy Order**

**DISCLAIMER:**
The actual execution price may vary due to slippage and market conditions.

📊 **{company_name}** ({ticker})
💰 **Quantity:** {quantity} shares
💵 **Price:** ${price:.2f} per share
💳 **Total Cost:** ${total_cost:.2f}

Your order is pending. Please confirm within 10 seconds to execute the transaction.
        """

        # Per-transaction callback data
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        "Confirm ✅",
                        callback_data=(
                            'confirm:' + txn_id
                        ),
                    ),
                    InlineKeyboardButton(
                        "Cancel ❌",
                        callback_data=(
                            'cancel:' + txn_id
                        ),
                    ),
                ]
            ]
        )

        sent_msg = await update.message.reply_text(
            pending_msg.strip(),
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=keyboard,
        )
        # schedule timeout cancellation if user doesn't confirm within 10s
        asyncio.create_task(
            _pending_timeout(sent_msg, txn_id, user.id, timeout=10)
        )
        logger.info(
            "User %s queued BUY %s %s (id=%s) @ $%s",
            user.id,
            quantity,
            ticker,
            txn_id,
            price,
        )
    else:
        await update.message.reply_text(
            "❌ Failed to record transaction. Please try again."
        )


async def process_sell_order(update: Update, message: str, ticker: str) -> None:
    """
    Process a sell order.
    
    Args:
        update: Telegram update object
        message: Original message text
        ticker: Stock ticker symbol
    """
    user = update.effective_user
    
    # Send typing action
    await update.message.chat.send_action("typing")
    
    # Extract quantity from message
    quantity = extract_quantity(message)
    
    if quantity is None or quantity <= 0:
        await update.message.reply_text(
            "❌ Please specify a valid quantity.\n\n"
            "Example: 'Sell 10 shares of Apple' or 'Sell 5 TSLA'"
        )
        return
    
    # Check if user has enough shares
    holdings = portfolio_db.get_user_holdings(user.id)
    
    if ticker not in holdings or holdings[ticker]['quantity'] < quantity:
        current_qty = holdings.get(ticker, {}).get('quantity', 0)
        await update.message.reply_text(
            f"❌ Insufficient shares!\n\n"
            f"You have {current_qty} shares of {ticker}.\n"
            f"Cannot sell {quantity} shares.\n\n"
            "Use /portfolio to view your holdings."
        )
        return
    
    # Get current price
    stock_data = data_fetcher.get_stock_info(ticker)
    
    if not stock_data:
        await update.message.reply_text(
            f"❌ Sorry, I couldn't retrieve price data for '{ticker}'.\n"
            "Please check the ticker and try again."
        )
        return
    
    price = stock_data['current_price']
    company_name = stock_data['company_name']
    total_value = quantity * price
    avg_buy_price = holdings[ticker]['avg_price']
    profit_loss = (price - avg_buy_price) * quantity
    profit_loss_pct = ((price - avg_buy_price) / avg_buy_price) * 100 if avg_buy_price > 0 else 0
    
    # Record the transaction
    txn_id = portfolio_db.queue_transaction(
        user_id=user.id,
        transaction_type='SELL',
        asset=ticker,
        quantity=quantity,
        price=price,
    )

    if txn_id:
        # Send pending confirmation with inline buttons
        pending_msg = f"""
🕒 **Pending Sell Order**

**DISCLAIMER:**
The actual execution price may vary due to slippage and market conditions.

📊 **{company_name}** ({ticker})
💰 **Quantity:** {quantity} shares
💵 **Price:** ${price:.2f} per share
💳 **Total Value:** ${total_value:.2f}

Your sell order is pending. Please confirm within 10 seconds to execute the transaction.
        """

        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        "Confirm ✅",
                        callback_data=('confirm:' + txn_id),
                    ),
                    InlineKeyboardButton(
                        "Cancel ❌",
                        callback_data=('cancel:' + txn_id),
                    ),
                ]
            ]
        )

        sent_msg = await update.message.reply_text(
            pending_msg.strip(),
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=keyboard,
        )
        # schedule timeout cancellation if user doesn't confirm within 10s
        asyncio.create_task(
            _pending_timeout(sent_msg, txn_id, user.id, timeout=10)
        )
        logger.info(
            "User %s queued SELL %s %s (id=%s) @ $%s",
            user.id,
            quantity,
            ticker,
            txn_id,
            price,
        )
    else:
        await update.message.reply_text(
            "❌ Failed to record transaction. Please try again."
        )


async def portfolio_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Handle the /portfolio command - show user's holdings.
    
    Args:
        update: Telegram update object
        context: Telegram context object
    """
    user = update.effective_user
    
    await update.message.chat.send_action("typing")
    
    holdings = portfolio_db.get_user_holdings(user.id)
    
    if not holdings:
        await update.message.reply_text(
            "📊 **Your Portfolio**\n\n"
            "You don't have any holdings yet.\n\n"
            "Start trading by sending commands like:\n"
            "• 'Buy 10 shares of Apple'\n"
            "• 'Buy 5 TSLA'\n\n"
            "Use /transactions to view your trading history."
        )
        return
    
    # Build portfolio message
    message = "📊 **Your Portfolio**\n\n"
    total_value = 0.0
    total_cost = 0.0
    
    for ticker, holding in holdings.items():
        qty = holding['quantity']
        avg_price = holding['avg_price']
        
        # Get current price
        stock_data = data_fetcher.get_stock_info(ticker)
        
        if stock_data:
            current_price = stock_data['current_price']
            position_value = qty * current_price
            position_cost = qty * avg_price
            pl = position_value - position_cost
            pl_pct = (pl / position_cost) * 100 if position_cost > 0 else 0
            
            total_value += position_value
            total_cost += position_cost
            
            pl_emoji = "📈" if pl >= 0 else "📉"
            pl_sign = "+" if pl >= 0 else ""
            
            message += f"""
**{ticker}**
  • Quantity: {qty} shares
  • Avg Price: ${avg_price:.2f}
  • Current: ${current_price:.2f}
  • Value: ${position_value:.2f}
  • {pl_emoji} P&L: {pl_sign}${pl:.2f} ({pl_sign}{pl_pct:.2f}%)

"""
    
    # Add summary
    total_pl = total_value - total_cost
    total_pl_pct = (total_pl / total_cost) * 100 if total_cost > 0 else 0
    summary_emoji = "📈" if total_pl >= 0 else "📉"
    summary_sign = "+" if total_pl >= 0 else ""
    
    message += f"""
**Summary:**
💰 Total Value: ${total_value:.2f}
💵 Total Cost: ${total_cost:.2f}
{summary_emoji} Total P&L: {summary_sign}${total_pl:.2f} ({summary_sign}{total_pl_pct:.2f}%)

_Use /transactions to view your trading history._
    """
    
    await update.message.reply_text(message.strip(), parse_mode=ParseMode.MARKDOWN)
    logger.info(f"User {user.id} viewed portfolio")


async def transactions_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Handle the /transactions command - show user's transaction history.
    
    Args:
        update: Telegram update object
        context: Telegram context object
    """
    user = update.effective_user
    
    await update.message.chat.send_action("typing")
    
    transactions = portfolio_db.get_user_transactions(user.id)
    
    if not transactions:
        await update.message.reply_text(
            "📜 **Transaction History**\n\n"
            "You haven't made any transactions yet.\n\n"
            "Start trading by sending commands like:\n"
            "• 'Buy 10 shares of Apple'\n"
            "• 'Sell 5 TSLA'"
        )
        return
    
    # Build transaction history message
    message = "📜 **Transaction History**\n\n"
    
    # Show last 20 transactions (most recent first)
    recent_transactions = list(reversed(transactions[-20:]))
    
    for txn in recent_transactions:
        txn_type = txn['type']
        emoji = "🟢" if txn_type == "BUY" else "🔴"
        
        message += f"""
{emoji} **{txn_type}** {txn['asset']}
  • Quantity: {txn['qty']} shares
  • Price: ${float(txn['price']):.2f}
  • Total: ${float(txn['qty']) * float(txn['price']):.2f}
  • Date: {txn['date']}

"""
    
    # Add summary stats
    total_buys = sum(1 for txn in transactions if txn['type'] == 'BUY')
    total_sells = sum(1 for txn in transactions if txn['type'] == 'SELL')
    
    message += f"""
**Summary:**
📊 Total Transactions: {len(transactions)}
🟢 Buys: {total_buys}
🔴 Sells: {total_sells}

_Showing last {len(recent_transactions)} transactions._
_Use /portfolio to view current holdings._
    """
    
    await update.message.reply_text(message.strip(), parse_mode=ParseMode.MARKDOWN)
    logger.info(f"User {user.id} viewed transaction history")


def extract_quantity(message: str) -> float:
    """
    Extract quantity from a message.
    
    Args:
        message: User message text
        
    Returns:
        Quantity as float, or None if not found
    """
    # Look for patterns like "10", "10 shares", "buy 5", etc.
    patterns = [
        r'(\d+\.?\d*)\s*shares?',  # "10 shares" or "10.5 shares"
        r'(?:buy|sell)\s+(\d+\.?\d*)',  # "buy 10" or "sell 5"
        r'(\d+\.?\d*)\s+(?:of|shares|stock)',  # "10 of" or "10 stock"
        r'\b(\d+\.?\d*)\b'  # Any number
    ]
    
    for pattern in patterns:
        match = re.search(pattern, message.lower())
        if match:
            try:
                return float(match.group(1))
            except (ValueError, IndexError):
                continue
async def callback_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle InlineKeyboard button presses for confirm/cancel actions.
    """
    query = update.callback_query
    if not query:
        return

    await query.answer()
    data = (query.data or '')
    user = query.from_user

    # Expect data in the form 'confirm:<txn_id>' or 'cancel:<txn_id>'
    if ':' not in data:
        await query.edit_message_text("Invalid action.")
        return

    action, txn_id = data.split(':', 1)
    action = action.lower()

    txn = portfolio_db.get_transaction_by_id(txn_id)
    if not txn:
        await query.edit_message_text(
            "Transaction not found or already processed."
        )
        return

    # Only the owner may confirm/cancel
    if str(txn.get('user')) != str(user.id):
        await query.edit_message_text(
            "You are not authorized to modify this transaction."
        )
        return

    asset = txn.get('asset')
    qty = float(txn.get('qty'))
    price = float(txn.get('price'))
    txn_type = txn.get('type')

    # compute avg buy price from executed txns before making changes
    holdings = portfolio_db.get_user_holdings(user.id)
    avg_buy_price = holdings.get(asset, {}).get('avg_price', 0.0)

    if action == 'confirm':
        confirmed = portfolio_db.confirm_transaction_by_id(txn_id, user.id)
        if not confirmed:
            await query.edit_message_text(
                "Failed to confirm transaction. Please try again."
            )
            return

        stock_info = data_fetcher.get_stock_info(asset)
        company_name = stock_info.get('company_name') if stock_info else asset

        if txn_type == 'BUY':
            total_cost = qty * price
            msg = (
                "✅ **Buy Order Executed!**\n\n"
                f"📊 **{company_name}** ({asset})\n"
                f"💰 **Quantity:** {qty} shares\n"
                f"💵 **Price:** ${price:.2f} per share\n"
                f"💳 **Total Cost:** ${total_cost:.2f}\n\n"
                "Your order has been executed successfully!\n"
                "Use /portfolio to view your holdings."
            )
        else:
            total_value = qty * price
            profit_loss = (price - avg_buy_price) * qty
            profit_loss_pct = (
                (price - avg_buy_price) / avg_buy_price * 100
                if avg_buy_price > 0
                else 0
            )
            pl_emoji = "📈" if profit_loss >= 0 else "📉"
            pl_sign = "+" if profit_loss >= 0 else ""

            msg = (
                "✅ **Sell Order Executed!**\n\n"
                f"📊 **{company_name}** ({asset})\n"
                f"💰 **Quantity:** {qty} shares\n"
                f"💵 **Price:** ${price:.2f} per share\n"
                f"💳 **Total Value:** ${total_value:.2f}\n\n"
                f"{pl_emoji} **P&L:** {pl_sign}${profit_loss:.2f} ("
                f"{pl_sign}{profit_loss_pct:.2f}% )\n"
                f"📊 **Avg Buy Price:** ${avg_buy_price:.2f}\n\n"
                "Your order has been executed successfully!\n"
                "Use /portfolio to view your remaining holdings."
            )

        await query.edit_message_text(msg, parse_mode=ParseMode.MARKDOWN)
        logger.info(
            "User %s confirmed %s %s %s @ $%s",
            user.id,
            txn_type,
            qty,
            asset,
            price,
        )

    elif action == 'cancel':
        cancelled = portfolio_db.cancel_transaction_by_id(txn_id, user.id)
        if not cancelled:
            await query.edit_message_text(
                "No pending transaction to cancel."
            )
            return

        await query.edit_message_text(
            "❌ Your pending transaction has been cancelled."
        )
        logger.info(
            "User %s cancelled pending transaction: %s",
            user.id,
            txn_id,
        )
    else:
        await query.edit_message_text("Unknown action.")


async def _pending_timeout(
    sent_msg,
    txn_id: str,
    user_id: int,
    timeout: int = 10,
) -> None:
    """
    Background task that waits `timeout` seconds and cancels the pending
    transaction if it is still PENDING. Edits the original message to notify
    the user that the txn timed out.
    """
    try:
        await asyncio.sleep(timeout)

        txn = portfolio_db.get_transaction_by_id(txn_id)
        if not txn:
            return

        if txn.get('status', '').upper() != 'PENDING':
            return

        cancelled = portfolio_db.cancel_transaction_by_id(txn_id, user_id)
        if not cancelled:
            return

        # Attempt to edit the message to indicate timeout cancellation.
        try:
            await sent_msg.edit_text(
                "❌ Your pending transaction timed out and was cancelled."
            )
        except Exception:
            # If editing fails (message already edited by user action), just log.
            logger.info(
                "Timeout cancel: message edit failed for txn id=%s",
                txn_id,
            )

        logger.info("Transaction id=%s cancelled due to timeout", txn_id)

    except Exception as e:
        logger.error(
            "Error in pending timeout task: %s",
            str(e),
            exc_info=True,
        )
