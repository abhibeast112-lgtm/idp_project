import './LandingPage.css';

export default function LandingPage() {
//Adding some demo ads taken from literally anywhere 
    const demoAds = [
        {
            id: 1,
            title: "Minimalist Beverage Promo",
            author: "Designer_99",
            tag: "Minimalist",
            image: "https://picsum.photos/seed/ad1/600/400",
            eye: "x/10",
            clarity: "y/10"
        },
        {
            id: 2,
            title: "SaaS Onboarding Banner",
            author: "GrowthHacker",
            tag: "SaaS",
            image: "https://picsum.photos/seed/ad2/600/400",
            eye: "/10",
            clarity: "3/10"
        },
        {
            id: 3,
            title: "Fitness App Seasonal Promo",
            author: "FitCreative",
            tag: "Fitness",
            image: "https://picsum.photos/seed/ad3/600/400",
            eye: "9/10",
            clarity: "6/10"
        }
    ];

    return (
        <div className="landing-container">
            <main className="Landing-page-main-content">
                <section className="Hero-section"> {/* Hero section represents the main attraction of a page */}
                    <h1>AdVit</h1>
                    <p>Discover, review, and rate creative advertisements.</p>
                    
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
                                <div className="card-metrics">
                                    <span className="metric-eye">Eye: {ad.eye}</span>
                                    <span className="metric-clarity">Clarity: {ad.clarity}</span>
                                </div>
                            </article>
                        ))}
                    </div>
                </section>
            </main>
        </div>
    );
}
