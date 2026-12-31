import { Navigate } from 'react-router-dom';
import { useAuth } from '../context/useAuth';

// Signed-in users go to the daily until it is done. Visitors pass through.
export default function RequireDaily({ children }) {
  const { user, isLoading, daily } = useAuth();

  if (isLoading || (user && !daily)) return <p>Loading...</p>;
  if (user && daily.locked) return <Navigate to="/review" replace />;
  return children;
}
