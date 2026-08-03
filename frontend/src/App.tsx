import './styles.css';
import { AnalysisInput } from './components/AnalysisInput';

function App() {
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
          <p>Check a destination before you open it.</p>
        </div>
        <AnalysisInput />
      </main>
    </div>
  );
}

export default App;
