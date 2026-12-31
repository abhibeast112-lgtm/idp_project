import { useCallback, useEffect, useState } from 'react';
import { api } from '../api';
import { PostCard } from '../components/PostCard';
import './FeedPage.css';

export default function FeedPage() {
  const [posts, setPosts] = useState([]);
  const [next, setNext] = useState(0);
  const [meta, setMeta] = useState(null);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(true);

  const load = useCallback(
    (offset) =>
      Promise.all([api('/meta'), api(`/feed?offset=${offset}`)])
        .then(([nextMeta, page]) => {
          setMeta(nextMeta);
          // A new post can push one onto the next page, so skip any already shown.
          setPosts((current) => {
            const shown = new Set(current.map((post) => post.id));
            return [...current, ...page.posts.filter((post) => !shown.has(post.id))];
          });
          setNext(page.next_offset);
        })
        .catch((err) => setError(err.message))
        .finally(() => setIsLoading(false)),
    []
  );

  useEffect(() => {
    load(0);
  }, [load]);

  return (
    <main className="feed-page">
      <h1>Feed</h1>
      <p>Ads from marketers and students. Votes here do not change anyone&rsquo;s ranking score.</p>
      {posts.map((post) => (
        <PostCard key={post.id} initial={post} maxLength={meta.comment_max_length} cost={meta.comment_cost} />
      ))}
      {error && <p role="alert">{error}</p>}
      {isLoading && <p>Loading...</p>}
      {!isLoading && !error && posts.length === 0 && <p>Nothing on the feed yet.</p>}
      {next !== null && next > 0 && (
        <button type="button" className="post-action" onClick={() => load(next)}>Show more</button>
      )}
    </main>
  );
}
