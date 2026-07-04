from decimal import Decimal
from pydantic import BaseModel
from web3 import Web3

# Connect to a public Ethereum RPC
# Using Cloudflare's public node for this skeleton
RPC_URL = "https://cloudflare-eth.com"
w3 = Web3(Web3.HTTPProvider(RPC_URL))

class CryptoBalance(BaseModel):
    wallet_address: str
    balance_eth: Decimal
    balance_usd: Decimal  # Estimated for now
    is_connected: bool

def get_wallet_balance(wallet_address: str) -> CryptoBalance:
    """Fetch the native ETH balance for a given wallet address."""
    if not w3.is_connected():
        return CryptoBalance(wallet_address=wallet_address, balance_eth=Decimal("0"), balance_usd=Decimal("0"), is_connected=False)
        
    try:
        checksum_address = w3.to_checksum_address(wallet_address)
        wei_balance = w3.eth.get_balance(checksum_address)
        eth_balance = Decimal(str(w3.from_wei(wei_balance, 'ether')))
        
        # In a real app, fetch live ETH price. Hardcoding 3000 USD for the skeleton.
        eth_price = Decimal("3000.00")
        usd_balance = eth_balance * eth_price
        
        return CryptoBalance(
            wallet_address=checksum_address,
            balance_eth=round(eth_balance, 4),
            balance_usd=round(usd_balance, 2),
            is_connected=True
        )
    except Exception as e:
        # Fallback if invalid address or RPC failure
        return CryptoBalance(wallet_address=wallet_address, balance_eth=Decimal("0"), balance_usd=Decimal("0"), is_connected=False)
