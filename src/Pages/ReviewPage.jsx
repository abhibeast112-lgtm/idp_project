import { useNavigate } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import './ReviewPage.css';

export default function ReviewPage() {
  const navigate = useNavigate();

  return (
    <main className="review-page">
      <h1>Review Advertisements</h1>
      <p>Swipe or rate ads here.</p>
      <div className="review-actions">
        <BubbleButton type="button" className="page-btn primary" onClick={() => navigate('/upload')}>
          Upload an Ad
        </BubbleButton>
        <BubbleButton type="button" className="page-btn" onClick={() => navigate('/')}>
          Back to Home
        </BubbleButton>
      </div>
    </main>
  );
}
