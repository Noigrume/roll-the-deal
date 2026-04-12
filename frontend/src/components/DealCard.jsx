import "./DealCard.css";

function DealCard({ deal, onAlert }) {
  return (
    <div className="deal-card">
      <div className="deal-image">
        {deal.image_url ? (
          <img src={deal.image_url} alt={deal.title} />
        ) : (
          <div className="deal-image-placeholder">Pas d'image</div>
        )}
        {deal.discount_percent > 0 && (
          <span className="discount-badge">-{deal.discount_percent}%</span>
        )}
      </div>

      <div className="deal-info">
        <h3 className="deal-title">{deal.title}</h3>

        <div className="deal-tags">
          {deal.store && <span className="tag tag-store">{deal.store}</span>}
          {deal.language && <span className="tag tag-lang">{deal.language}</span>}
          {deal.universe_type && (
            <span className="tag tag-universe">{deal.universe_type}</span>
          )}
          {deal.condition && (
            <span className="tag tag-condition">
              {deal.condition === "new" ? "Neuf" : "Occasion"}
            </span>
          )}
        </div>

        <div className="deal-pricing">
          {deal.original_price && deal.original_price !== deal.deal_price && (
            <span className="original-price">
              {Number(deal.original_price).toFixed(2)} &euro;
            </span>
          )}
          <span className="deal-price">
            {Number(deal.deal_price).toFixed(2)} &euro;
          </span>
        </div>

        <div className="deal-actions">
          {deal.url && (
            <a
              href={deal.url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-primary"
            >
              Voir l'offre
            </a>
          )}
          <button className="btn btn-secondary" onClick={onAlert}>
            Suivre
          </button>
        </div>
      </div>
    </div>
  );
}

export default DealCard;
