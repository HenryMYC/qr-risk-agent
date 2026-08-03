import './styles.css';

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
      <main className="app-main" aria-label="QR risk analysis application" />
    </div>
  );
}

export default App;
