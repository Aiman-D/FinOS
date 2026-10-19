import React, { useState, useEffect } from 'react';
import { AlertTriangle, X } from 'lucide-react';

export const DisclaimerBanner: React.FC = () => {
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    const isDismissed = sessionStorage.getItem('finos_disclaimer_dismissed');
    if (isDismissed === 'true') {
      setDismissed(true);
    }
  }, []);

  const handleDismiss = () => {
    sessionStorage.setItem('finos_disclaimer_dismissed', 'true');
    setDismissed(true);
  };

  if (dismissed) {
    return null;
  }

  return (
    <div
      role="alert"
      className="bg-amber-950/40 border-b border-amber-500/20 px-4 py-2 text-xs text-amber-200/90 flex items-center justify-between z-50 backdrop-blur-sm"
    >
      <div className="flex items-center gap-2 max-w-5xl mx-auto flex-1">
        <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
        <p className="leading-tight">
          <strong className="font-semibold text-amber-300">Regulatory Disclaimer:</strong> FinOS is an educational and quantitative simulation tool, not a SEBI-registered investment advisory service. All calculations, regime comparisons, and autopilot simulations are strictly for informational and demonstration purposes.
        </p>
      </div>
      <button
        onClick={handleDismiss}
        aria-label="Dismiss disclaimer"
        className="ml-3 p-1 text-amber-300/70 hover:text-amber-200 hover:bg-amber-500/10 rounded transition-colors shrink-0"
      >
        <X className="w-3.5 h-3.5" />
      </button>
    </div>
  );
};
