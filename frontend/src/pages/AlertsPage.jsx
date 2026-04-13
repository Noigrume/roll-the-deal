import { useState, useRef, useCallback } from "react";
import { searchRpg, createSubscription } from "../services/api";
import "./AlertsPage.css";

function AlertsPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [followingId, setFollowingId] = useState(null);
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const debounceRef = useRef(null);

  const handleSearch = useCallback((value) => {
    setQuery(value);
    setFollowingId(null);
    setFeedback(null);
    clearTimeout(debounceRef.current);
    if (value.length < 2) {
      setResults([]);
      return;
    }
    debounceRef.current = setTimeout(async () => {
      setSearching(true);
      try {
        const data = await searchRpg(value);
        setResults(data);
      } catch {
        setResults([]);
      } finally {
        setSearching(false);
      }
    }, 400);
  }, []);

  function handleFollow(game) {
    setFollowingId(game.rpggeek_id);
    setFeedback(null);
  }

  async function handleSubmit(e, game) {
    e.preventDefault();
    if (!email) return;
    setSubmitting(true);
    setFeedback(null);
    try {
      await createSubscription({
        email,
        rpggeek_id: game.rpggeek_id,
        name: game.name,
      });
      setFeedback({ type: "success", gameId: game.rpggeek_id });
      setFollowingId(null);
    } catch {
      setFeedback({ type: "error", gameId: game.rpggeek_id });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="alerts-page">
      <h1>Alerte promo</h1>
      <p>Recherchez un jeu de role et recevez une alerte quand il est en promo.</p>

      <div className="alerts-search">
        <input
          type="text"
          value={query}
          onChange={(e) => handleSearch(e.target.value)}
          placeholder="Rechercher un JDR sur RPGGeek..."
          className="alerts-search-input"
        />
        {searching && <div className="alerts-loading">Recherche...</div>}
      </div>

      {results.length > 0 && (
        <ul className="alerts-results">
          {results.map((game) => (
            <li key={game.rpggeek_id} className="alerts-result-item">
              {game.image_url && (
                <img
                  src={game.image_url}
                  alt={game.name}
                  className="alerts-result-img"
                />
              )}
              <div className="alerts-result-info">
                <span className="alerts-result-name">{game.name}</span>
                {game.year_published && (
                  <span className="alerts-result-year">
                    ({game.year_published})
                  </span>
                )}
              </div>

              {feedback?.gameId === game.rpggeek_id ? (
                <div className={`alerts-feedback ${feedback.type}`}>
                  {feedback.type === "success"
                    ? "Alerte activee !"
                    : "Erreur, reessayez."}
                </div>
              ) : followingId === game.rpggeek_id ? (
                <form
                  className="alerts-inline-form"
                  onSubmit={(e) => handleSubmit(e, game)}
                >
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="votre@email.com"
                    className="alerts-email-input"
                    autoFocus
                  />
                  <button
                    type="submit"
                    className="alerts-follow-btn"
                    disabled={submitting}
                  >
                    {submitting ? "..." : "OK"}
                  </button>
                </form>
              ) : (
                <button
                  className="alerts-follow-btn"
                  onClick={() => handleFollow(game)}
                >
                  Suivre
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default AlertsPage;
