import { useState, useEffect } from 'react';
import { ethers } from 'ethers';

export function useWeb3() {
  const [address, setAddress] = useState<string | null>(null);
  const [balance, setBalance] = useState<string | null>(null);
  const [isConnecting, setIsConnecting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const connectWallet = async () => {
    setIsConnecting(true);
    setError(null);
    try {
      if (typeof window !== 'undefined' && (window as any).ethereum) {
        // Request account access
        const provider = new ethers.BrowserProvider((window as any).ethereum);
        const accounts = await provider.send('eth_requestAccounts', []);
        
        if (accounts.length > 0) {
          const userAddress = accounts[0];
          setAddress(userAddress);
          
          // Fetch balance
          const balanceWei = await provider.getBalance(userAddress);
          const balanceEth = ethers.formatEther(balanceWei);
          setBalance(parseFloat(balanceEth).toFixed(4));
        }
      } else {
        setError('Please install MetaMask or another Web3 wallet to connect.');
      }
    } catch (err: any) {
      console.error('Wallet connection error:', err);
      setError(err.message || 'Failed to connect wallet');
    } finally {
      setIsConnecting(false);
    }
  };

  const disconnectWallet = () => {
    setAddress(null);
    setBalance(null);
  };

  // Optional: listen for account changes
  useEffect(() => {
    if (typeof window !== 'undefined' && (window as any).ethereum) {
      const handleAccountsChanged = (accounts: string[]) => {
        if (accounts.length === 0) {
          disconnectWallet();
        } else {
          setAddress(accounts[0]);
          // Re-fetch balance here if needed
        }
      };
      
      (window as any).ethereum.on('accountsChanged', handleAccountsChanged);
      
      return () => {
        if ((window as any).ethereum.removeListener) {
          (window as any).ethereum.removeListener('accountsChanged', handleAccountsChanged);
        }
      };
    }
  }, []);

  return { address, balance, isConnecting, error, connectWallet, disconnectWallet };
}
