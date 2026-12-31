import { Link, NavLink } from 'react-router-dom';
import { useAuth } from '../context/useAuth';
import { BubbleButton } from '../BubbleButton';
import appLogo from '../assets/logo.jpeg';
import './Navbar.css';

export default function Navbar() { //In react we use HTML under a function. Export default makes this function available to other files.
    const { user, logout, daily } = useAuth();
    return ( //return all the below structure on the page.
        <header className="nav-container"> {/*className are used so I can edit and css them up */}
            <Link to="/" className="nav-logo">
                <img
                    src={appLogo}
                    alt=""
                    className="nav-logo-img"
                />
                <span className="nav-logo-name">MIRAGE</span>
            </Link>
            <nav className="nav-links">
                <BubbleButton as={NavLink} to="/" end className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
                    Home
                </BubbleButton>
                <BubbleButton as={NavLink} to="/feed" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
                    Feed
                </BubbleButton>
                <BubbleButton as={NavLink} to="/review" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
                    Review
                </BubbleButton>
                <BubbleButton as={NavLink} to="/upload" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
                    Upload
                </BubbleButton>
                <BubbleButton as={NavLink} to="/history" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
                    History
                </BubbleButton>
                <BubbleButton as={NavLink} to="/settings" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
                    Settings
                </BubbleButton>
            </nav>

            {user ? (
                <div className="nav-credits">
                    <Link to={`/u/${user.handle}`} className="credits-text">{user.handle}</Link>
                    {daily?.streak > 0 && <span className="credits-text" title="Days in a row">🔥 {daily.streak}</span>}
                    <span className="credits-value">{user.token_balance} {user.token_balance === 1 ? 'token' : 'tokens'}</span>
                    <button type="button" className="nav-auth-btn" onClick={logout}>Log out</button>
                </div>
            ) : (
                <div className="nav-credits">
                    <Link to="/login" className="nav-auth-btn">Log in</Link>
                </div>
            )}
        </header>
    );
}
