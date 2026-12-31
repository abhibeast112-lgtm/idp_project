import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import { api } from '../api';
import './HistoryPage.css';

function formatDateTime(isoString) {
  try {
    return new Intl.DateTimeFormat(undefined, {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    }).format(new Date(isoString));
  } catch {
    return isoString;
  }
}

export default function HistoryPage() {
  const navigate = useNavigate();
  const [ads, setAds] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  const [needed, setNeeded] = useState(null);

  useEffect(() => {
    api('/meta').then((meta) => setNeeded(meta.feed_min_comparisons)).catch(() => {});
  }, []);

  useEffect(() => {
    api('/me/ads')
      .then(setAds)
      .catch((err) => setError(err.message))
      .finally(() => setIsLoading(false));
  }, []);

  const deleteAd = async (ad) => {
    if (!window.confirm(`Delete "${ad.title}"? Tokens spent on it are not refunded.`)) return;
    setError('');
    try {
      await api(`/ads/${ad.id}`, { method: 'DELETE' });
      setAds((current) => current.filter((item) => item.id !== ad.id));
    } catch (err) {
      setError(err.message);
    }
  };

  const totalReviews = ads.reduce((sum, ad) => sum + ad.n_reviews, 0);

  return (
    <main className="history-page">
      <div className="history-header">
        <div>
          <h1>Upload History</h1>
          <p>Your advertisements and how often they have been reviewed.</p>
        </div>
        <div className="history-actions">
          <BubbleButton type="button" className="page-btn primary" onClick={() => navigate('/upload')}>
            Upload New Ad
          </BubbleButton>
          <BubbleButton type="button" className="page-btn" onClick={() => navigate('/review')}>
            Review Ads
          </BubbleButton>
          <BubbleButton type="button" className="page-btn" onClick={() => navigate('/')}>
            Back to Home
          </BubbleButton>
        </div>
      </div>

      {error && <p role="alert">{error}</p>}

      {ads.length > 0 && (
        <section className="history-summary-grid" aria-label="Upload history summary">
          <div className="summary-card">
            <span className="summary-label">Uploaded Ads</span>
            <strong className="summary-value">{ads.length}</strong>
          </div>
          <div className="summary-card">
            <span className="summary-label">Times Reviewed</span>
            <strong className="summary-value">{totalReviews}</strong>
          </div>
        </section>
      )}

      {isLoading ? (
        <div className="history-empty">
          <p>Loading your upload history...</p>
        </div>
      ) : ads.length === 0 ? (
        <div className="history-empty">
          <h2>No advertisements uploaded yet</h2>
          
          <BubbleButton type="button" className="page-btn primary" onClick={() => navigate('/upload')}>
            Upload Your Ad here
          </BubbleButton>
        </div>
      ) : (
        <section className="history-list" aria-label="Uploaded advertisements">
          {ads.map((ad) => (
            <article key={ad.id} className="history-card">
              <div className="history-media-col">
                <div className="history-media-box">
                  <img src={ad.image_url} alt={ad.title} className="history-media" />
                  <span className="history-tag">{ad.category}</span>
                </div>
              </div>

              <div className="history-details-col">
                <div className="history-card-top">
                  <div className="history-title-group">
                    <div className="history-title-row">
                      <h2>{ad.title}</h2>
                      <span className={`status-badge${ad.n_reviews > 0 ? ' reviewed' : ' pending'}`}>
                        {ad.status !== 'live'
                          ? ad.status === 'pending' ? 'Awaiting approval' : 'Rejected'
                          : ad.n_reviews > 0 ? `Reviewed (${ad.n_reviews})` : 'Waiting for reviews'}
                      </span>
                    </div>
                    <span className="history-meta-line">Uploaded {formatDateTime(ad.created_at)}</span>
                  </div>

                  <div className="history-card-btns">
                    <button type="button" className="card-action-btn" onClick={() => navigate(`/ads/${ad.id}`)}>
                      View Report
                    </button>
                    <button type="button" className="card-action-btn danger" onClick={() => deleteAd(ad)}>
                      Delete
                    </button>
                  </div>
                </div>

                {ad.status === 'live' && needed && (
                  <p className="history-description">
                    {ad.feed_at
                      ? 'On the feed.'
                      : `In review rounds: ${Math.min(ad.feed_comparisons, needed)} of ${needed} before it reaches the feed.`}
                  </p>
                )}
                {ad.copy_text && <p className="history-description">{ad.copy_text}</p>}
                {ad.declared_audience && <p className="history-description">For: {ad.declared_audience}</p>}
              </div>
            </article>
          ))}
        </section>
      )}
    </main>
  );
}
