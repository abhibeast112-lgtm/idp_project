import { useNavigate } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import './SettingsPage.css';

export default function SettingsPage() {
  const navigate = useNavigate();

  return (
    <main className="settings-page">
      <h1>Settings</h1>
      <p>In progress page — bear with me.</p>
      <div className="settings-actions">
        <BubbleButton type="button" className="page-btn" onClick={() => navigate('/')}>
          Back to Home
        </BubbleButton>
      </div>
    </main>
  );
}
