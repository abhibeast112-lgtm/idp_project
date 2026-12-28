import { useCallback, useEffect, useState } from 'react';
import { BubbleButton } from '../BubbleButton';
import { api } from '../api';
import { useAuth } from '../context/useAuth';
import './ReviewPage.css';

const SCALES = [
  { key: 'eyecatching', label: 'Eye-catching', options: [[1, 'Low'], [2, 'Medium'], [3, 'High']] },
  { key: 'memorability', label: 'Memorable', options: [[1, 'Low'], [2, 'Medium'], [3, 'High']] },
  {
    key: 'offensibility',
    label: 'Offensiveness',
    options: [[-2, 'Very tasteful'], [-1, 'Tasteful'], [0, 'Neutral'], [1, 'Slightly'], [2, 'Very']],
  },
  { key: 'brand_inclusion', label: 'Brand presence', options: [[0, 'None'], [1, 'Weak'], [2, 'Clear'], [3, 'Strong']] },
];

const PICKS = [
  { pick: 'best', title: 'Why is your best ad the best?' },
  { pick: 'worst', title: 'Why is your worst ad the worst?' },
];

const emptyAnswer = { adId: null, reason: '', tags: { perceived_demographic: [] } };

function TagFields({ pick, tags, demographics, onChange }) {
  const toggle = (value) => {
    const current = tags.perceived_demographic;
    const next = current.includes(value) ? current.filter((v) => v !== value) : [...current, value];
    onChange({ ...tags, perceived_demographic: next });
  };

  return (
    <>
      {SCALES.map((scale) => (
        <fieldset key={scale.key} className="tag-group">
          <legend>{scale.label}</legend>
          {scale.options.map(([value, label]) => (
            <label key={value} className={`tag-pill${tags[scale.key] === value ? ' active' : ''}`}>
              <input type="radio" name={`${pick}-${scale.key}`} checked={tags[scale.key] === value}
                onChange={() => onChange({ ...tags, [scale.key]: value })} />
              {label}
            </label>
          ))}
        </fieldset>
      ))}
      <fieldset className="tag-group">
        <legend>Who is it aimed at? (one or more)</legend>
        {demographics.map((value) => (
          <label key={value} className={`tag-pill${tags.perceived_demographic.includes(value) ? ' active' : ''}`}>
            <input type="checkbox" checked={tags.perceived_demographic.includes(value)} onChange={() => toggle(value)} />
            {value}
          </label>
        ))}
      </fieldset>
    </>
  );
}

function TaskForm({ task, meta, onSubmitted }) {
  const [answers, setAnswers] = useState({ best: emptyAnswer, worst: emptyAnswer });
  const [enlarged, setEnlarged] = useState(null);
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const update = (pick, changes) =>
    setAnswers((current) => ({ ...current, [pick]: { ...current[pick], ...changes } }));

  // Choosing an ad as best clears it from worst, and the other way round.
  const choose = (pick, adId) => {
    const other = pick === 'best' ? 'worst' : 'best';
    setAnswers((current) => ({
      ...current,
      [pick]: { ...current[pick], adId },
      [other]: current[other].adId === adId ? { ...current[other], adId: null } : current[other],
    }));
  };

  const isComplete = ({ adId, reason, tags }) =>
    adId !== null &&
    reason.trim().length >= meta.min_reason_length &&
    SCALES.every((scale) => tags[scale.key] !== undefined) &&
    tags.perceived_demographic.length > 0;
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
          best_tags: answers.best.tags,
          worst_tags: answers.worst.tags,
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
      <ol className="review-grid">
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
              {['best', 'worst'].map((pick) => (
                <button key={pick} type="button" className={`pick-btn ${pick}`}
                  aria-pressed={answers[pick].adId === item.ad_id} onClick={() => choose(pick, item.ad_id)}>
                  {pick === 'best' ? 'Best' : 'Worst'}
                </button>
              ))}
            </div>
          </li>
        ))}
      </ol>

      <div className="review-answers">
        {PICKS.map(({ pick, title }) => {
          const number = task.items.findIndex((item) => item.ad_id === answers[pick].adId) + 1;
          return (
            <section key={pick} className="review-answer-card">
              <h2>{title}</h2>
              <p className="review-picked">{number ? `Ad ${number} selected` : `Pick your ${pick} ad above`}</p>
              <textarea rows={3} maxLength={500} aria-label={title} value={answers[pick].reason}
                placeholder={`At least ${meta.min_reason_length} characters`}
                onChange={(e) => update(pick, { reason: e.target.value })} />
              <TagFields pick={pick} tags={answers[pick].tags} demographics={meta.demographics}
                onChange={(tags) => update(pick, { tags })} />
            </section>
          );
        })}
      </div>

      {error && <p className="review-error" role="alert">{error}</p>}
      {!ready && <p className="review-hint">Pick a best and a worst ad, then give each a reason and fill every tag.</p>}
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
  TOO_FAST: 'That was too quick to count, so no token was earned. Take a little longer on the next set.',
  OWN_AD: 'The set contained your own ad, so it did not count.',
  DUPLICATE_SET: 'You have already reviewed this set, so it did not count.',
};

export default function ReviewPage() {
  const { setBalance } = useAuth();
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
    setResult(submitted);
    window.scrollTo({ top: 0 });
  };

  let content;
  if (result) {
    content = (
      <div className="review-empty" role="status">
        <h2>{result.valid ? 'Review submitted' : 'Review not counted'}</h2>
        <p>
          {!result.valid
            ? INVALID_MESSAGES[result.invalid_reason]
            : result.tokens_earned
              ? `You earned ${result.tokens_earned} token. Balance: ${result.token_balance}.`
              : "You have reached today's earning limit. Your review still counts."}
        </p>
        <BubbleButton type="button" className="page-btn primary" onClick={nextSet}>Next set</BubbleButton>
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

  return (
    <main className="review-page">
      <div className="review-header">
        <h1>Review Advertisements</h1>
        <p>Compare these five ads. Pick the best one and the worst one to earn a token.</p>
      </div>
      {content}
    </main>
  );
}
