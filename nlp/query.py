"""
File Name: query.py
Author: Cedric McKeever
Date: 2025-10-18
Description:
A query object which contains attributes such as `intent`.
"""

# ----------------------------------------------------------------------------
# ============================== IMPORTS =====================================
# ----------------------------------------------------------------------------
# First Party Imports
import os
from typing import Literal

# Third Party Imports
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, field_validator

# Local Imports
from utils.logger import setup_logger

# Get logger
logger = setup_logger(__name__)

# Initialize OpenAI client
load_dotenv()
try:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    logger.info("OpenAI client successfully initialized")
except Exception as e:
    logger.error(f"Failed to initialize OpenAI client: {e}")
    raise e

# ----------------------------------------------------------------------------
# ============================= CONSTANTS ====================================
# ----------------------------------------------------------------------------
# Use this to control allowed intent types
INTENT_TYPES = ['BUY', 'SELL', 'INFO', 'HELP', 'GREETING', None]

# ----------------------------------------------------------------------------
# ============================== CLASSES =====================================
# ----------------------------------------------------------------------------


class ParsedResult(BaseModel):
    """
    Pydantic model for query classification results.
    (basically just forces chatGPT to return these fields)
    """
    intent: Literal[*INTENT_TYPES]  # type: ignore (mypy: ignore)
    ticker: str | None

    # Ensure ticker is uppercase if present
    @field_validator('ticker')
    @classmethod
    def uppercase_ticker(cls, v: str | None) -> str | None:
        """Convert ticker to uppercase if present."""
        return v.upper() if v else None


class Query:
    """
    This class encapsulates the original user message and the structured fields
    extracted from it (for example, detected intent and any ticker or company
    name mentioned).

    Attributes
    ----------
    intent : str or None
        The inferred intent of the query (eg: 'buy', 'info'..).
        May be None if intent has not yet been determined.
    msg : str
        The original, unmodified user message.
    ticker : str or None
        Extracted ticker symbol (typically normalized to uppercase) or
        company name if one was identified in the message. May be None if no
        ticker/company was found.

    Examples
    --------
    >>> q = Query("What's the price of AAPL?")
    >>> q.msg
    "What's the price of AAPL?"
    >>> q.intent
    "price_lookup"
    >>> q.ticker
    "AAPL"
    """

    def __init__(self, message: str) -> None:
        self.msg = message

        parsed_result = self._parse()
        self.intent = parsed_result.intent
        self.ticker = parsed_result.ticker

    def _parse(self) -> ParsedResult:
        """
        Parse the original message to extract intent and ticker.
        """

        logger.debug(f"Parsing message: {self.msg}")

        system_prompt = (
            "Extract the user's intent and ticker. "
            "Return only JSON matching the ParsedResult schema. "
            f"intent must be one of {INTENT_TYPES}. "
            "ticker must be a valid Yahoo Finance ticker or null."
        )

        response = client.chat.completions.parse(
            model="gpt-5-nano",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": self.msg},
            ],
            response_format=ParsedResult,  # Enforce structured output
        )

        parsed = response.choices[0].message.parsed

        logger.info(f"Parsed intent: {parsed.intent}, ticker: {parsed.ticker}")

        return parsed


# ----------------------------------------------------------------------------
# ============================= FUNCTIONS ====================================
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
# =============================== MAIN =======================================
# ----------------------------------------------------------------------------
if __name__ == '__main__':
    """Intended for informal testing of the Query class."""

    print("\n===================== NLP TEST WINDOW ========================\n")
    print('Try out different queries to see how they are parsed:\n')
    while True:
        q = input("\nEnter a query (CTRL+C to exit): ")
        query = Query(q)
