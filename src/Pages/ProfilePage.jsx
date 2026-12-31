import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../api';
import { DemoBadge, PostCard } from '../components/PostCard';
import './FeedPage.css';

export default function ProfilePage() {
  const { handle } = useParams();
  const [state, setState] = useState({ handle: null, profile: null, meta: null, error: '' });

  useEffect(() => {
    let active = true;
    Promise.all([api(`/users/${encodeURIComponent(handle)}`), api('/meta')])
      .then(([profile, meta]) => active && setState({ handle, profile, meta, error: '' }))
      .catch((err) => active && setState({ handle, profile: null, meta: null, error: err.message }));
    return () => {
      active = false;
    };
  }, [handle]);

  const { profile, meta, error } = state;
  if (state.handle !== handle) return <main className="feed-page"><p>Loading...</p></main>;
  if (error) return <main className="feed-page"><p role="alert">{error}</p></main>;

  const stats = [
    ['Posts', profile.posts.length],
    ['Upvotes', profile.upvotes],
    ['Comments written', profile.comments_written],
    ['Day streak', profile.streak],
  ];

  return (
    <main className="feed-page">
      <span className="post-avatar large" aria-hidden="true">{profile.handle[0].toUpperCase()}</span>
      <h1>{profile.handle}</h1>
      <p>
        <DemoBadge show={profile.is_demo} /> Joined{' '}
        {new Date(profile.joined).toLocaleDateString(undefined, { month: 'long', year: 'numeric' })}
      </p>
      <dl className="profile-stats">
        {stats.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      {profile.posts.length === 0 && <p>Nothing on the feed from them yet.</p>}
      {profile.posts.map((post) => (
        <PostCard key={post.id} initial={post} maxLength={meta.comment_max_length} cost={meta.comment_cost} />
      ))}
    </main>
  );
}
