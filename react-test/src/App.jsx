
import { useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import AeroShards from './components/AeroShards';
import Login from './pages/Login';
import './App.css';

function HomePage() {
  const [apiMessage, setApiMessage] = useState('Connecting to Flask...');
  const [apiConnected, setApiConnected] = useState(false);

  useEffect(() => {
    fetch('/api/test')
      .then((response) => {
        if (!response.ok) {
          throw new Error('Flask API request failed');
        }
        return response.json();
      })
      .then((data) => {
        setApiMessage(data.message);
        setApiConnected(data.success);
      })
      .catch((error) => {
        console.error('Flask connection error:', error);
        setApiMessage('Could not connect to Flask.');
        setApiConnected(false);
      });
  }, []);

  return (
    <>
      {/* Navigation */}
      <header className="home-header">
        <nav className="home-nav">
          <a href="#home" className="home-logo">
            <span className="logo-icon">E</span>
            EduSwap
          </a>

          <div className="home-nav-links">
            <a href="#home">Home</a>
            <a href="#about">About Us</a>
            <a href="#how-it-works">How It Works</a>
            <a href="#skills">Explore Skills</a>
            <a href="#contact">Contact</a>
          </div>

          <div className="home-nav-actions">
            <Link to="/login" className="home-login">
              Login
            </Link>

            <Link to="/register" className="home-signup">
              Sign Up
            </Link>
          </div>
        </nav>
      </header>

      <main>
        {/* Hero section with AeroShards */}
        <section className="hero" id="home">
          <div className="hero-background">
            <AeroShards
              shardColor="#896ABD"
              accentColor="#A855F7"
              placement="full"
              material="glass"
              markers="plus"
              count={1300}
              depthOfField={0.75}
              vignette={0.3}
              mouseInteraction
              pulseOnClick
              holdToGather
              style={{ width: '100%', height: '100%' }}
            />
          </div>

          <div className="hero-content">
            <span className="hero-tag">LEARN • TEACH • CONNECT</span>

            <h1>
              Share Your Skills.<br />
              <span>Learn Something New.</span><br />
              Grow Together.
            </h1>

            <p className="hero-description">
              Connect with students and working professionals,
              exchange knowledge, and discover new opportunities
              through a community built on learning and sharing.
            </p>

            <div className="hero-buttons">
              <Link to="/register" className="primary-btn">
                Get Started
              </Link>

              <a href="#how-it-works" className="secondary-btn">
                Explore How It Works
              </a>
            </div>

            <div className="hero-highlights">
              <div><strong>Learn</strong><span>New skills</span></div>
              <div><strong>Teach</strong><span>Your expertise</span></div>
              <div><strong>Grow</strong><span>Together</span></div>
            </div>
          </div>
        </section>

        {/* About EduSwap */}
        <section className="home-section" id="about">
          <div className="section-heading">
            <span className="section-tag">ABOUT EDUSWAP</span>
            <h2>Learning Becomes Better When We Learn Together</h2>
            <p>
              EduSwap connects students and working professionals
              who want to share their knowledge and learn from one another.
            </p>
          </div>

          <div className="content-grid">
            <article className="content-card">
              <span className="card-icon">🎯</span>
              <h3>Our Mission</h3>
              <p>
                Make skill development accessible through knowledge
                exchange and practical learning.
              </p>
            </article>

            <article className="content-card">
              <span className="card-icon">🌱</span>
              <h3>Our Vision</h3>
              <p>
                Build a collaborative community where everyone can
                become both a teacher and a learner.
              </p>
            </article>

            <article className="content-card">
              <span className="card-icon">💡</span>
              <h3>Our Approach</h3>
              <p>
                Connect people based on the skills they can teach
                and the skills they want to learn.
              </p>
            </article>
          </div>
        </section>

        {/* How it works */}
        <section className="home-section" id="how-it-works">
          <div className="section-heading">
            <span className="section-tag">SIMPLE PROCESS</span>
            <h2>How EduSwap Works</h2>
            <p>Start your skill-exchange journey in three simple steps.</p>
          </div>

          <div className="content-grid">
            <article className="content-card">
              <span className="card-icon">👤</span>
              <h3>01. Create Your Profile</h3>
              <p>
                Sign up as a student or professional and share your
                skills and interests.
              </p>
            </article>

            <article className="content-card">
              <span className="card-icon">🔍</span>
              <h3>02. Find Skill Partners</h3>
              <p>
                Explore people who can teach what you want to learn.
              </p>
            </article>

            <article className="content-card">
              <span className="card-icon">🚀</span>
              <h3>03. Exchange and Grow</h3>
              <p>
                Arrange learning sessions, share knowledge, and earn credits.
              </p>
            </article>
          </div>
        </section>

        {/* Explore skills */}
        <section className="home-section" id="skills">
          <div className="section-heading">
            <span className="section-tag">EXPLORE POSSIBILITIES</span>
            <h2>Discover Skills Worth Sharing</h2>
            <p>
              There is always something new to learn and something
              valuable you can teach.
            </p>
          </div>

          <div className="skills-grid">
            {[
              ['💻', 'Programming', 'Python, Java, C++ and more'],
              ['🌐', 'Web Development', 'HTML, CSS, JavaScript, Flask'],
              ['🎨', 'Graphic Design', 'UI/UX, illustration and branding'],
              ['🗣️', 'Communication', 'Public speaking and presentation'],
              ['📈', 'Marketing', 'Digital marketing and strategy'],
              ['📊', 'Data Science', 'Analytics, SQL and visualization']
            ].map(([icon, title, description]) => (
              <article className="content-card" key={title}>
                <span className="card-icon">{icon}</span>
                <h3>{title}</h3>
                <p>{description}</p>
              </article>
            ))}
          </div>

          <div className="hero-buttons" style={{ justifyContent: 'center' }}>
            <Link to="/register" className="primary-btn">
              Start Exploring
            </Link>
          </div>
        </section>

        {/* Why EduSwap */}
        <section className="home-section">
          <div className="section-heading">
            <span className="section-tag">WHY CHOOSE EDUSWAP?</span>
            <h2>A Smarter Way to Learn and Share</h2>
          </div>

          <div className="content-grid">
            {[
              ['🔄', 'Skill Exchange', 'Exchange knowledge with others instead of learning alone.'],
              ['🪙', 'Credit-Based Learning', 'Earn credits by teaching and use them to learn.'],
              ['🤖', 'AI Recommendations', 'Discover potential learning partners through intelligent recommendations.'],
              ['👥', 'Community Learning', 'Connect with students and professionals.'],
              ['📍', 'Flexible Learning', 'Find partners and arrange sessions around your availability.'],
              ['📈', 'Track Your Growth', 'Follow your learning progress and celebrate achievements.']
            ].map(([icon, title, description]) => (
              <article className="content-card" key={title}>
                <span className="card-icon">{icon}</span>
                <h3>{title}</h3>
                <p>{description}</p>
              </article>
            ))}
          </div>
        </section>

        {/* Community */}
        <section className="home-section">
          <div className="section-heading">
            <span className="section-tag">COMMUNITY</span>
            <h2>Learning Is Better Together</h2>
            <p>
              Imagine the possibilities when everyone shares what they know.
            </p>
          </div>

          <div className="content-grid">
            <article className="content-card">
              <span className="card-icon">★★★★★</span>
              <p>
                "I can share my programming knowledge while learning
                design from someone with a different background."
              </p>
              <h3>Student Community Member</h3>
              <p>Illustrative example · Student</p>
            </article>

            <article className="content-card">
              <span className="card-icon">★★★★★</span>
              <p>
                "Sharing professional experience and learning new
                skills can create valuable connections."
              </p>
              <h3>Professional Community Member</h3>
              <p>Illustrative example · Working Professional</p>
            </article>
          </div>
        </section>

        {/* FAQ */}
        <section className="home-section">
          <div className="section-heading">
            <span className="section-tag">HAVE QUESTIONS?</span>
            <h2>Frequently Asked Questions</h2>
          </div>

          <div className="content-grid">
            {[
              ['What is EduSwap?', 'A skill-exchange platform where members teach skills they know and learn skills they want to develop.'],
              ['Who can join EduSwap?', 'Students and working professionals can both create accounts.'],
              ['How do credits work?', 'Members earn credits by teaching and spend credits when learning through completed sessions.'],
              ['Can I teach and learn at the same time?', 'Yes. Members can list skills they want to teach as well as skills they want to learn.']
            ].map(([question, answer]) => (
              <article className="content-card" key={question}>
                <h3>{question}</h3>
                <p>{answer}</p>
              </article>
            ))}
          </div>
        </section>

        {/* Final call to action */}
        <section className="home-cta">
          <span className="section-tag">YOUR LEARNING JOURNEY STARTS HERE</span>
          <h2>Have a Skill? Share It. Want to Learn? Swap It.</h2>
          <p>
            Join a community where everyone has something valuable to contribute.
          </p>
          <br />

          <Link to="/register" className="primary-btn">
            Join EduSwap Today
          </Link>
        </section>
      </main>

      {/* Footer */}
      <footer className="home-footer" id="contact">
        <div className="home-logo">
          <span className="logo-icon">E</span>
          EduSwap
        </div>

        <p>Share knowledge. Exchange skills. Grow together.</p>

        <div className="footer-bottom">
          <p>© 2026 EduSwap. All rights reserved.</p>
          <p>Built for learners, teachers, and lifelong explorers.</p>
        </div>

        {/* Temporary React-Flask connection status */}
        <p
          style={{
            textAlign: 'center',
            marginTop: '20px',
            fontSize: '13px',
            color: apiConnected ? '#86efac' : '#fca5a5'
          }}
        >
          {apiMessage}
        </p>
      </footer>
    </>
  );
}

function RegisterPlaceholder() {
  return (
    <main className="auth-page">
      <div className="auth-background">
        <AeroShards
          shardColor="#896ABD"
          accentColor="#A855F7"
          placement="full"
          material="glass"
          count={500}
          style={{ width: '100%', height: '100%' }}
        />
      </div>

      <section className="auth-card">
        <span className="section-tag">JOIN EDUSWAP</span>
        <h1>Create your account</h1>
        <p className="auth-description">
          Your new skill-sharing journey starts here.
        </p>

        <Link to="/login" className="primary-btn auth-submit">
          Go to Login
        </Link>

        <Link to="/" className="auth-home-link">
          Back to Home
        </Link>
      </section>
    </main>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<RegisterPlaceholder />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
