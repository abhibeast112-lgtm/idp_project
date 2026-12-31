import { useEffect, useState } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import { api } from '../api';
import { GoogleButton } from '../components/GoogleButton';
import { useAuth } from '../context/useAuth';
import './AuthPage.css';

export default function AuthPage() {
  const { user, signIn } = useAuth();
  const location = useLocation();
  const [mode, setMode] = useState('login');
  const [fields, setFields] = useState({ email: '', handle: '', password: '', code: '' });
  const [meta, setMeta] = useState(null);
  const [step, setStep] = useState(1);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    api('/meta').then(setMeta).catch(() => {});
  }, []);

  if (user) return <Navigate to={location.state?.from || '/review'} replace />;

  const emailSignup = meta?.email_signup ?? false;
  const googleClientId = meta?.google_client_id;
  const isRegister = mode === 'register' && emailSignup;
  // Sign-up is two steps: account details, then the code sent to that email.
  const onCodeStep = isRegister && step === 2;
  const change = (event) => setFields({ ...fields, [event.target.name]: event.target.value });

  const sendCode = async () => {
    await api('/auth/send-code', { method: 'POST', json: { email: fields.email, handle: fields.handle } });
    setNotice(`We sent a 6-digit code to ${fields.email}. Check spam too.`);
  };

  const run = async (action) => {
    setError('');
    setIsSubmitting(true);
    try {
      await action();
    } catch (err) {
      // A taken email or handle is fixed on the first step.
      if (err.code === 'ALREADY_REGISTERED') setStep(1);
      // A code was sent moments ago, so it can still be entered.
      if (err.code === 'TOO_SOON') setStep(2);
      setError(err.message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const submit = (event) => {
    event.preventDefault();
    const { email, password } = fields;
    run(async () => {
      if (!isRegister) await signIn(mode, { email, password });
      else if (step === 1) {
        await sendCode();
        setStep(2);
      } else await signIn(mode, fields);
    });
  };

  const restart = (nextMode) => {
    setMode(nextMode);
    setStep(1);
    setError('');
    setNotice('');
  };

  return (
    <main className="auth-page">
      <h1>{isRegister ? 'Create account' : 'Log in'}</h1>
      <p>
        {onCodeStep
          ? 'Step 2 of 2: enter the code from your email.'
          : isRegister
            ? `Step 1 of 2. You start with ${meta?.signup_tokens ?? 10} tokens. Posting an ad costs tokens; reviewing earns them.`
            : `Log in to review ads and earn tokens.${googleClientId
              ? ` New here? Continue with Google and start with ${meta.signup_tokens} tokens.` : ''}`}
      </p>

      {googleClientId && !onCodeStep && (
        <>
          <GoogleButton clientId={googleClientId}
            onCredential={(credential) => run(() => signIn('google', { credential }))} />
          <p className="auth-or">or with email</p>
        </>
      )}

      <form className="auth-card" onSubmit={submit}>
        {onCodeStep ? (
          <label key="code">
            Email code
            <input name="code" required inputMode="numeric" autoComplete="one-time-code" maxLength={6}
              pattern="[0-9]{6}" autoFocus value={fields.code} onChange={change} />
          </label>
        ) : (
          <>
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
          </>
        )}

        {onCodeStep && notice && <p className="auth-notice" role="status">{notice}</p>}
        {error && <p className="auth-error" role="alert">{error}</p>}

        <BubbleButton type="submit" className="page-btn primary" disabled={isSubmitting}>
          {isSubmitting ? 'Please wait...' : !isRegister ? 'Log in' : step === 1 ? 'Send code' : 'Create account'}
        </BubbleButton>
      </form>

      {onCodeStep && (
        <>
          <button type="button" className="auth-switch" disabled={isSubmitting} onClick={() => run(sendCode)}>
            Send a new code
          </button>
          <button type="button" className="auth-switch" onClick={() => { setStep(1); setError(''); }}>
            Back to your details
          </button>
        </>
      )}

      {emailSignup && (
        <button type="button" className="auth-switch" onClick={() => restart(isRegister ? 'login' : 'register')}>
          {isRegister ? 'Already have an account? Log in' : 'New here? Create an account with email'}
        </button>
      )}
    </main>
  );
}
