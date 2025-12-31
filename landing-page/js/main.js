/**
 * VERITAS AI - Landing Page JavaScript
 * 
 * Handles:
 * - Smooth scrolling
 * - Navigation effects
 * - Animations on scroll
 */

document.addEventListener('DOMContentLoaded', () => {
    // ═══════════════════════════════════════════════════════════════
    // SMOOTH SCROLL
    // ═══════════════════════════════════════════════════════════════

    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;

            e.preventDefault();
            const target = document.querySelector(targetId);

            if (target) {
                const navHeight = document.querySelector('.nav').offsetHeight;
                const targetPosition = target.offsetTop - navHeight - 20;

                window.scrollTo({
                    top: targetPosition,
                    behavior: 'smooth'
                });
            }
        });
    });

    // ═══════════════════════════════════════════════════════════════
    // NAV SCROLL EFFECT
    // ═══════════════════════════════════════════════════════════════

    const nav = document.querySelector('.nav');
    let lastScroll = 0;

    window.addEventListener('scroll', () => {
        const currentScroll = window.pageYOffset;

        if (currentScroll > 100) {
            nav.style.background = 'rgba(10, 10, 10, 0.95)';
        } else {
            nav.style.background = 'rgba(10, 10, 10, 0.8)';
        }

        lastScroll = currentScroll;
    });

    // ═══════════════════════════════════════════════════════════════
    // INTERSECTION OBSERVER (Fade-in animations)
    // ═══════════════════════════════════════════════════════════════

    const observerOptions = {
        root: null,
        rootMargin: '0px',
        threshold: 0.1
    };

    const fadeInObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
                fadeInObserver.unobserve(entry.target);
            }
        });
    }, observerOptions);

    // Add fade-in class to elements
    const fadeElements = document.querySelectorAll(
        '.feature-card, .problem-card, .step, .tech-card, .platform-card'
    );

    fadeElements.forEach((el, index) => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(20px)';
        el.style.transition = `opacity 0.5s ease ${index * 0.1}s, transform 0.5s ease ${index * 0.1}s`;
        fadeInObserver.observe(el);
    });

    // CSS class for visible state
    const style = document.createElement('style');
    style.textContent = `
    .visible {
      opacity: 1 !important;
      transform: translateY(0) !important;
    }
  `;
    document.head.appendChild(style);

    // ═══════════════════════════════════════════════════════════════
    // BROWSER MOCKUP ANIMATION
    // ═══════════════════════════════════════════════════════════════

    const mockupHighlights = document.querySelectorAll('.browser-mockup .highlight');

    const animateHighlights = () => {
        mockupHighlights.forEach((highlight, index) => {
            setTimeout(() => {
                highlight.style.animation = 'highlightPulse 0.5s ease';
            }, index * 500);
        });
    };

    // Run animation after page loads
    setTimeout(animateHighlights, 1000);

    // Add keyframes for highlight animation
    const keyframes = document.createElement('style');
    keyframes.textContent = `
    @keyframes highlightPulse {
      0% { transform: scale(1); }
      50% { transform: scale(1.05); }
      100% { transform: scale(1); }
    }
  `;
    document.head.appendChild(keyframes);

    // ═══════════════════════════════════════════════════════════════
    // STATS COUNTER ANIMATION
    // ═══════════════════════════════════════════════════════════════

    const statValues = document.querySelectorAll('.hero-stats .stat-value');

    statValues.forEach(stat => {
        const finalValue = stat.textContent;
        const isNumber = !isNaN(parseInt(finalValue));

        if (isNumber) {
            const target = parseInt(finalValue);
            let current = 0;
            const increment = target / 30;

            const updateCounter = () => {
                current += increment;
                if (current < target) {
                    stat.textContent = Math.floor(current);
                    requestAnimationFrame(updateCounter);
                } else {
                    stat.textContent = finalValue;
                }
            };

            // Start after a delay
            setTimeout(updateCounter, 500);
        }
    });

    // ═══════════════════════════════════════════════════════════════
    // CONSOLE EASTER EGG
    // ═══════════════════════════════════════════════════════════════

    console.log(`
%c╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║    ██╗   ██╗███████╗██████╗ ██╗████████╗ █████╗ ███████╗  ║
║    ██║   ██║██╔════╝██╔══██╗██║╚══██╔══╝██╔══██╗██╔════╝  ║
║    ██║   ██║█████╗  ██████╔╝██║   ██║   ███████║███████╗  ║
║    ╚██╗ ██╔╝██╔══╝  ██╔══██╗██║   ██║   ██╔══██║╚════██║  ║
║     ╚████╔╝ ███████╗██║  ██║██║   ██║   ██║  ██║███████║  ║
║      ╚═══╝  ╚══════╝╚═╝  ╚═╝╚═╝   ╚═╝   ╚═╝  ╚═╝╚══════╝  ║
║                                                           ║
║        👁️ Fact-checking AI, one claim at a time 👁️        ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
  `, 'color: #ff6b6b; font-family: monospace;');

    console.log('%c🔍 Interested in the code? Check out the GitHub repo!', 'color: #c3f73a; font-size: 14px;');
});
