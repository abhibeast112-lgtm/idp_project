import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import { useAds } from '../context/useAds';
import { computeAdMetrics } from '../utils/adsStorage';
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

function renderStars(rating) {
  const rounded = Math.round(rating);
  return '★'.repeat(rounded) + '☆'.repeat(Math.max(0, 5 - rounded));
}

export default function HistoryPage() {
  const navigate = useNavigate();
  const { ads, isLoading, deleteAd } = useAds();
  const [expandedReviews, setExpandedReviews] = useState({});

  const summary = useMemo(() => {
    const totalAds = ads.length;
    const allReviews = ads.flatMap((ad) => ad.reviews || []);
    const totalReviews = allReviews.length;
    const avgOverall = totalReviews
      ? (
          allReviews.reduce((sum, rev) => sum + Number(rev.overall || 0), 0) / totalReviews
        ).toFixed(1)
      : null;

    return { totalAds, totalReviews, avgOverall };
  }, [ads]);

  const toggleExpand = (adId) => {
    setExpandedReviews((prev) => ({ ...prev, [adId]: !prev[adId] }));
  };

  return (
    <main className="history-page">
      <div className="history-header">
        <div>
          <h1>Upload History</h1>
          <p>Here goes your adv</p>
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

      {ads.length > 0 && (
        <section className="history-summary-grid" aria-label="Upload history summary">
          <div className="summary-card">
            <span className="summary-label">Uploaded Ads</span>
            <strong className="summary-value">{summary.totalAds}</strong>
          </div>
          <div className="summary-card">
            <span className="summary-label">Total Reviews Received</span>
            <strong className="summary-value">{summary.totalReviews}</strong>
          </div>
          <div className="summary-card">
            <span className="summary-label">Average Rating</span>
            <strong className="summary-value accent">
              {summary.avgOverall ? `★ ${summary.avgOverall} / 5` : '—'}
            </strong>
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
          {ads.map((ad) => {
            const metrics = computeAdMetrics(ad.reviews);
            const isExpanded = Boolean(expandedReviews[ad.id]);
            const visibleReviews = isExpanded ? ad.reviews : ad.reviews.slice(0, 2);

            return (
              <article key={ad.id} className="history-card">
                <div className="history-media-col">
                  <div className="history-media-box">
                    {ad.mediaType === 'video' ? (
                      <video src={ad.mediaUrl} controls className="history-media" />
                    ) : (
                      <img src={ad.mediaUrl} alt={ad.title} className="history-media" />
                    )}
                    <span className="history-tag">{ad.tag}</span>
                  </div>
                </div>

                <div className="history-details-col">
                  <div className="history-card-top">
                    <div className="history-title-group">
                      <div className="history-title-row">
                        <h2>{ad.title}</h2>
                        <span
                          className={`status-badge${metrics.count > 0 ? ' reviewed' : ' pending'}`}
                        >
                          {metrics.count > 0
                            ? `Reviewed (${metrics.count})`
                            : 'Waiting for reviews'}
                        </span>
                      </div>
                      <span className="history-meta-line">
                        Uploaded {formatDateTime(ad.uploadedAt)} &middot; {ad.fileName}
                      </span>
                    </div>

                    <div className="history-card-btns">
                      <button
                        type="button"
                        className="card-action-btn"
                        onClick={() => navigate(`/review?adId=${encodeURIComponent(ad.id)}`)}
                      >
                        Review Ad
                      </button>
                      <button
                        type="button"
                        className="card-action-btn danger"
                        onClick={() => deleteAd(ad.id)}
                      >
                        Delete
                      </button>
                    </div>
                  </div>

                  {ad.description && (
                    <p className="history-description">{ad.description}</p>
                  )}

                  {metrics.count === 0 ? (
                    <div className="pending-review-box">
                      No reviews yet. Once someone reviews this advertisement, your star rating, Eye-Catch score, Clarity score, and comments will show up here.
                    </div>
                  ) : (
                    <>
                      <div className="ratings-summary-box">
                        <p className="ratings-headline">
                          You got an average rating of{' '}
                          <strong>{metrics.avgOverall} / 5 ★</strong> across{' '}
                          {metrics.count} {metrics.count === 1 ? 'review' : 'reviews'}
                        </p>
                        <div className="ratings-metrics-row">
                          <div className="metric-pill highlight">
                            <span className="metric-pill-label">Overall</span>
                            <strong>
                              {renderStars(metrics.avgOverall)} ({metrics.avgOverall}/5)
                            </strong>
                          </div>
                          <div className="metric-pill">
                            <span className="metric-pill-label">Eye-Catch</span>
                            <strong>{metrics.avgEye} / 10</strong>
                          </div>
                          <div className="metric-pill">
                            <span className="metric-pill-label">Clarity</span>
                            <strong>{metrics.avgClarity} / 10</strong>
                          </div>
                        </div>
                      </div>

                      <div className="reviews-feed">
                        <h3>Reviewer Feedback</h3>
                        <ul className="reviews-list">
                          {visibleReviews.map((rev) => (
                            <li key={rev.id} className="review-item">
                              <div className="review-item-header">
                                <span className="reviewer-name">{rev.reviewerName}</span>
                                <span className="review-date">
                                  {formatDateTime(rev.createdAt)}
                                </span>
                              </div>
                              <div className="review-item-scores">
                                <span className="score-tag stars">
                                  {renderStars(rev.overall)} {rev.overall}/5
                                </span>
                                <span className="score-tag">Eye: {rev.eye}/10</span>
                                <span className="score-tag">Clarity: {rev.clarity}/10</span>
                              </div>
                              {rev.comment && (
                                <p className="review-item-comment">&ldquo;{rev.comment}&rdquo;</p>
                              )}
                            </li>
                          ))}
                        </ul>

                        {ad.reviews.length > 2 && (
                          <button
                            type="button"
                            className="toggle-reviews-btn"
                            onClick={() => toggleExpand(ad.id)}
                          >
                            {isExpanded
                              ? 'Show fewer reviews'
                              : `Show all ${ad.reviews.length} reviews`}
                          </button>
                        )}
                      </div>
                    </>
                  )}
                </div>
              </article>
            );
          })}
        </section>
      )}
    </main>
  );
}
