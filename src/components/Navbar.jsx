import { Link, NavLink } from 'react-router-dom';
import { BubbleButton } from '../BubbleButton';
import './Navbar.css';

export default function Navbar() { //In react we use HTML under a function. Export default makes this function available to other files.
    return ( //return all the below structure on the page.
        <header className="nav-container"> {/*className are used so I can edit and css them up */}
            <Link to="/" className="nav-logo">
                <img
                    src="https://upload.wikimedia.org/wikipedia/commons/thumb/4/4a/Logo_2013_Google.png/320px-Logo_2013_Google.png"
                    alt="logo"
                    className="nav-logo-img"
                />
                <span className="nav-logo-name">AdVit</span>
            </Link>
            <nav className="nav-links">
                <BubbleButton as={NavLink} to="/" end className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
                    Home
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

            <div className="nav-credits">
                <span className="credits-text">I AM GONNA ROCK YOUR WORLD</span>
                <span className="credits-icon">👻</span>
                <span className="credits-value">10</span>
            </div>
        </header>
    );
}
