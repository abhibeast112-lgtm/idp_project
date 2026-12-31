import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import { api } from '../api';
import { useAuth } from '../context/useAuth';
import './ReviewPage.css';

const emptyAnswer = { adId: null, reason: '' };

function TaskForm({ task, meta, onSubmitted }) {
  const [answers, setAnswers] = useState({ best: emptyAnswer, worst: emptyAnswer });
  const [enlarged, setEnlarged] = useState(null);
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const update = (pick, changes) =>
    setAnswers((current) => ({ ...current, [pick]: { ...current[pick], ...changes } }));

  const isPair = task.size === 2;

  // Choosing an ad as best clears it from worst. With two ads, the other one is the worst.
  const choose = (pick, adId) => {
    const other = pick === 'best' ? 'worst' : 'best';
    const rest = task.items.find((item) => item.ad_id !== adId).ad_id;
    setAnswers((current) => ({
      ...current,
      [pick]: { ...current[pick], adId },
      [other]: isPair
        ? { ...current[other], adId: rest }
        : current[other].adId === adId ? { ...current[other], adId: null } : current[other],
    }));
  };

  const isComplete = ({ adId, reason }) =>
    adId !== null && (!task.needs_reasons || reason.trim().length >= meta.min_reason_length);
  const ready = isComplete(answers.best) && isComplete(answers.worst);

  const submit = async (event) => {
    event.preventDefault();
    setError('');
    setIsSubmitting(true);
    try {
      const result = await api(`/tasks/${task.task_id}/submit`, {
        method: 'POST',
        json: {
          best_ad_id: answers.best.adId,
          worst_ad_id: answers.worst.adId,
          best_reason: answers.best.reason,
          worst_reason: answers.worst.reason,
        },
      });
      onSubmitted(result);
    } catch (err) {
      setError(err.message);
      setIsSubmitting(false);
    }
  };

  return (
    <form onSubmit={submit}>
      <ol className={`review-grid${isPair ? ' pair' : ''}`}>
        {task.items.map((item, index) => (
          <li key={item.ad_id}
            className={`review-card${answers.best.adId === item.ad_id ? ' is-best' : ''}${answers.worst.adId === item.ad_id ? ' is-worst' : ''}`}>
            <button type="button" className="review-image-btn" onClick={() => setEnlarged(item)}
              aria-label={`Enlarge ad ${index + 1}`}>
              <img src={item.image_url} alt={`Ad ${index + 1}`} />
            </button>
            <div className="review-card-body">
              <strong>Ad {index + 1}</strong>
              {item.copy_text && <p>{item.copy_text}</p>}
              {item.declared_audience && <p className="review-audience">For: {item.declared_audience}</p>}
            </div>
            <div className="review-pick-row">
              {(isPair ? ['best'] : ['best', 'worst']).map((pick) => (
                <button key={pick} type="button" className={`pick-btn ${pick}`}
                  aria-pressed={answers[pick].adId === item.ad_id} onClick={() => choose(pick, item.ad_id)}>
                  {isPair ? 'This one is better' : pick === 'best' ? 'Best' : 'Worst'}
                </button>
              ))}
            </div>
          </li>
        ))}
      </ol>

      {task.needs_reasons && (
        <div className="review-answers">
          {['best', 'worst'].map((pick) => {
            const number = task.items.findIndex((item) => item.ad_id === answers[pick].adId) + 1;
            const title = pick === 'best' ? 'Why is the better one better?' : 'What is weaker about the other?';
            return (
              <section key={pick} className="review-answer-card">
                <h2>{title}</h2>
                <p className="review-picked">{number ? `Ad ${number}` : 'Pick the better ad above'}</p>
                <textarea rows={3} maxLength={500} aria-label={title} value={answers[pick].reason}
                  placeholder={`At least ${meta.min_reason_length} characters`}
                  onChange={(e) => update(pick, { reason: e.target.value })} />
              </section>
            );
          })}
        </div>
      )}

      {error && <p className="review-error" role="alert">{error}</p>}
      {!ready && (
        <p className="review-hint">
          {isPair ? 'Pick the better ad, then write a line about each.' : 'Pick a best and a worst ad.'}
        </p>
      )}
      <BubbleButton type="submit" className="page-btn primary" disabled={!ready || isSubmitting}>
        {isSubmitting ? 'Submitting...' : 'Submit Review'}
      </BubbleButton>

      {enlarged && (
        <button type="button" className="review-lightbox" onClick={() => setEnlarged(null)} aria-label="Close">
          <img src={enlarged.image_url} alt="Enlarged ad" />
        </button>
      )}
    </form>
  );
}

