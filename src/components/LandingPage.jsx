import React from 'react';
import Navbar from './Navbar';

export default function LandingPage() {
    const demoAds = [
        { id: 1, title: "Minimalist Beverage Promo", author: "Designer_99", eye: "3/3", clarity: "3/3" },
        { id: 2, title: "SaaS Onboarding Banner", author: "GrowthHacker", eye: "2/3", clarity: "3/3" },
        { id: 3, title: "Fitness App Seasonal Promo", author: "FitCreative", eye: "3/3", clarity: "2/3" }
    ];
  return (
        <div
            className="landing-container">
            <Navbar />  {/*Inserting the navbar on the top */}
            <main className = "Landing-page-main-content" >
                <section 
                    className = "Hero-section"> {/* Hero section represents the main attraction of a page*/ }
                    <h1>

                    </h1>
                    <p>

                    </p>
                    <div 
                        className = "adv-category">
                        <button type = "button" className="filter-chip active">Home</button>
                        <button type = "button" className="filter-chip">Review</button>
                        <button type = "button" className="filter-chip">History</button>
                        <button type = "button" className="filter-chip">Upload</button>
                        <button type = "button" className="filter-chip">Settings</button>
                    </div>
                </section>

                <section className = "showcase-section">
                    <div className = "showcase-grid">
                        <article className = "showcase-card">
                            <div className = "image-wrapper">
                                <img src=""
                                alt = ""
                                className= ""/>
                                <span>  

                                </span>
                            </div>
                            <div>   
                                <h2>
                                <p>

                                </p>
                                </h2>
                            </div>
                            <span>

                            </span>
                            <span>

                            </span>
                        </article>
                        <article>
                            <div>
                                <img
                                src = ""
                                alt = ""
                                className = ""
                                />
                                <span>

                                </span>
                                <span>
                                    
                                </span>
                            </div>
                        </article>
                    </div>
                </section>
            </main>
        </div>
    );
}