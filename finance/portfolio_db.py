"""
Portfolio Database - CSV-based storage for buy/sell transactions
Maintains a simple sheet-like database of user trading activity.
"""
import csv
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import uuid

import pandas as pd

from utils.logger import setup_logger

logger = setup_logger(__name__)


class PortfolioDB:
    """
    Simple CSV-based database for storing user portfolio transactions.
    
    Schema: [date, user, type, asset, qty, price]
    """
    
    def __init__(self, db_path: str = "data/portfolio.csv"):
        """
        Initialize the portfolio database.
        
        Args:
            db_path: Path to the CSV file (default: data/portfolio.csv)
        """
        self.db_path = Path(db_path)
        # include an 'id' column for per-transaction identifiers
        self.headers = [
            'id', 'date', 'user', 'type', 'asset', 'qty', 'price', 'status'
        ]
        
        # Create data directory if it doesn't exist
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create CSV file with headers if it doesn't exist
        if not self.db_path.exists():
            self._create_db()
            logger.info(f"Created new portfolio database at {self.db_path}")
        else:
            logger.info(f"Using existing portfolio database at {self.db_path}")
    
    def _create_db(self) -> None:
        """Create a new CSV file with headers."""
        with open(self.db_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=self.headers)
            writer.writeheader()         
    
    def queue_transaction(
        self,
        user_id: int,
        transaction_type: str,
        asset: str,
        quantity: float,
        price: float
    ) -> bool:
        """
        Add a new transaction to the database.
        
        Args:
            user_id: Telegram user ID
            transaction_type: 'BUY' or 'SELL'
            asset: Stock ticker symbol (e.g., 'AAPL')
            quantity: Number of shares
            price: Price per share
            
        Returns:
            True if successful, False otherwise
        """
        try:
            txn_id = uuid.uuid4().hex
            transaction = {
                'id': txn_id,
                'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'user': str(user_id),
                'type': transaction_type.upper(),
                'asset': asset.upper(),
                'qty': str(quantity),
                'price': str(price),
                'status': 'PENDING'
            }

            # If file exists but doesn't have the new header, DictWriter will
            # still write the full header when opening in append mode only if
            # the header matches; to be safe, always open and append the row
            with open(self.db_path, 'a', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.headers)
                # If file was just created the header will be present; appending
                # a row with keys not present in the existing CSV header will
                # still work but older rows won't have an 'id' value.
                writer.writerow(transaction)

            logger.info(
                f"Transaction queued (id={txn_id}): {transaction_type} {quantity} "
                f"{asset} @ ${price} for user {user_id} (pending)."
            )
            # return the transaction id for per-txn callbacks
            return txn_id

        except Exception as e:
            logger.error(f"Error adding transaction: {str(e)}", exc_info=True)
            return None
    
    def get_user_transactions(self, user_id: int) -> List[Dict[str, str]]:
        """
        Get all transactions for a specific user.
        
        Args:
            user_id: Telegram user ID
            
        Returns:
            List of transaction dictionaries
        """
        try:
            temp = pd.read_csv(self.db_path)

            temp = (
                temp
                .loc[
                    (temp['user'] == user_id) & (temp['status'] == 'EXECUTED')
                ]
            )

            transactions = temp.to_dict(orient='records')
            
            logger.info(f"Retrieved {len(transactions)} transactions for user {user_id}")
            return transactions
            
        except Exception as e:
            logger.error(f"Error reading transactions: {str(e)}", exc_info=True)
            return []
    
    def get_user_holdings(self, user_id: int) -> Dict[str, Dict[str, float]]:
        """
        Calculate current holdings for a user.
        
        Args:
            user_id: Telegram user ID
            
        Returns:
            Dictionary of {ticker: {'quantity': float, 'avg_price': float}}
        """
        transactions = self.get_user_transactions(user_id)
        holdings = {}
        
        for txn in transactions:
            asset = txn['asset']
            qty = float(txn['qty'])
            price = float(txn['price'])
            
            if asset not in holdings:
                holdings[asset] = {'quantity': 0.0, 'total_cost': 0.0, 'avg_price': 0.0}
            
            if txn['type'] == 'BUY':
                holdings[asset]['quantity'] += qty
                holdings[asset]['total_cost'] += qty * price
            elif txn['type'] == 'SELL':
                holdings[asset]['quantity'] -= qty
                # Reduce total cost proportionally
                if holdings[asset]['quantity'] > 0:
                    holdings[asset]['total_cost'] -= qty * holdings[asset]['avg_price']
            
            # Calculate average price
            if holdings[asset]['quantity'] > 0:
                holdings[asset]['avg_price'] = holdings[asset]['total_cost'] / holdings[asset]['quantity']
            else:
                holdings[asset]['avg_price'] = 0.0
        
        # Remove assets with zero holdings
        holdings = {k: v for k, v in holdings.items() if v['quantity'] > 0}
        
        logger.info(f"Calculated holdings for user {user_id}: {len(holdings)} positions")
        return holdings
    
    def get_all_transactions(self) -> List[Dict[str, str]]:
        """
        Get all transactions from the database.
        
        Returns:
            List of all transaction dictionaries
        """
        try:
            transactions = []
            with open(self.db_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                transactions = list(reader)
            
            logger.info(f"Retrieved {len(transactions)} total transactions")
            return transactions
            
        except Exception as e:
            logger.error(f"Error reading all transactions: {str(e)}", exc_info=True)
            return []
    
    def clear_user_transactions(self, user_id: int) -> bool:
        """
        Clear all transactions for a specific user (for testing).
        
        Args:
            user_id: Telegram user ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            all_transactions = self.get_all_transactions()
            remaining = [txn for txn in all_transactions if txn['user'] != str(user_id)]
            
            # Rewrite the file
            with open(self.db_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.headers)
                writer.writeheader()
                writer.writerows(remaining)
            
            logger.info(f"Cleared transactions for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error clearing user transactions: {str(e)}", exc_info=True)
            return False

    def get_last_transaction(self, user_id: int) -> Optional[Dict[str, str]]:
        """
        Get the most recent PENDING transaction for a user.

        Args:
            user_id: Telegram user ID

        Returns:
            Transaction dict or None if not found
        """
        try:
            all_txns = self.get_all_transactions()
            # Filter by user and PENDING status. Use get() to handle older rows
            user_pending = [
                txn for txn in all_txns
                if str(txn.get('user', '')) == str(user_id)
                and txn.get('status', '').upper() == 'PENDING'
            ]
            if not user_pending:
                return None
            return user_pending[-1]
        except Exception as e:
            logger.error(
                f"Error getting last transaction: {str(e)}",
                exc_info=True
            )
            return None

    def confirm_last_transaction(self, user_id: int) -> Optional[Dict[str, str]]:
        """
        Mark the most recent PENDING transaction for a user as EXECUTED.

        Args:
            user_id: Telegram user ID

        Returns:
            The updated transaction dict if confirmed, otherwise None
        """
        try:
            updated = None
            with open(self.db_path, 'r', newline='') as f:
                reader = list(csv.DictReader(f))

            # iterate reversed to find last pending for this user
            for i in range(len(reader) - 1, -1, -1):
                txn = reader[i]
                if str(txn.get('user', '')) == str(user_id) and txn.get('status', '').upper() == 'PENDING':
                    reader[i]['status'] = 'EXECUTED'
                    updated = reader[i]
                    break

            if not updated:
                return None

            # write back
            with open(self.db_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.headers)
                writer.writeheader()
                writer.writerows(reader)

            logger.info(f"Confirmed transaction for user {user_id}: {updated}")
            return updated

        except Exception as e:
            logger.error(
                f"Error confirming transaction: {str(e)}",
                exc_info=True
            )
            return None

    def cancel_last_transaction(self, user_id: int) -> Optional[Dict[str, str]]:
        """
        Mark the most recent PENDING transaction for a user as CANCELLED.

        Args:
            user_id: Telegram user ID

        Returns:
            The updated transaction dict if cancelled, otherwise None
        """
        try:
            updated = None
            with open(self.db_path, 'r', newline='') as f:
                reader = list(csv.DictReader(f))

            for i in range(len(reader) - 1, -1, -1):
                txn = reader[i]
                if str(txn.get('user', '')) == str(user_id) and txn.get('status', '').upper() == 'PENDING':
                    reader[i]['status'] = 'CANCELLED'
                    updated = reader[i]
                    break

            if not updated:
                return None

            with open(self.db_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.headers)
                writer.writeheader()
                writer.writerows(reader)

            logger.info(f"Cancelled transaction for user {user_id}: {updated}")
            return updated

        except Exception as e:
            logger.error(
                f"Error cancelling transaction: {str(e)}",
                exc_info=True
            )
            return None

    def get_transaction_by_id(self, txn_id: str) -> Optional[Dict[str, str]]:
        """
        Retrieve a transaction by its id.
        """
        try:
            all_txns = self.get_all_transactions()
            for txn in all_txns:
                if txn.get('id') == txn_id:
                    return txn
            return None
        except Exception as e:
            logger.error(f"Error fetching transaction by id: {str(e)}", exc_info=True)
            return None

    def confirm_transaction_by_id(self, txn_id: str, user_id: int) -> Optional[Dict[str, str]]:
        """
        Confirm a specific transaction by id (mark as EXECUTED).
        Validates that the txn belongs to the given user_id.
        """
        try:
            updated = None
            with open(self.db_path, 'r', newline='') as f:
                reader = list(csv.DictReader(f))

            for i in range(len(reader)):
                txn = reader[i]
                if txn.get('id') == txn_id:
                    if str(txn.get('user', '')) != str(user_id):
                        return None
                    if txn.get('status', '').upper() != 'PENDING':
                        return None
                    reader[i]['status'] = 'EXECUTED'
                    updated = reader[i]
                    break

            if not updated:
                return None

            with open(self.db_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.headers)
                writer.writeheader()
                writer.writerows(reader)

            logger.info(f"Confirmed transaction id={txn_id} for user {user_id}")
            return updated

        except Exception as e:
            logger.error(f"Error confirming transaction by id: {str(e)}", exc_info=True)
            return None

    def cancel_transaction_by_id(self, txn_id: str, user_id: int) -> Optional[Dict[str, str]]:
        """
        Cancel a specific transaction by id (mark as CANCELLED).
        Validates that the txn belongs to the given user_id.
        """
        try:
            updated = None
            with open(self.db_path, 'r', newline='') as f:
                reader = list(csv.DictReader(f))

            for i in range(len(reader)):
                txn = reader[i]
                if txn.get('id') == txn_id:
                    if str(txn.get('user', '')) != str(user_id):
                        return None
                    if txn.get('status', '').upper() != 'PENDING':
                        return None
                    reader[i]['status'] = 'CANCELLED'
                    updated = reader[i]
                    break

            if not updated:
                return None

            with open(self.db_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.headers)
                writer.writeheader()
                writer.writerows(reader)

            logger.info(f"Cancelled transaction id={txn_id} for user {user_id}")
            return updated

        except Exception as e:
            logger.error(f"Error cancelling transaction by id: {str(e)}", exc_info=True)
            return None
