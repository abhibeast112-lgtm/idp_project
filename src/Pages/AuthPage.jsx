import { useEffect, useState } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import { api } from '../api';
import { useAuth } from '../context/useAuth';
import './AuthPage.css';

export default function AuthPage() {
  const { user, signIn } = useAuth();
  const location = useLocation();
  const [mode, setMode] = useState('login');
  const [fields, setFields] = useState({ email: '', handle: '', password: '', invite_code: '' });
  const [meta, setMeta] = useState(null);
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    api('/meta').then(setMeta).catch(() => {});
  }, []);

  if (user) return <Navigate to={location.state?.from || '/review'} replace />;

  const isRegister = mode === 'register';
  const change = (event) => setFields({ ...fields, [event.target.name]: event.target.value });

  const submit = async (event) => {
    event.preventDefault();
    setError('');
    setIsSubmitting(true);
    const { email, password } = fields;
    try {
      await signIn(mode, isRegister ? fields : { email, password });
    } catch (err) {
      setError(err.message);
      setIsSubmitting(false);
    }
  };

  return (
    <main className="auth-page">
      <h1>{isRegister ? 'Create account' : 'Log in'}</h1>
      <p>
        {isRegister
          ? `You start with ${meta?.signup_tokens ?? 10} tokens. Posting an ad costs tokens; reviewing earns them.`
          : 'Log in to review ads and earn tokens.'}
      </p>

      <form className="auth-card" onSubmit={submit}>
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required value={fields.email} onChange={change} />
        </label>
        {isRegister && (
          <label>
            Handle (letters, numbers, underscore)
            <input name="handle" autoComplete="username" required minLength={3} maxLength={30}
              pattern="[A-Za-z0-9_]+" value={fields.handle} onChange={change} />
          </label>
        )}
        <label>
          Password
          <input name="password" type="password" autoComplete={isRegister ? 'new-password' : 'current-password'}
            required minLength={isRegister ? 8 : undefined} maxLength={72} value={fields.password} onChange={change} />
        </label>
        {isRegister && meta?.invite_required && (
          <label>
            Invite code
            <input name="invite_code" required value={fields.invite_code} onChange={change} />
          </label>
        )}

        {error && <p className="auth-error" role="alert">{error}</p>}

        <BubbleButton type="submit" className="page-btn primary" disabled={isSubmitting}>
          {isSubmitting ? 'Please wait...' : isRegister ? 'Create account' : 'Log in'}
        </BubbleButton>
      </form>

      <button type="button" className="auth-switch"
        onClick={() => { setMode(isRegister ? 'login' : 'register'); setError(''); }}>
        {isRegister ? 'Already have an account? Log in' : 'New here? Create an account'}
      </button>
    </main>
  );
}
