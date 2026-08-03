import { useState } from 'react';
import './styles.css';
import { AnalysisInput, type AnalysisClient } from './components/AnalysisInput';
import { AnalysisResultCard } from './components/AnalysisResultCard';
import type { AnalysisResult } from './types/api';

interface AppProps {
  client?: AnalysisClient;
}

function App({ client }: AppProps) {
  const [result, setResult] = useState<AnalysisResult | null>(null);

  return (
    <div className="app-shell">
      <header className="app-header">
        <span className="app-mark" aria-hidden="true">
          QR
        </span>
        <div>
          <p className="app-kicker">FIT5238 Iteration 1</p>
          <h1>QR Risk Agent</h1>
        </div>
        </header>
      <main className="app-main" aria-label="QR risk analysis application">
        <div className="workspace-intro">
          <p>Upload a QR code image to check its destination before you open it.</p>
        </div>
        <AnalysisInput
          client={client}
          onAnalysisAttempt={() => setResult(null)}
          onSuccess={setResult}
          onError={() => setResult(null)}
        />
        {result ? <AnalysisResultCard result={result} /> : null}
      </main>
    </div>
  );
}

export default App;
