import { useState } from 'react';
import './styles.css';
import { AnalysisInput, type AnalysisClient } from './components/AnalysisInput';
import { AnalysisResultCard } from './components/AnalysisResultCard';
import { AnalysisResultV2 } from './components/AnalysisResultV2';
import { apiClient } from './services/apiClient';
import type { AnalysisResult } from './types/api';
import type { AnalysisViewModel } from './types/analysis';

interface AppProps {
  client?: AnalysisClient;
}

const defaultClient: AnalysisClient = {
  analyzeQr: (file) => apiClient.analyzeQrV2(file),
};

function isAnalysisViewModel(result: AnalysisResult | AnalysisViewModel): result is AnalysisViewModel {
  return 'analysisId' in result && 'payload' in result;
}

function App({ client }: AppProps) {
  const [result, setResult] = useState<AnalysisResult | AnalysisViewModel | null>(null);

  return (
    <div className="app-shell">
      <header className="app-header">
        <span className="app-mark" aria-hidden="true">
          QR
        </span>
        <div>
          <p className="app-kicker">FIT5238 Iteration 2</p>
          <h1>QR Risk Agent</h1>
        </div>
        </header>
      <main className="app-main" aria-label="QR risk analysis application">
        <div className="workspace-intro">
          <p>Upload a QR code image to check its destination before you open it.</p>
        </div>
        <AnalysisInput
          client={client ?? defaultClient}
          onAnalysisAttempt={() => setResult(null)}
          onSuccess={setResult}
          onError={() => setResult(null)}
        />
        {result ? (
          isAnalysisViewModel(result) ? (
            <AnalysisResultV2 result={result} />
          ) : (
            <AnalysisResultCard result={result} />
          )
        ) : null}
      </main>
    </div>
  );
}

export default App;
