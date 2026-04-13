import { Routes, Route, Link } from "react-router-dom";
import DealsPage from "./pages/DealsPage";
import AlertsPage from "./pages/AlertsPage";
import "./App.css";

function App() {
  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <Link to="/" className="logo">
            Big Deal
          </Link>
          <p className="tagline">Trouvez les meilleures promos JDR</p>
          <nav className="nav">
            <Link to="/alertes" className="nav-link">
              Alerte promo
            </Link>
          </nav>
        </div>
      </header>
      <main className="main">
        <Routes>
          <Route path="/" element={<DealsPage />} />
          <Route path="/alertes" element={<AlertsPage />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
