import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Database, Plus, Trash2, Upload, FileText, CheckCircle2, AlertCircle, Sparkles } from 'lucide-react';
import { API_BASE } from '../config';

interface Holding {
  id: number;
  ticker: string;
  exchange: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  unrealised_pnl: number;
}

type ImportTab = 'csv' | 'paste';

export const Data: React.FC = () => {
  const [holdings, setHoldings] = useState<Holding[]>([]);
  const [loading, setLoading] = useState(true);

  // Single add form
  const [ticker, setTicker] = useState('');
  const [exchange, setExchange] = useState('NSE');
  const [quantity, setQuantity] = useState('');
  const [avgCost, setAvgCost] = useState('');

  // Import state
  const [showImport, setShowImport] = useState(false);
  const [importTab, setImportTab] = useState<ImportTab>('csv');
  const [pasteText, setPasteText] = useState('');
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState<{ created: number; errors: string[] } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchHoldings = async () => {
    try {
      const token = localStorage.getItem('token');
      const res = await fetch(`${API_BASE}/data/holdings`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        setHoldings(await res.json());
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchHoldings(); }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const token = localStorage.getItem('token');
      const res = await fetch(`${API_BASE}/data/holdings`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          ticker,
          exchange,
          quantity: parseFloat(quantity),
          avg_cost: parseFloat(avgCost)
        })
      });
      if (res.ok) {
        fetchHoldings();
        setTicker('');
        setQuantity('');
        setAvgCost('');
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      const token = localStorage.getItem('token');
      const res = await fetch(`${API_BASE}/data/holdings/${id}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) fetchHoldings();
    } catch (e) {
      console.error(e);
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      const text = ev.target?.result as string;
      setPasteText(text);
      setImportTab('paste'); // Switch to paste tab to show content
    };
    reader.readAsText(file);
    // Reset file input so same file can be re-selected
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleImport = async () => {
    if (!pasteText.trim()) return;
    setImporting(true);
    setImportResult(null);
    try {
      const token = localStorage.getItem('token');
      const res = await fetch(`${API_BASE}/data/holdings/import`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ csv_text: pasteText })
      });
      const data = await res.json();
      if (res.ok) {
        setImportResult({ created: data.created, errors: data.errors || [] });
        fetchHoldings();
        if (data.created > 0 && (data.errors || []).length === 0) {
          setTimeout(() => {
            setPasteText('');
            setShowImport(false);
            setImportResult(null);
          }, 2000);
        }
      } else {
        setImportResult({ created: 0, errors: [data.detail || 'Import failed'] });
      }
    } catch (e) {
      setImportResult({ created: 0, errors: ['Network error. Is the backend running?'] });
    } finally {
      setImporting(false);
    }
  };

  const sampleCSV = `ticker,exchange,quantity,avg_cost
RELIANCE,NSE,10,2450.50
HDFCBANK,NSE,25,1680.00
TCS,NSE,8,3520.75
INFY,NSE,15,1425.30
ICICIBANK,NSE,20,1050.00
ITC,NSE,100,440.25
TATAMOTORS,NSE,18,950.00
PPFAS-FLEXI-MF,MF,245.32,58.70
MIRAE-LARGECAP-MF,MF,512.08,42.15
SBI-SMALLCAP-MF,MF,180.50,125.40
AXIS-BLUECHIP-MF,MF,340.00,50.80
HDFC-MIDCAP-MF,MF,290.75,88.60
NIFTYBEES,NSE,50,265.40
GOLDBEES,NSE,100,58.90
LIQUIDBEES,NSE,200,1000.00
SBI-FD-2026,FD,1,500000.00
HDFC-FD-2027,FD,1,300000.00
PPF,GOV,1,850000.00
EPF,GOV,1,620000.00
NPS-TIER1,GOV,1,180000.00
SSY,GOV,1,200000.00
RBI-SGB-2029,GOV,10,5090.00
PHYSICAL-GOLD-24K,GOLD,15,6200.00
DIGITAL-GOLD,GOLD,5,7150.00
BTC,CRYPTO,0.025,4500000.00
ETH,CRYPTO,0.8,250000.00
SOL,CRYPTO,5,12500.00
FLAT-MUMBAI,REAL-ESTATE,1,7500000.00
PLOT-PUNE,REAL-ESTATE,1,2200000.00
LIC-JEEVAN-ANAND,INSURANCE,1,380000.00
HOME-LOAN,DEBT,1,-4200000.00
CAR-LOAN,DEBT,1,-580000.00
CREDIT-CARD,DEBT,1,-45000.00
SAVINGS-HDFC,BANK,1,285000.00
SAVINGS-SBI,BANK,1,120000.00
EMERGENCY-FUND-FD,FD,1,600000.00`;

  const [loadingMock, setLoadingMock] = useState(false);

  const loadMockData = async () => {
    setLoadingMock(true);
    try {
      const token = localStorage.getItem('token');
      const res = await fetch(`${API_BASE}/data/holdings/import`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ csv_text: sampleCSV })
      });
      if (res.ok) {
        fetchHoldings();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoadingMock(false);
    }
  };

  return (
    <div className="flex-1 h-screen overflow-y-auto bg-background p-6 md:p-10">
      <div className="max-w-4xl mx-auto space-y-8">

        <header className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-white tracking-tight flex items-center gap-2">
              <Database className="w-5 h-5 text-blue-500" />
              My Data
            </h1>
            <p className="text-secondaryText text-sm mt-1">Manage your holdings for the Copilot to analyze.</p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={loadMockData}
              disabled={loadingMock}
              className="px-4 py-2 text-sm font-medium rounded-lg flex items-center gap-2 transition-all bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white disabled:opacity-50"
            >
              <Sparkles size={16} />
              {loadingMock ? 'Loading...' : 'Load Demo Data'}
            </button>
            <button
              onClick={() => { setShowImport(!showImport); setImportResult(null); }}
              className={`px-4 py-2 text-sm font-medium rounded-lg flex items-center gap-2 transition-all ${
                showImport
                  ? 'bg-white/5 text-white border border-white/10'
                  : 'bg-[#1a1a1a] hover:bg-[#222] border border-[#333] text-white'
              }`}
            >
              <Upload size={16} />
              {showImport ? 'Hide Import' : 'Bulk Import'}
            </button>
          </div>
        </header>

        {/* Bulk Import Panel */}
        <AnimatePresence>
          {showImport && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="overflow-hidden"
            >
              <div className="bg-[#0a0a0a] border border-blue-500/20 p-6 rounded-2xl space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-medium text-white flex items-center gap-2">
                    <FileText size={16} className="text-blue-500" />
                    Import Holdings
                  </h2>
                  <div className="flex gap-1 bg-[#111] rounded-lg p-0.5">
                    <button
                      onClick={() => setImportTab('csv')}
                      className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                        importTab === 'csv' ? 'bg-blue-600 text-white' : 'text-secondaryText hover:text-white'
                      }`}
                    >
                      Upload CSV
                    </button>
                    <button
                      onClick={() => setImportTab('paste')}
                      className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                        importTab === 'paste' ? 'bg-blue-600 text-white' : 'text-secondaryText hover:text-white'
                      }`}
                    >
                      Paste Data
                    </button>
                  </div>
                </div>

                {importTab === 'csv' ? (
                  <div className="space-y-3">
                    <div
                      onClick={() => fileInputRef.current?.click()}
                      className="border-2 border-dashed border-[#333] hover:border-blue-500/40 rounded-xl p-8 text-center cursor-pointer transition-colors group"
                    >
                      <Upload className="w-8 h-8 mx-auto mb-3 text-secondaryText group-hover:text-blue-500 transition-colors" />
                      <p className="text-sm text-white mb-1">Click to upload a CSV file</p>
                      <p className="text-xs text-secondaryText">
                        Accepts .csv with columns: ticker, quantity, avg_cost
                      </p>
                    </div>
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".csv,.txt"
                      onChange={handleFileUpload}
                      className="hidden"
                    />
                    <p className="text-xs text-secondaryText">
                      Or download a{' '}
                      <button
                        onClick={() => { setPasteText(sampleCSV); setImportTab('paste'); }}
                        className="text-blue-500 hover:underline"
                      >
                        sample template
                      </button>
                      {' '}to get started.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    <textarea
                      value={pasteText}
                      onChange={(e) => setPasteText(e.target.value)}
                      placeholder={`Paste your CSV data here...\n\nticker,exchange,quantity,avg_cost\nRELIANCE,NSE,10,2450.50\nHDFCBANK,NSE,25,1680.00`}
                      rows={8}
                      className="w-full bg-[#111] border border-[#333] rounded-lg px-4 py-3 text-sm text-white font-mono focus:outline-none focus:border-blue-500 resize-none"
                    />
                    <div className="flex items-center justify-between">
                      <p className="text-xs text-secondaryText">
                        Must have a header row. Supports columns: ticker/symbol, quantity/qty, avg_cost/price
                      </p>
                      <div className="flex gap-2">
                        {pasteText && (
                          <button
                            onClick={() => setPasteText('')}
                            className="px-3 py-1.5 text-xs text-secondaryText hover:text-white transition-colors"
                          >
                            Clear
                          </button>
                        )}
                        <button
                          onClick={handleImport}
                          disabled={!pasteText.trim() || importing}
                          className="px-4 py-1.5 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-600/30 disabled:text-white/30 text-white text-xs font-medium rounded-lg transition-colors flex items-center gap-2"
                        >
                          {importing ? 'Importing...' : 'Import'}
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                {/* Import Result */}
                <AnimatePresence>
                  {importResult && (
                    <motion.div
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0 }}
                    >
                      {importResult.created > 0 && (
                        <div className="flex items-center gap-2 p-3 bg-green-500/10 border border-green-500/20 rounded-lg">
                          <CheckCircle2 className="w-4 h-4 text-green-500 shrink-0" />
                          <span className="text-sm text-green-400">
                            Successfully imported {importResult.created} holding{importResult.created > 1 ? 's' : ''}!
                          </span>
                        </div>
                      )}
                      {importResult.errors.length > 0 && (
                        <div className="mt-2 p-3 bg-red-500/10 border border-red-500/20 rounded-lg">
                          <div className="flex items-center gap-2 mb-1">
                            <AlertCircle className="w-4 h-4 text-red-500 shrink-0" />
                            <span className="text-sm text-red-400 font-medium">
                              {importResult.errors.length} error{importResult.errors.length > 1 ? 's' : ''}
                            </span>
                          </div>
                          <ul className="ml-6 space-y-0.5">
                            {importResult.errors.map((err, i) => (
                              <li key={i} className="text-xs text-red-400/80">{err}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Single Add Form */}
        <div className="bg-[#0a0a0a] border border-border p-6 rounded-2xl">
          <h2 className="text-sm font-medium text-white mb-4">Add Holding</h2>
          <form onSubmit={handleAdd} className="grid grid-cols-1 md:grid-cols-5 gap-4 items-end">
            <div>
              <label className="text-xs text-secondaryText mb-1.5 block">Ticker</label>
              <input
                required
                value={ticker}
                onChange={e => setTicker(e.target.value)}
                placeholder="HDFCBANK"
                className="w-full bg-[#111] border border-[#333] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label className="text-xs text-secondaryText mb-1.5 block">Exchange</label>
              <input
                required
                value={exchange}
                onChange={e => setExchange(e.target.value)}
                className="w-full bg-[#111] border border-[#333] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label className="text-xs text-secondaryText mb-1.5 block">Quantity</label>
              <input
                type="number"
                step="0.01"
                required
                value={quantity}
                onChange={e => setQuantity(e.target.value)}
                className="w-full bg-[#111] border border-[#333] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label className="text-xs text-secondaryText mb-1.5 block">Avg Cost</label>
              <input
                type="number"
                step="0.01"
                required
                value={avgCost}
                onChange={e => setAvgCost(e.target.value)}
                className="w-full bg-[#111] border border-[#333] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <button type="submit" className="bg-blue-600 hover:bg-blue-700 text-white font-medium text-sm py-2 rounded-lg transition-colors flex items-center justify-center gap-2">
              <Plus size={16} /> Add
            </button>
          </form>
        </div>

        {/* Holdings Table */}
        <div className="bg-[#0a0a0a] border border-border rounded-2xl overflow-hidden">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-border bg-[#111]">
                <th className="py-3 px-4 text-xs font-medium text-secondaryText">Asset</th>
                <th className="py-3 px-4 text-xs font-medium text-secondaryText text-right">Quantity</th>
                <th className="py-3 px-4 text-xs font-medium text-secondaryText text-right">Avg Cost</th>
                <th className="py-3 px-4 text-xs font-medium text-secondaryText text-right">Total Invested</th>
                <th className="py-3 px-4"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {loading ? (
                <tr><td colSpan={5} className="p-4 text-center text-sm text-secondaryText">Loading...</td></tr>
              ) : holdings.length === 0 ? (
                <tr><td colSpan={5} className="p-8 text-center text-sm text-secondaryText">No holdings yet. Add your first asset above or use Bulk Import.</td></tr>
              ) : (
                holdings.map((h) => (
                  <motion.tr initial={{ opacity: 0 }} animate={{ opacity: 1 }} key={h.id} className="hover:bg-white/[0.02]">
                    <td className="py-3 px-4">
                      <div className="text-sm font-medium text-white">{h.ticker}</div>
                      <div className="text-xs text-secondaryText">{h.exchange}</div>
                    </td>
                    <td className="py-3 px-4 text-sm text-white text-right">{h.quantity}</td>
                    <td className="py-3 px-4 text-sm text-white text-right">₹{h.avg_cost.toLocaleString()}</td>
                    <td className="py-3 px-4 text-sm text-white text-right font-medium">
                      ₹{(h.quantity * h.avg_cost).toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button onClick={() => handleDelete(h.id)} className="p-1.5 text-secondaryText hover:text-red-500 transition-colors">
                        <Trash2 size={16} />
                      </button>
                    </td>
                  </motion.tr>
                ))
              )}
            </tbody>
          </table>
        </div>

      </div>
    </div>
  );
};
