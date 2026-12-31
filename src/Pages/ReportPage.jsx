import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../api';
import './ReportPage.css';

const SCALES = [
  ['eyecatching', 'Eye-catching', 1, 3],
  ['memorability', 'Memorable', 1, 3],
  ['offensibility', 'Offensiveness', -2, 2],
  ['brand_inclusion', 'Brand presence', 0, 3],
];

function Score({ score }) {
  if (!score) {
    return <p>No score yet. It appears after your ad has been compared and the ranking has been updated.</p>;
  }
  return (
    <>
      <p className="report-score">
        {score.score}
        <span> / 100</span>
      </p>
      <div className="report-range" aria-hidden="true">
        <div style={{ left: `${score.low}%`, width: `${score.high - score.low}%` }} />
        <span style={{ left: `${score.score}%` }} />
      </div>
      <p>
        Likely between {score.low} and {score.high}, from {score.n_comparisons} comparisons. 50 is an average ad.
      </p>
      <p className="report-note">
        Updated {new Date(score.updated_at).toLocaleString()}. The true uncertainty is somewhat wider than shown.
      </p>
    </>
  );
}

function Feedback({ title, summary, empty }) {
  return (
    <section className="report-card">
      <h2>{title}</h2>
      {!summary ? (
        <p>{empty}</p>
      ) : (
        <>
          <p>
            Picked {summary.count} {summary.count === 1 ? 'time' : 'times'}.
          </p>
          <dl className="report-tags">
            {SCALES.filter(([key]) => summary[key] !== null).map(([key, label, min, max]) => (
              <div key={key}>
                <dt>{label}</dt>
                <dd>
                  {summary[key]} <span>({min} to {max})</span>
                </dd>
              </div>
            ))}
          </dl>
          <ul className="report-reasons">
            {summary.reasons.map((reason, index) => (
              <li key={index}>&ldquo;{reason}&rdquo;</li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function Critique({ adId, initial, isLive }) {
  const [critique, setCritique] = useState(initial);
  const [error, setError] = useState('');
  const [isBusy, setIsBusy] = useState(false);

  const refresh = async () => {
    setError('');
    setIsBusy(true);
    try {
      setCritique(await api(`/ads/${adId}/critique`, { method: 'POST' }));
    } catch (err) {
      setError(err.message);
    } finally {
      setIsBusy(false);
    }
  };

  const lists = [['Strengths', critique.strengths], ['Weaknesses', critique.weaknesses], ['Suggestions', critique.suggestions]];
  return (
    <section className="report-card">
      <h2>{critique.ai_generated ? 'AI critique' : 'Automatic tips (not AI)'}</h2>
      {lists.filter(([, items]) => items.length > 0).map(([title, items]) => (
        <div key={title}>
          <h3>{title}</h3>
          <ul>{items.map((item, index) => <li key={index}>{item}</li>)}</ul>
        </div>
      ))}
      {critique.perceived_audience && <p>Seems aimed at: {critique.perceived_audience}</p>}
      <p className="report-note">{critique.evidence_note}</p>
      {error && <p role="alert">{error}</p>}
      {isLive && (
        <button type="button" className="card-action-btn" onClick={refresh} disabled={isBusy}>
          {isBusy ? 'Working...' : 'Update'}
        </button>
      )}
    </section>
  );
}

export default function ReportPage() {
  const { adId } = useParams();
  const [state, setState] = useState({ id: null, report: null, error: '' });

  useEffect(() => {
    let active = true;
    api(`/ads/${encodeURIComponent(adId)}/report`)
      .then((report) => active && setState({ id: adId, report, error: '' }))
      .catch((err) => active && setState({ id: adId, report: null, error: err.message }));
    return () => {
      active = false;
    };
  }, [adId]);

  const { report, error } = state;
  if (state.id !== adId) return <main className="report-page"><p>Loading report...</p></main>;
  if (error) {
    return (
      <main className="report-page">
        <p role="alert">{error}</p>
        <Link to="/history">Back to History</Link>
      </main>
    );
  }

  const { ad, reviewers_with_comments: have, reviewers_needed: needed } = report;
  const unlocked = have >= needed;
  const demographics = Object.entries(report.demographics ?? {});
  const most = Math.max(1, ...demographics.map(([, count]) => count));

  return (
    <main className="report-page">
      <Link to="/history">&larr; Back to History</Link>
      <h1>{ad.title}</h1>
      <p>
        {ad.category} &middot; in {ad.n_reviews} {ad.n_reviews === 1 ? 'review set' : 'review sets'}
      </p>

      <div className="report-top">
        <section className="report-card">
          <img src={ad.image_url} alt={ad.title} className="report-image" />
          {ad.copy_text && <p>{ad.copy_text}</p>}
          {ad.declared_audience && <p className="report-note">For: {ad.declared_audience}</p>}
        </section>
        <section className="report-card">
          <h2>Ranking score</h2>
          <Score score={report.score} />
          {report.previous?.score && (
            <p>
              The earlier version, <Link to={`/ads/${report.previous.id}`}>{report.previous.title}</Link>, scored{' '}
              {report.previous.score.score}.
            </p>
          )}
        </section>
      </div>

      <Critique key={ad.id} adId={ad.id} initial={report.critique} isLive={ad.status === 'live'} />

      {!unlocked ? (
        <section className="report-card report-locked">
          <h2>Written feedback is locked</h2>
          <p>
            It opens once {needed} reviewers have commented on this ad, so nobody can be singled out. So far: {have} of{' '}
            {needed}.
          </p>
        </section>
      ) : (
        <>
          <div className="report-columns">
            <Feedback title="Why it was picked as best" summary={report.best} empty="Nobody has picked it as best." />
            <Feedback title="Why it was picked as worst" summary={report.worst} empty="Nobody has picked it as worst." />
          </div>
          {demographics.length > 0 && <section className="report-card">
            <h2>Who reviewers think it is aimed at</h2>
            <ul className="report-bars">
              {demographics.map(([name, count]) => (
                <li key={name}>
                  <span>{name}</span>
                  <div>
                    <div style={{ width: `${(100 * count) / most}%` }} />
                  </div>
                  <span>{count}</span>
                </li>
              ))}
            </ul>
          </section>}
        </>
      )}
    </main>
  );
}
