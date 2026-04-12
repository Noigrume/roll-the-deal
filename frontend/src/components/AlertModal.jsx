import { useState } from "react";
import { createAlert } from "../services/api";
import "./AlertModal.css";

function AlertModal({ deal, onClose }) {
  const [email, setEmail] = useState("");
  const [notifyAll, setNotifyAll] = useState(true);
  const [priceThreshold, setPriceThreshold] = useState("");
  const [status, setStatus] = useState(null); // "success" | "error"
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    setStatus(null);
    try {
      await createAlert({
        email,
        deal_id: deal.id,
        notify_all: notifyAll,
        price_threshold: priceThreshold ? Number(priceThreshold) : null,
      });
      setStatus("success");
    } catch {
      setStatus("error");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>
          &times;
        </button>

        <h2 className="modal-title">Suivre cette offre</h2>
        <p className="modal-deal-name">{deal.title}</p>

        {status === "success" ? (
          <div className="modal-feedback success">
            Alerte creee avec succes !
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="modal-form">
            <label className="form-label">
              Email *
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="votre@email.com"
                className="form-input"
              />
            </label>

            <label className="form-checkbox">
              <input
                type="checkbox"
                checked={notifyAll}
                onChange={(e) => setNotifyAll(e.target.checked)}
              />
              Me notifier pour toute promo
            </label>

            <label className="form-label">
              Me notifier si le prix passe sous :
              <div className="price-threshold">
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={priceThreshold}
                  onChange={(e) => setPriceThreshold(e.target.value)}
                  placeholder="ex: 25.00"
                  className="form-input"
                />
                <span>&euro;</span>
              </div>
            </label>

            {status === "error" && (
              <div className="modal-feedback error">
                Une erreur est survenue. Veuillez reessayer.
              </div>
            )}

            <button
              type="submit"
              className="form-submit"
              disabled={submitting}
            >
              {submitting ? "Envoi..." : "Creer l'alerte"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}

export default AlertModal;
