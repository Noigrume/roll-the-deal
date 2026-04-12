import { useState, useEffect, useRef, useCallback } from "react";
import { getDeals, getDealFilters } from "../services/api";
import DealCard from "../components/DealCard";
import AlertModal from "../components/AlertModal";
import "./DealsPage.css";

function DealsPage() {
  const [deals, setDeals] = useState([]);
  const [filters, setFilters] = useState({});
  const [filterOptions, setFilterOptions] = useState(null);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [alertDeal, setAlertDeal] = useState(null);
  const debounceRef = useRef(null);

  const fetchDeals = useCallback(async (currentFilters, currentPage) => {
    setLoading(true);
    try {
      const data = await getDeals({ ...currentFilters, page: currentPage });
      setDeals(data.items || data.results || data);
      setTotalPages(data.total_pages || data.pages || 1);
    } catch {
      setDeals([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    getDealFilters()
      .then(setFilterOptions)
      .catch(() => setFilterOptions({}));
  }, []);

  useEffect(() => {
    fetchDeals(filters, page);
  }, [filters, page, fetchDeals]);

  function handleSearchChange(e) {
    const value = e.target.value;
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      setPage(1);
      setFilters((f) => ({ ...f, search: value }));
    }, 300);
  }

  function handleFilterChange(key, value) {
    setPage(1);
    setFilters((f) => ({ ...f, [key]: value }));
  }

  return (
    <div className="deals-page">
      <div className="search-bar">
        <input
          type="text"
          placeholder="Rechercher un jeu, un univers..."
          onChange={handleSearchChange}
          className="search-input"
        />
      </div>

      <div className="filters-bar">
        <select
          value={filters.store || ""}
          onChange={(e) => handleFilterChange("store", e.target.value)}
        >
          <option value="">Toutes les boutiques</option>
          {filterOptions?.stores?.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>

        <select
          value={filters.language || ""}
          onChange={(e) => handleFilterChange("language", e.target.value)}
        >
          <option value="">Toutes les langues</option>
          {filterOptions?.languages?.map((l) => (
            <option key={l} value={l}>{l}</option>
          ))}
        </select>

        <select
          value={filters.universe_type || ""}
          onChange={(e) => handleFilterChange("universe_type", e.target.value)}
        >
          <option value="">Tous les univers</option>
          {filterOptions?.universe_types?.map((u) => (
            <option key={u} value={u}>{u}</option>
          ))}
        </select>

        <select
          value={filters.condition || ""}
          onChange={(e) => handleFilterChange("condition", e.target.value)}
        >
          <option value="">Neuf et occasion</option>
          <option value="new">Neuf</option>
          <option value="used">Occasion</option>
        </select>

        <select
          value={filters.availability ?? ""}
          onChange={(e) => handleFilterChange("availability", e.target.value)}
        >
          <option value="">Disponibilite</option>
          <option value="true">En stock</option>
          <option value="false">Indisponible</option>
        </select>

        <div className="price-inputs">
          <input
            type="number"
            placeholder="Prix min"
            min="0"
            value={filters.price_min || ""}
            onChange={(e) => handleFilterChange("price_min", e.target.value)}
            className="price-input"
          />
          <input
            type="number"
            placeholder="Prix max"
            min="0"
            value={filters.price_max || ""}
            onChange={(e) => handleFilterChange("price_max", e.target.value)}
            className="price-input"
          />
        </div>

        <select
          value={filters.sort || ""}
          onChange={(e) => handleFilterChange("sort", e.target.value)}
        >
          <option value="">Trier par</option>
          <option value="price_asc">Prix croissant</option>
          <option value="price_desc">Prix decroissant</option>
          <option value="discount_desc">Meilleure remise</option>
          <option value="newest">Plus recent</option>
        </select>
      </div>

      {loading ? (
        <div className="loading">Chargement...</div>
      ) : deals.length === 0 ? (
        <div className="empty">Aucun resultat</div>
      ) : (
        <>
          <div className="deals-grid">
            {deals.map((deal) => (
              <DealCard
                key={deal.id}
                deal={deal}
                onAlert={() => setAlertDeal(deal)}
              />
            ))}
          </div>

          {totalPages > 1 && (
            <div className="pagination">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
              >
                Precedent
              </button>
              <span className="page-info">
                Page {page} / {totalPages}
              </span>
              <button
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
              >
                Suivant
              </button>
            </div>
          )}
        </>
      )}

      {alertDeal && (
        <AlertModal deal={alertDeal} onClose={() => setAlertDeal(null)} />
      )}
    </div>
  );
}

export default DealsPage;
