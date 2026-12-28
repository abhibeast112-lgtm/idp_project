import { useState, useMemo } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import { useAds } from '../context/useAds';
import { computeAdMetrics } from '../utils/adsStorage';
import './ReviewPage.css';

export default function ReviewPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { ads, isLoading, addReview } = useAds();

  const requestedAdId = searchParams.get('adId');

  const selectedIndex = useMemo(() => {
    if (!ads.length) return -1;
    if (requestedAdId) {
      const idx = ads.findIndex((ad) => ad.id === requestedAdId);
      if (idx !== -1) return idx;
    }
    return 0;
  }, [ads, requestedAdId]);

  const currentAd = selectedIndex >= 0 ? ads[selectedIndex] : null;

  const [reviewerName, setReviewerName] = useState('');
  const [overall, setOverall] = useState(4);
  const [hoverStar, setHoverStar] = useState(0);
  const [eye, setEye] = useState(8);
  const [clarity, setClarity] = useState(8);
  const [comment, setComment] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [feedbackBanner, setFeedbackBanner] = useState(null);
  const [error, setError] = useState('');

  const selectAdByIndex = (nextIndex) => {
    if (!ads.length) return;
    const wrapped = (nextIndex + ads.length) % ads.length;
    setSearchParams({ adId: ads[wrapped].id });
    setFeedbackBanner(null);
    setError('');
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!currentAd) return;

    setError('');
    try {
      setIsSubmitting(true);
      const saved = await addReview(currentAd.id, {
        reviewerName,
        overall,
        eye,
        clarity,
        comment,
      });

      setFeedbackBanner({
        adTitle: currentAd.title,
        reviewerName: saved.reviewerName,
        overall: saved.overall,
        eye: saved.eye,
        clarity: saved.clarity,
      });
      setReviewerName('');
      setOverall(4);
      setEye(8);
      setClarity(8);
      setComment('');
    } catch {
      setError('Could not submit your review. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const metrics = currentAd ? computeAdMetrics(currentAd.reviews) : null;
  const activeStars = hoverStar || overall;

  return (
    <main className="review-page">
      <div className="review-header">
        <h1>Review Advertisements</h1>
        <p>Rate uploaded advertisements on overall impact, eye-catch, and clarity. Reviews appear immediately in Upload History.</p>
      </div>

      {isLoading ? (
        <div className="review-empty">
          <p>Loading advertisements...</p>
        </div>
      ) : !currentAd ? (
        <div className="review-empty">
          <h2>No advertisements to review yet</h2>
          <p>Upload an advertisement first, then come back here to rate it and see the scores update in History.</p>
          <div className="review-actions">
            <BubbleButton type="button" className="page-btn primary" onClick={() => navigate('/upload')}>
              Upload an Ad
            </BubbleButton>
            <BubbleButton type="button" className="page-btn" onClick={() => navigate('/')}>
              Back to Home
            </BubbleButton>
          </div>
        </div>
      ) : (
        <>
          {ads.length > 1 && (
            <div className="review-queue-bar">
              <button
                type="button"
                className="queue-nav-btn"
                onClick={() => selectAdByIndex(selectedIndex - 1)}
              >
                &larr; Previous Ad
              </button>
              <span className="queue-counter">
                Ad {selectedIndex + 1} of {ads.length}
              </span>
              <button
                type="button"
                className="queue-nav-btn"
                onClick={() => selectAdByIndex(selectedIndex + 1)}
              >
                Next Ad &rarr;
              </button>
            </div>
          )}

          {feedbackBanner && (
            <div className="review-success-banner" role="status">
              <div className="review-success-text">
                <strong>
                  Review submitted for &ldquo;{feedbackBanner.adTitle}&rdquo;!
                </strong>
                <span>
                  {feedbackBanner.reviewerName} gave {feedbackBanner.overall}/5 ★ &middot; Eye {feedbackBanner.eye}/10 &middot; Clarity {feedbackBanner.clarity}/10
                </span>
              </div>
              <button
                type="button"
                className="inline-history-btn"
                onClick={() => navigate('/history')}
              >
                View in History
              </button>
            </div>
          )}

          <section className="review-workspace">
            <article className="review-ad-card">
              <div className="review-media-wrapper">
                {currentAd.mediaType === 'video' ? (
                  <video src={currentAd.mediaUrl} controls className="review-media" />
                ) : (
                  <img src={currentAd.mediaUrl} alt={currentAd.title} className="review-media" />
                )}
                <span className="review-tag">{currentAd.tag}</span>
              </div>
              <div className="review-ad-body">
                <h2>{currentAd.title}</h2>
                {currentAd.description && (
                  <p className="review-ad-desc">{currentAd.description}</p>
                )}
                <div className="review-ad-stats">
                  <span className="stat-chip">
                    {metrics.count === 0
                      ? 'No reviews yet'
                      : `${metrics.count} ${metrics.count === 1 ? 'review' : 'reviews'}`}
                  </span>
                  {metrics.count > 0 && (
                    <>
                      <span className="stat-chip highlight">★ {metrics.avgOverall}/5</span>
                      <span className="stat-chip">Eye: {metrics.avgEye}/10</span>
                      <span className="stat-chip">Clarity: {metrics.avgClarity}/10</span>
                    </>
                  )}
                </div>
              </div>
            </article>

            <form className="review-form-card" onSubmit={handleSubmit}>
              <h2>Leave a Review</h2>

              <div className="review-field">
                <label htmlFor="reviewer-name">Your Name (optional)</label>
                <input
                  id="reviewer-name"
                  type="text"
                  placeholder="e.g., Jordan, CreativeDirector, or leave blank"
                  value={reviewerName}
                  onChange={(e) => setReviewerName(e.target.value)}
                  maxLength={50}
                />
              </div>

              <div className="review-field">
                <span className="field-label">Overall Rating</span>
                <div className="star-rating-row" role="radiogroup" aria-label="Overall rating out of 5 stars">
                  {[1, 2, 3, 4, 5].map((star) => (
                    <button
                      key={star}
                      type="button"
                      className={`star-btn${star <= activeStars ? ' filled' : ''}`}
                      onClick={() => setOverall(star)}
                      onMouseEnter={() => setHoverStar(star)}
                      onMouseLeave={() => setHoverStar(0)}
                      aria-label={`Rate ${star} out of 5 stars`}
                      aria-checked={overall === star}
                      role="radio"
                    >
                      ★
                    </button>
                  ))}
                  <span className="star-score-label">{overall} / 5</span>
                </div>
              </div>

              <div className="review-field">
                <div className="slider-label-row">
                  <label htmlFor="eye-score">Eye-Catch Score</label>
                  <span className="slider-value">{eye} / 10</span>
                </div>
                <input
                  id="eye-score"
                  type="range"
                  min={1}
                  max={10}
                  value={eye}
                  onChange={(e) => setEye(Number(e.target.value))}
                />
              </div>

              <div className="review-field">
                <div className="slider-label-row">
                  <label htmlFor="clarity-score">Message Clarity</label>
                  <span className="slider-value">{clarity} / 10</span>
                </div>
                <input
                  id="clarity-score"
                  type="range"
                  min={1}
                  max={10}
                  value={clarity}
                  onChange={(e) => setClarity(Number(e.target.value))}
                />
              </div>

              <div className="review-field">
                <label htmlFor="review-comment">Feedback / Comments</label>
                <textarea
                  id="review-comment"
                  rows={3}
                  placeholder="Share what caught your eye or what could make this ad stronger..."
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  maxLength={400}
                />
              </div>

              {error && (
                <p className="review-error" role="alert">
                  {error}
                </p>
              )}

              <div className="review-submit-row">
                <BubbleButton type="submit" className="page-btn primary" disabled={isSubmitting}>
                  {isSubmitting ? 'Submitting...' : 'Submit Review'}
                </BubbleButton>
                <BubbleButton type="button" className="page-btn" onClick={() => navigate('/history')}>
                  View History
                </BubbleButton>
              </div>
            </form>
          </section>
        </>
      )}
    </main>
  );
}
