import { useEffect, useRef, useState } from 'react';

const SCRIPT = 'https://accounts.google.com/gsi/client';

function loadGoogle() {
  return new Promise((resolve, reject) => {
    if (window.google?.accounts) return resolve();
    const script = document.createElement('script');
    script.src = SCRIPT;
    script.async = true;
    script.onload = resolve;
    script.onerror = () => {
      script.remove(); // so the next visit tries again
      reject(new Error('blocked'));
    };
    document.head.appendChild(script);
  });
}

// Google draws the button itself and calls onCredential with a signed ID token.
export function GoogleButton({ clientId, onCredential }) {
  const holder = useRef(null);
  const callback = useRef(onCredential);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    callback.current = onCredential;
  }, [onCredential]);

  useEffect(() => {
    let cancelled = false;
    loadGoogle()
      .then(() => {
        if (cancelled) return;
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: ({ credential }) => callback.current(credential),
        });
        window.google.accounts.id.renderButton(holder.current, {
          theme: 'outline', size: 'large', text: 'continue_with', shape: 'pill', width: 280,
        });
      })
      .catch(() => !cancelled && setFailed(true));
    return () => {
      cancelled = true;
    };
  }, [clientId]);

  if (failed) return <p className="auth-error" role="alert">Could not load Google sign-in.</p>;
  return <div className="auth-google" ref={holder} />;
}
