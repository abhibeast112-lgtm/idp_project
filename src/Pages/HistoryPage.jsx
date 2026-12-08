import { useNavigate } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import './HistoryPage.css';

export default function HistoryPage() {
  const navigate = useNavigate();

  return (
    <main className="history-page">
      <h1>Upload History</h1>
      <p>View your previously uploaded advertisements here.</p>
      <div className="history-actions">
        <BubbleButton type="button" className="page-btn primary" onClick={() => navigate('/upload')}>
          Upload New Ad
        </BubbleButton>
        <BubbleButton type="button" className="page-btn" onClick={() => navigate('/')}>
          Back to Home
        </BubbleButton>
      </div>
    </main>
  );
}
