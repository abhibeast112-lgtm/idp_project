import Navbar from './Navbar';
import { Link } from 'react-router-dom'

export default function LandingPage() {
    const demoAds = [
        {
            id: 1,
            title: "Minimalist Beverage Promo",
            author: "Designer_99",
            tag: "Minimalist",
            image: "https://picsum.photos/seed/ad1/600/400",
            eye: "3/3",
            clarity: "3/3"
        },
        {
            id: 2,
            title: "SaaS Onboarding Banner",
            author: "GrowthHacker",
            tag: "SaaS",
            image: "https://picsum.photos/seed/ad2/600/400",
            eye: "2/3",
            clarity: "3/3"
        },
        {
            id: 3,
            title: "Fitness App Seasonal Promo",
            author: "FitCreative",
            tag: "Fitness",
            image: "https://picsum.photos/seed/ad3/600/400",
            eye: "3/3",
            clarity: "2/3"
        }
    ];

    return (
        <div className="landing-container">
            <nav>
                <Link to="/">Home</Link>
                <Link to="/review">Reviews</Link>
                <Link to="/upload">Upload</Link>
            </nav>
            <Navbar />  {/*Inserting the navbar on the top */}
            <main className="Landing-page-main-content">
                <section className="Hero-section"> {/* Hero section represents the main attraction of a page*/ }
                    <h1>AdVit</h1>
                    <p>Discover, review, and rate creative advertisements.</p>
                    <div className="adv-category">
                        <button type="button" className="filter-chip active">Home</button>
                        <button type="button" className="filter-chip">Review</button>
                        <button type="button" className="filter-chip">History</button>
                        <button type="button" className="filter-chip">Upload</button>
                        <button type="button" className="filter-chip">Settings</button>
                    </div>
                </section>

                <section className="showcase-section">
                    <div className="showcase-grid">
                        {demoAds.map((ad) => (
                            <article key={ad.id} className="showcase-card">
                                <div className="image-wrapper">
                                    <img
                                        src={ad.image}
                                        alt={ad.title}
                                        className="c-one"
                                    />
                                    <span className="tag-line">
                                        {ad.tag}
                                    </span>
                                </div>
                                <div className="card-info">
                                    <h2>{ad.title}</h2>
                                    <p>By {ad.author}</p>
                                </div>
                                <span className="metric-eye">Eye: {ad.eye}</span>
                                <span className="metric-clarity">Clarity: {ad.clarity}</span>
                            </article>
                        ))}
                    </div>
                </section>
            </main>
        </div>
    );
}
