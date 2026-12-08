import { useNavigate } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import './UploadPage.css';

export default function UploadPage() {
  const navigate = useNavigate();

  return (
    <main className="upload-page">
      <h1>Upload your advertisement</h1>
      <p>Submit your creative ad to get reviews and ratings.</p>
      <div className="upload-actions">
        <BubbleButton type="button" className="page-btn primary" onClick={() => navigate('/history')}>
          View Upload History
        </BubbleButton>
        <BubbleButton type="button" className="page-btn" onClick={() => navigate('/')}>
          Back to Home
        </BubbleButton>
      </div>
    </main>
  );
}
