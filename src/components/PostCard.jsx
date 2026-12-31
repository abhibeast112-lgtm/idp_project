import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../context/useAuth';
import '../Pages/FeedPage.css';

const when = (iso) => new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });

export function DemoBadge({ show }) {
  return show ? <span className="post-demo">Demo</span> : null;
}

function Comments({ post, maxLength, cost, onCount }) {
  const { user, setBalance } = useAuth();
  const [comments, setComments] = useState(null);
  const [body, setBody] = useState('');
  const [error, setError] = useState('');
  const [isBusy, setIsBusy] = useState(false);
  const [isOpen, setIsOpen] = useState(false);

  const attempt = async (action) => {
    setError('');
    setIsBusy(true);
    try {
      await action();
    } catch (err) {
      setError(err.message);
    } finally {
      setIsBusy(false);
    }
  };

  const toggle = () => {
    setIsOpen(!isOpen);
    if (!isOpen) attempt(async () => setComments(await api(`/feed/${post.id}/comments`)));
  };

  const send = (event) => {
    event.preventDefault();
    const warning = `Posting this comment uses ${cost} tokens. They are not given back, even if you delete it.`;
    if (!window.confirm(`${warning}\n\nPost it?`)) return;
    attempt(async () => {
      const added = await api(`/feed/${post.id}/comments`, { method: 'POST', json: { body } });
      setComments((current) => [...(current ?? []), added]);
      setBody('');
      setBalance(user.token_balance - cost);
      onCount(1);
    });
  };

  const remove = (id) =>
    attempt(async () => {
      await api(`/comments/${id}`, { method: 'DELETE' });
      setComments((current) => current.filter((comment) => comment.id !== id));
      onCount(-1);
    });

  return (
    <>
      <button type="button" className="post-action" aria-expanded={isOpen} onClick={toggle}>
        {post.comments} {post.comments === 1 ? 'comment' : 'comments'}
      </button>
      {isOpen && (
        <div className="post-comments">
          <ul>
            {(comments ?? []).map((comment) => (
              <li key={comment.id}>
                <Link to={`/u/${comment.handle}`}>{comment.handle}</Link> <DemoBadge show={comment.is_demo} />
                <p>{comment.body}</p>
                {comment.can_delete && (
                  <button type="button" className="post-link" onClick={() => remove(comment.id)}>Delete</button>
                )}
              </li>
            ))}
          </ul>
          <form onSubmit={send}>
            <textarea rows={2} required maxLength={maxLength} aria-label="Add a comment" placeholder="Add a comment"
              value={body} onChange={(e) => setBody(e.target.value)} />
            <span className="post-count">{body.length}/{maxLength} &middot; costs {cost} tokens</span>
            <button type="submit" className="post-action" disabled={isBusy || !body.trim()}>Post</button>
          </form>
          {error && <p className="post-error" role="alert">{error}</p>}
        </div>
      )}
    </>
  );
}

export function PostCard({ initial, maxLength, cost }) {
  const [post, setPost] = useState(initial);
  const [message, setMessage] = useState('');

  // Clicking the same arrow again takes the vote back.
  const vote = async (value) => {
    setMessage('');
    try {
      const json = { value: post.my_vote === value ? 0 : value };
      const updated = await api(`/feed/${post.id}/vote`, { method: 'PUT', json });
      setPost((current) => ({ ...updated, comments: current.comments }));
    } catch (err) {
      setMessage(err.message);
    }
  };

  const report = async () => {
    const reason = window.prompt('What is wrong with this post? (at least 5 characters)');
    if (reason === null) return;
    try {
      await api('/flags', { method: 'POST', json: { ad_id: post.id, reason } });
      setMessage('Reported. A teammate will look at it.');
    } catch (err) {
      setMessage(err.message);
    }
  };

  return (
    <article className="post">
      <header>
        <span className="post-avatar" aria-hidden="true">{post.handle[0].toUpperCase()}</span>
        <div>
          <Link to={`/u/${post.handle}`} className="post-handle">{post.handle}</Link> <DemoBadge show={post.is_demo} />
          <p className="post-meta">{post.category} &middot; {when(post.posted_at)}</p>
        </div>
      </header>
      <h2>{post.title}</h2>
      {post.copy_text && <p>{post.copy_text}</p>}
      <img src={post.image_url} alt={post.title} loading="lazy" />
      <footer>
        <button type="button" className="post-action up" aria-pressed={post.my_vote === 1} disabled={post.is_mine}
          aria-label="Upvote" onClick={() => vote(1)}>
          ▲ {post.up}
        </button>
        <button type="button" className="post-action down" aria-pressed={post.my_vote === -1} disabled={post.is_mine}
          aria-label="Downvote" onClick={() => vote(-1)}>
          ▼ {post.down}
        </button>
        <Comments post={post} maxLength={maxLength} cost={cost}
          onCount={(change) => setPost((current) => ({ ...current, comments: current.comments + change }))} />
        {!post.is_mine && <button type="button" className="post-link" onClick={report}>Report</button>}
      </footer>
      {message && <p className="post-meta" role="status">{message}</p>}
    </article>
  );
}