const INVALID_MESSAGES = {
  TOO_FAST: 'That was too quick to count. Take a little longer on the next set.',
  OWN_AD: 'The set contained your own ad, so it did not count.',
  DUPLICATE_SET: 'You have already reviewed this set, so it did not count.',
};

export default function ReviewPage() {
  const { setBalance, daily, refreshDaily } = useAuth();
  const [meta, setMeta] = useState(null);
  const [task, setTask] = useState(null);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  const load = useCallback(
    () =>
      Promise.all([api('/meta'), api('/tasks/next')])
        .then(([nextMeta, nextTask]) => {
          setMeta(nextMeta);
          setTask(nextTask);
        })
        .catch(setError),
    []
  );

  useEffect(() => {
    load();
  }, [load]);

  const nextSet = () => {
    setTask(null);
    setError(null);
    setResult(null);
    load();
  };

  const handleSubmitted = (submitted) => {
    setBalance(submitted.token_balance);
    refreshDaily();
    setResult(submitted);
    window.scrollTo({ top: 0 });
  };

  const total = daily?.round_sizes?.length ?? 3;
  const done = daily?.done;

  let content;
  if (result) {
    const tokens = result.tokens_earned;
    content = (
      <div className="review-empty" role="status">
        <h2>{!result.valid ? 'Round not counted' : done ? 'Daily done!' : 'Round complete'}</h2>
        <p>
          {!result.valid
            ? INVALID_MESSAGES[result.invalid_reason]
            : tokens
              ? `You earned ${tokens} ${tokens === 1 ? 'token' : 'tokens'}.`
              : "You have reached today's earning limit. Your review still counts."}
          {result.valid && done && ` Streak: ${daily.streak} ${daily.streak === 1 ? 'day' : 'days'}. The app is open.`}
        </p>
        <BubbleButton type="button" className="page-btn primary" onClick={nextSet}>
          {done ? 'Do another round' : 'Next round'}
        </BubbleButton>
        {done && <Link to="/upload" className="review-skip">Or go post an ad</Link>}
      </div>
    );
  } else if (error) {
    content = (
      <div className="review-empty">
        <h2>{error.code === 'NOT_ENOUGH_ADS' ? 'Nothing to review right now' : 'Could not load ads'}</h2>
        <p>{error.message}</p>
        <BubbleButton type="button" className="page-btn" onClick={nextSet}>Try again</BubbleButton>
      </div>
    );
  } else if (!task) {
    content = <div className="review-empty"><p>Loading ads...</p></div>;
  } else {
    content = <TaskForm key={task.task_id} task={task} meta={meta} onSubmitted={handleSubmitted} />;
  }

  const round = daily && !done ? daily.rounds_today + 1 : null;
  return (
    <main className="review-page">
      <div className="review-header">
        <h1>{done ? 'Extra rounds' : 'Daily review'}</h1>
        <p>
          {done
            ? 'Your daily is done. Keep going for as long as you like.'
            : `${round ? `Round ${Math.min(round, total)} of ${total}. ` : ''}Finish all ${total} to open the rest of the app.`}
          {task && !result && !error && ` This round: ${task.size} ads, ${task.reward} ${task.reward === 1 ? 'token' : 'tokens'}.`}
        </p>
      </div>
      {content}
    </main>
  );
}
